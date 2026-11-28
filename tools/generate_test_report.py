#!/usr/bin/env python3
"""Regression-test report generator with full environment metadata (M8A-R1
final pass, §9).

Every future regression report records, alongside the test results:

* the source commit and tree fingerprint it ran against (plus a dirty flag —
  a report from an uncommitted tree is explicitly marked as such);
* the exact Python version/implementation and the dependency versions of the
  numerical stack (torch, botorch, gpytorch, numpy, scipy, pydantic);
* the exact test command, collected/passed/failed/error/skipped counts, the
  raw exit code and the wall duration;
* a CATEGORIZED warning summary: every warning is grouped by (category,
  origin package) and classified as ``expected_library`` (origin inside the
  installed third-party stack, informational deprecations) or
  ``actionable`` (origin in ``radar_bo`` itself, or a numerical warning class
  such as RuntimeWarning). No warnings are suppressed; the classification is
  reported per group with an example message so a reviewer can audit it.

Usage::

    .venv/bin/python tools/generate_test_report.py \
        --output research_results/<milestone>_test_report.json \
        --junit results/<milestone>_junit.xml \
        [additional pytest arguments...]

pytest itself is executed with ``-q --junitxml=<junit>`` plus any additional
arguments; stdout is captured for the warnings summary and the totals line.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# The numerical stack whose versions matter for reproducibility (§9).
TRACKED_DEPENDENCIES = (
    "torch", "botorch", "gpytorch", "numpy", "scipy", "pydantic",
    "linear-operator", "pytest",
)

# Warning classes that indicate a potential numerical/implementation problem
# regardless of origin package.
ACTIONABLE_WARNING_CLASSES = {"RuntimeWarning", "DeprecationWarning"}


def _git_metadata() -> dict:
    def _git(*args: str) -> str:
        try:
            return subprocess.run(
                ["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True
            ).stdout.strip()
        except (subprocess.CalledProcessError, FileNotFoundError):
            return "unavailable"

    status = _git("status", "--porcelain")
    return {
        "commit": _git("rev-parse", "HEAD"),
        "tree": _git("rev-parse", "HEAD^{tree}"),
        "branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
        # a dirty tree means the code state is NOT exactly the commit below
        "dirty": bool(status.strip()),
        "dirty_paths": len([ln for ln in status.splitlines() if ln.strip()]),
    }


def _environment_metadata() -> dict:
    import importlib.metadata as im

    deps: dict[str, str] = {}
    for name in TRACKED_DEPENDENCIES:
        try:
            deps[name] = im.version(name)
        except im.PackageNotFoundError:
            deps[name] = "not installed"
    return {
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "dependency_versions": deps,
    }


def _junit_totals(junit_path: Path) -> dict:
    tree = ET.parse(junit_path)
    suite = tree.getroot().iter("testsuite").__next__() if tree.getroot().tag != "testsuite" else tree.getroot()
    failed = int(suite.get("failures", 0))
    errored = int(suite.get("errors", 0))
    total = int(suite.get("tests", 0))
    skipped = int(suite.get("skipped", 0))
    return {
        "tests": total,
        "passed": total - failed - errored - skipped,
        "failed": failed,
        "errors": errored,
        "skipped": skipped,
    }


def _categorize_warnings(stdout: str) -> dict:
    """Parse pytest's warnings summary and group by (category, origin package).

    Returns per-group counts plus the expected/actionable classification, an
    example message, and the source test files that triggered them.
    """
    groups: dict[tuple[str, str], dict] = {}
    in_summary = False
    per_file_counts: dict[str, int] = {}
    pending_file_count: int | None = None
    for line in stdout.splitlines():
        stripped = line.strip()
        if re.match(r"^[=\-]+ warnings summary [=\-]+$", stripped):
            in_summary = True
            continue
        if in_summary and re.match(r"^[=\-]+ ", stripped) and "warnings summary" not in stripped:
            in_summary = False
            continue
        if not in_summary:
            continue
        # pytest collapses repeated occurrences: "<test file>: N warnings"
        agg = re.match(r"^(\S+\.py): (\d+) warnings?$", stripped)
        if agg:
            per_file_counts[agg.group(1)] = per_file_counts.get(agg.group(1), 0) + int(agg.group(2))
            pending_file_count = int(agg.group(2))
            continue
        # a single-warning context prints as a full test id
        if re.match(r"^\S+\.py::\S+$", stripped):
            test_file = stripped.split("::")[0]
            per_file_counts[test_file] = per_file_counts.get(test_file, 0) + 1
            pending_file_count = 1
            continue
        m = re.match(r"\s{2}([^:]+):(\d+):\s+(\w+):\s+(.*)$", line)
        if not m:
            continue
        pending_file_count = None  # consumed by the first signature under this context
        path, _lineno, category, message = m.groups()
        norm = path.replace("\\", "/")
        if ".venv/lib" in norm or "site-packages" in norm:
            origin = re.sub(r".*site-packages/", "", norm).split("/")[0]
        else:
            origin = "radar_bo"
        key = (category, origin)
        g = groups.setdefault(key, {"count": 0, "example_message": message.strip(), "sources": set()})
        g["count"] += 1
        g["sources"].add(Path(norm).name)

    classified = {"expected_library": {}, "actionable": {}}
    for (category, origin), g in sorted(groups.items()):
        entry = {
            "n_distinct_signature_lines": g["count"],
            "example_message": g["example_message"][:220],
            "sources": sorted(g["sources"])[:6],
        }
        actionable = (origin == "radar_bo") or (category in ACTIONABLE_WARNING_CLASSES)
        bucket = "actionable" if actionable else "expected_library"
        classified[bucket][f"{category} :: {origin}"] = entry
    classified["pytest_reported_total"] = None
    tail_m = re.search(r"(\d+) warnings? in", stdout)
    if tail_m:
        classified["pytest_reported_total"] = int(tail_m.group(1))
    classified["per_test_file_occurrence_counts"] = per_file_counts
    classified["occurrence_accounting_note"] = (
        "pytest collapses repeated occurrences of the same warning into '<test file>: N "
        "warnings' aggregation lines; per_test_file_occurrence_counts reconciles those "
        "occurrences per test file (they sum to pytest_reported_total), while the expected/"
        "actionable groups list the DISTINCT warning signatures (one line each) with origin "
        "and an example message. A signature line per group is printed once by pytest "
        "regardless of how many times that warning occurred, so group entries are signatures, "
        "not occurrences."
    )
    classified["policy_note"] = (
        "expected_library = informational deprecations/user warnings originating in the "
        "third-party stack (torch/gpytorch/scipy/botorch/pydantic); actionable = anything "
        "originating in radar_bo itself or any numerical warning class (RuntimeWarning/"
        "DeprecationWarning) regardless of origin. Nothing is suppressed; each group keeps "
        "an example message and its source files for audit."
    )
    return classified


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--output", required=True, help="Output JSON report path.")
    ap.add_argument("--junit", required=True, help="Path for the JUnit XML that pytest writes.")
    ap.add_argument(
        "--reenrich-from",
        help="Recompute ONLY the warnings section of an existing report from an archived "
        "pytest stdout file (no tests are run); use after parser improvements on the same run.",
    )
    ap.add_argument("pytest_args", nargs="*", help="Additional pytest arguments (e.g. test paths).")
    args = ap.parse_args()

    output_path = Path(args.output)
    if args.reenrich_from:
        report = json.loads(output_path.read_text(encoding="utf-8"))
        report["warnings"] = _categorize_warnings(Path(args.reenrich_from).read_text(encoding="utf-8"))
        report["warnings_reenriched_from"] = str(args.reenrich_from)
        output_path.write_text(json.dumps(report, indent=1), encoding="utf-8")
        print(f"warnings section re-enriched from {args.reenrich_from}; report: {output_path}")
        return 0

    output_path = Path(args.output)
    junit_path = Path(args.junit)
    junit_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    base_cmd = [sys.executable, "-m", "pytest", "-q", f"--junitxml={junit_path}"]
    cmd = base_cmd + list(args.pytest_args)
    started = time.perf_counter()
    proc = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)
    duration = time.perf_counter() - started

    totals = _junit_totals(junit_path)
    tail = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "command": " ".join(cmd),
        "working_directory": str(REPO_ROOT),
        "source": _git_metadata(),
        "environment": _environment_metadata(),
        "exit_code": proc.returncode,
        "wall_runtime_s": round(duration, 1),
        "summary_tail": tail,
        "totals": totals,
        "warnings": _categorize_warnings(proc.stdout),
        "junit_xml": str(junit_path),
        "stdout_tail": proc.stdout.strip()[-4000:],
        "stderr_tail": proc.stderr.strip()[-2000:],
    }
    output_path.write_text(json.dumps(report, indent=1), encoding="utf-8")
    # full pytest stdout is archived so the warnings section can be re-audited
    # without re-running the suite
    stdout_archive = junit_path.parent / (junit_path.stem + "_stdout.txt")
    stdout_archive.write_text(proc.stdout, encoding="utf-8")
    print(f"report written: {output_path}")
    print(f"stdout archived: {stdout_archive}")
    print(f"exit_code={proc.returncode} totals={totals} duration={duration:.1f}s")
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
