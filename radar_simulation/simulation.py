"""End-to-end, offline civilian UAV corridor simulation.

One step advances the environment to t=k*T0, predicts existing tracks, schedules
and optimizes once, performs tracking and then scanning at that common timestamp.
No scan at t=0: arrivals at zero are logged and first eligible for discovery at T0.
Truth is used only by the environment, ideal association/departure handling, and
performance logging, never by the resource optimizer. Computation is not charged
against the RF dwell budget. All times are seconds, powers W, energies J.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import csv
import json
from pathlib import Path
from time import perf_counter
from typing import Callable
import numpy as np

from config import SimulationConfig, RunSeeds
from ekf import EKF
from objective import Allocation, Objective
from scanning import ScanningConfig

UID = int | str


@dataclass(frozen=True)
class UAVRecord:
    slot: int
    time: float
    uav_id: UID
    status: str  # selected, deferred, discovered, undetected
    true_state: tuple[float, ...]
    estimated_state: tuple[float, ...] | None
    covariance: tuple[tuple[float, ...], ...] | None
    prior_cost: float | None
    posterior_cost: float | None
    position_error: float | None
    velocity_error: float | None
    weight: float | None
    dwell_time: float  # dedicated tracking only; discovery uses shared scan
    power: float
    energy: float
    wait_slots: int | None
    measurement: tuple[float, ...] | None


@dataclass(frozen=True)
class LifecycleRecord:
    uav_id: UID
    entry_time: float
    detection_time: float | None = None
    departure_time: float | None = None

    @property
    def detection_delay(self):
        return None if self.detection_time is None else self.detection_time - self.entry_time


@dataclass(frozen=True)
class BlockRecord:
    iteration: int
    block: str
    utility: float
    tracking_cost: float
    coverage: float
    evaluations: int
    allocation: Allocation


@dataclass(frozen=True)
class StepRecord:
    slot: int
    time: float
    arrived_ids: tuple[UID, ...]  # includes time-zero arrivals in step 1
    departed_ids: tuple[UID, ...]
    selected_ids: tuple[UID, ...]
    deferred_ids: tuple[UID, ...]
    detected_ids: tuple[UID, ...]  # newly discovered only
    active_count: int
    tracked_count: int  # after scanning
    undetected_count: int
    tracking_cost: float  # weighted cost of pre-scan tracks, including deferred
    utility: float
    coverage: float
    max_range: float
    beam_count: int
    beam_dwell: float
    tracking_time: float
    scan_time: float
    scan_power: float
    tracking_energy: float
    scan_energy: float
    total_energy: float
    time_utilization: float
    energy_utilization: float
    position_rmse: float | None  # all estimated active tracks, including discoveries
    optimizer_seconds: float
    step_seconds: float
    evaluations: int
    iterations: int
    stop_reason: str
    warm_started: bool
    allocation: Allocation
    history: tuple[BlockRecord, ...]


@dataclass(frozen=True)
class SimulationResult:
    config: SimulationConfig
    seeds: RunSeeds
    warm_start: bool
    steps: tuple[StepRecord, ...]
    uav_records: tuple[UAVRecord, ...]
    lifecycles: tuple[LifecycleRecord, ...]

    def summary(self) -> dict:
        """Pooled UAV-time RMSE; absent samples return None, never zero."""
        steps = self.steps
        def mean(xs):
            xs = list(xs)
            return float(np.mean(xs)) if xs else None
        def rmse(rows):
            errors = [r.position_error for r in rows if r.position_error is not None]
            return float(np.sqrt(np.mean(np.square(errors)))) if errors else None
        detected = [r for r in self.lifecycles if r.detection_time is not None]
        return dict(
            completed_steps=len(steps), simulated_seconds=len(steps)*self.config.dt,
            total_arrivals=len(self.lifecycles), total_detected=len(detected),
            total_departed=sum(r.departure_time is not None for r in self.lifecycles),
            departed_undetected=sum(r.departure_time is not None and r.detection_time is None for r in self.lifecycles),
            detection_fraction=len(detected)/len(self.lifecycles) if self.lifecycles else None,
            mean_detection_delay=mean(r.detection_delay for r in detected),
            position_rmse=rmse(self.uav_records),
            existing_track_rmse=rmse(r for r in self.uav_records if r.status in ('selected','deferred')),
            position_samples=sum(r.position_error is not None for r in self.uav_records),
            mean_tracking_cost=mean(s.tracking_cost for s in steps),
            mean_coverage=mean(s.coverage for s in steps), mean_utility=mean(s.utility for s in steps),
            mean_time_utilization=mean(s.time_utilization for s in steps),
            mean_energy_utilization=mean(s.energy_utilization for s in steps),
            total_energy=sum(s.total_energy for s in steps),
            total_objective_evaluations=sum(s.evaluations for s in steps),
            mean_optimizer_seconds=mean(s.optimizer_seconds for s in steps),
            mean_step_seconds=mean(s.step_seconds for s in steps),
            optimizer_deadline_exceedances=sum(s.optimizer_seconds>self.config.dt for s in steps),
            step_deadline_exceedances=sum(s.step_seconds>self.config.dt for s in steps),
            total_selected=sum(len(s.selected_ids) for s in steps),
            total_deferred=sum(len(s.deferred_ids) for s in steps),
            max_wait_slots=max((r.wait_slots or 0 for r in self.uav_records),default=0),
        )

    def export(self, directory: str | Path) -> Path:
        """Write JSON and flat CSV tables (nested fields encoded as JSON)."""
        folder = Path(directory)
        folder.mkdir(parents=True, exist_ok=True)
        payload = dict(config=self.config.as_dict(), seeds=asdict(self.seeds), warm_start=self.warm_start,
                       summary=self.summary(), steps=[asdict(s) for s in self.steps],
                       uav_records=[asdict(r) for r in self.uav_records],
                       lifecycles=[dict(asdict(r), detection_delay=r.detection_delay) for r in self.lifecycles])
        def write_json(path, obj):
            path.write_text(json.dumps(obj, indent=2, allow_nan=False), encoding='utf-8')
        write_json(folder/'run.json', payload)
        for name, cls in [('steps',StepRecord),('uav_records',UAVRecord),('lifecycles',LifecycleRecord)]:
            fields=list(cls.__dataclass_fields__)
            if name=='lifecycles': fields.append('detection_delay')
            with (folder/f'{name}.csv').open('w',newline='',encoding='utf-8') as f:
                writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader()
                for row in payload[name]:
                    writer.writerow({k: json.dumps(v,allow_nan=False) if isinstance(v,(tuple,list,dict)) else v for k,v in row.items()})
        return folder


class Simulation:
    """Stateful single run. A fresh instance is required to restart/replay.

    warm_start remaps previous selected allocations by ID; new/reselected tracks
    receive minimum tracking resources. Infeasible remaps fall back to the
    optimizer's usual initializer. A failed step is not transactional: the run
    is marked failed and cannot be continued (construct a fresh instance).
    """
    def __init__(self, config: SimulationConfig, *, seeds: RunSeeds | None = None,
                 warm_start: bool = True):
        if not isinstance(config,SimulationConfig): raise TypeError('config must be SimulationConfig.')
        self.config=config
        self.components=config.build(seeds=seeds)
        self.warm_start=bool(warm_start)
        self.tracks: dict[UID, EKF]={}
        self._steps: list[StepRecord]=[]
        self._records: list[UAVRecord]=[]
        self._life: dict[UID,LifecycleRecord]={}
        self._previous: dict[UID,tuple[float,float]]={}
        self._scan_power: float | None=None
        self._failed=False
        self._initial_entries=tuple(u.uav_id for u in self.components.traffic.initial_entries)
        for u in self.components.traffic.initial_entries:
            self._life[u.uav_id]=LifecycleRecord(u.uav_id,u.entry_time)

    @property
    def finished(self): return len(self._steps)==self.config.n_steps

    def _warm_allocation(self, obj: Objective):
        if not self.warm_start or self._scan_power is None: return None
        pairs=[self._previous.get(uid,(obj.config.tau_min,obj.p_min)) for uid in obj.track_ids]
        a=Allocation(tuple(t for t,p in pairs),tuple(p for t,p in pairs),self._scan_power)
        return a if obj.is_feasible(a.tracking_dwells,a.tracking_powers,a.scan_power) else None

    def step(self) -> StepRecord:
        if self._failed: raise RuntimeError('Previous step failed; construct a fresh Simulation.')
        if self.finished: raise StopIteration('Simulation horizon reached.')
        try: return self._step()
        except Exception:
            self._failed=True
            self.components.scheduler.cancel()
            raise

    def _step(self):
        start=perf_counter(); c=self.config; r=self.components
        entered,departed=r.traffic.step()
        slot=r.traffic.slot; t=r.traffic.time
        arrived=(self._initial_entries if slot==1 else ())+tuple(u.uav_id for u in entered)
        for u in entered: self._life[u.uav_id]=LifecycleRecord(u.uav_id,u.entry_time)
        for u in departed:
            old=self._life[u.uav_id]
            self._life[u.uav_id]=LifecycleRecord(old.uav_id,old.entry_time,old.detection_time,u.exit_time)
            self.tracks.pop(u.uav_id,None)
        # Existing tracks refer to the previous common observation timestamp.
        for ekf in self.tracks.values(): ekf.predict()
        prior={uid:ekf.tracking_cost() for uid,ekf in self.tracks.items()}
        weights=c.scheduling.weights_for(self.tracks)
        obj=r.scheduler.plan(r.scanner,self.tracks,c.objective,weights)
        initial=self._warm_allocation(obj)
        opt=r.optimizer.optimize(obj,initial=initial)
        a=opt.allocation; res=opt.result; limits=res.constraints
        if not obj.is_feasible(a.tracking_dwells,a.tracking_powers,a.scan_power):
            raise RuntimeError('Optimizer returned an infeasible allocation.')
        allocated=dict(zip(obj.track_ids,zip(a.tracking_dwells,a.tracking_powers)))
        observations={}
        for uid,(tau,power) in allocated.items():
            z=r.radar.measure(r.traffic.active[uid].state,tau,power)
            self.tracks[uid].update(z,tau,power)
            observations[uid]=tuple(map(float,z))
        for uid in obj.deferred_track_ids: self.tracks[uid].skip_update()
        r.scheduler.complete(obj)
        scan_time=res.scan_metrics.scan_time  # clamped roundoff, same as objective
        discoveries=r.scanner.scan(r.traffic.active,self.tracks.keys(),scan_time,a.scan_power)
        new_ids=[]
        for d in discoveries:
            uid=d.uav_id
            self.tracks[uid]=r.scanner.initialize_track(d,**c.ekf.track_kwargs())
            old=self._life[uid]
            self._life[uid]=LifecycleRecord(uid,old.entry_time,t,old.departure_time)
            observations[uid]=tuple(map(float,d.measurement)); new_ids.append(uid)
        new_set=set(new_ids); deferred=set(obj.deferred_track_ids)
        ages=r.scheduler.wait_slots; all_weights=c.scheduling.weights_for(self.tracks)
        rows=[]
        for uid,u in r.traffic.active.items():
            ekf=self.tracks.get(uid); true=tuple(map(float,u.state))
            status=('selected' if uid in allocated else 'deferred' if uid in deferred else
                    'discovered' if uid in new_set else 'undetected')
            tau,power=allocated.get(uid,(0.,0.))
            x=None if ekf is None else tuple(map(float,ekf.state))
            P=None if ekf is None else tuple(tuple(map(float,row)) for row in ekf.covariance)
            err=None if x is None else float(np.linalg.norm(u.state[:2]-np.asarray(x[:2])))
            verr=None if x is None else float(np.linalg.norm(u.state[2:]-np.asarray(x[2:])))
            rows.append(UAVRecord(slot,t,uid,status,true,x,P,prior.get(uid),
                         None if ekf is None else ekf.tracking_cost(),err,verr,
                         all_weights.get(uid),tau,power,tau*power,
                         None if ekf is None else ages.get(uid,0),observations.get(uid)))
        errors=[row.position_error for row in rows if row.position_error is not None]
        rmse=float(np.sqrt(np.mean(np.square(errors)))) if errors else None
        history=tuple(BlockRecord(h.iteration,h.block,h.result.utility,h.result.tracking_cost,
                     h.result.scanning_performance,h.evaluations,h.allocation) for h in opt.history)
        self._previous=allocated; self._scan_power=a.scan_power
        step=StepRecord(slot,t,arrived,tuple(u.uav_id for u in departed),obj.track_ids,
                        obj.deferred_track_ids,tuple(new_ids),len(r.traffic.active),len(self.tracks),
                        len(r.traffic.active)-len(self.tracks),res.tracking_cost,res.utility,
                        res.scanning_performance,res.scan_metrics.max_range,res.scan_metrics.beam_count,
                        res.scan_metrics.beam_dwell,limits.tracking_time,scan_time,a.scan_power,
                        limits.tracking_energy,res.scan_metrics.energy,
                        limits.tracking_energy+res.scan_metrics.energy,limits.tracking_time/c.dt,
                        (limits.tracking_energy+res.scan_metrics.energy)/c.objective.energy_max,
                        rmse,opt.elapsed_seconds,perf_counter()-start,opt.evaluations,opt.iterations,
                        opt.stop_reason,initial is not None,a,history)
        self._records.extend(rows); self._steps.append(step)
        return step

    def result(self) -> SimulationResult:
        """Snapshot of completed steps, including a partial run if requested."""
        if self._failed: raise RuntimeError('Run failed; no consistent result snapshot.')
        return SimulationResult(self.config,self.components.seeds,self.warm_start,tuple(self._steps),
                                tuple(self._records),tuple(self._life.values()))

    def run(self, *, on_step: Callable[[StepRecord],None] | None = None) -> SimulationResult:
        while not self.finished:
            record=self.step()
            if on_step is not None: on_step(record)
        return self.result()


def run_simulation(config: SimulationConfig, *, seeds: RunSeeds | None = None,
                   warm_start: bool = True, on_step=None) -> SimulationResult:
    return Simulation(config,seeds=seeds,warm_start=warm_start).run(on_step=on_step)


if __name__=='__main__':
    from config import TrafficConfig,ObjectiveConfig,OptimizerConfig,EKFConfig
    # Small illustrative offline experiment, not finalized research settings.
    config=SimulationConfig(duration=20.,traffic=TrafficConfig('scheduled',arrival_times=(0.,5.,10.)),
        objective=ObjectiveConfig(energy_max=1.,scan_time_min=.5),
        ekf=EKFConfig(initial_velocity=(12.5,0.),q=0.1),
        optimizer=OptimizerConfig(initial_samples=2,bo_evaluations=5,candidate_pool=48,max_iterations=2,seed=None),
        scanning=ScanningConfig(beam_spacing_deg=5,pd=0.8,pfa=1e-6))
    result=run_simulation(config,on_step=lambda s: print(f't={s.time:5.1f}s | active={s.active_count} | selected={len(s.selected_ids)} | deferred={len(s.deferred_ids)} | new={len(s.detected_ids)} | coverage={s.coverage:.3f} | E={s.total_energy:.4f} J'))
    print(json.dumps(result.summary(),indent=2))
