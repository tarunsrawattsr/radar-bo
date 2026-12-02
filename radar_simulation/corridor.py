"""Two-dimensional rectangular UAV corridor geometry (SI units).

No UAV motion, radar equations, tracking or resource allocation is performed
here. Coordinates define an axis-aligned rectangle in a Cartesian plane.
"""
from dataclasses import InitVar, dataclass, field
from itertools import product
from math import atan2, ceil, degrees, hypot, isfinite, pi, sqrt

from scipy.integrate import quad


@dataclass(frozen=True)
class Corridor:
    """Rectangle specified by [(x1, x2), (y1, y2)], in metres.

    Endpoint order is preserved in corners; bounds are normalized internally.
    Radar coordinates are optional and default to the origin.
    """

    coordinates: InitVar[list[tuple[float, float]]]
    radar_x: float = 0.0
    radar_y: float = 0.0
    x_min: float = field(init=False)
    x_max: float = field(init=False)
    y_min: float = field(init=False)
    y_max: float = field(init=False)
    _corners: tuple = field(init=False, repr=False)

    def __post_init__(self, coordinates):
        try:
            (x1, x2), (y1, y2) = coordinates
            x1, x2, y1, y2 = map(float, (x1, x2, y1, y2))
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("Expected [(x1, x2), (y1, y2)].") from exc

        if not all(isfinite(v) for v in
                   (x1, x2, y1, y2, self.radar_x, self.radar_y)):
            raise ValueError("Coordinates must be finite.")
        if x1 == x2 or y1 == y2:
            raise ValueError("Both axis intervals must have nonzero extent.")

        object.__setattr__(self, "_corners",
                           tuple(product((x1, x2), (y1, y2))))
        object.__setattr__(self, "x_min", min(x1, x2))
        object.__setattr__(self, "x_max", max(x1, x2))
        object.__setattr__(self, "y_min", min(y1, y2))
        object.__setattr__(self, "y_max", max(y1, y2))

    @property
    def length(self):
        return self.x_max - self.x_min

    @property
    def width(self):
        return self.y_max - self.y_min

    @property
    def area(self):
        return self.length * self.width

    @property
    def corners(self):
        """Four vertices in Cartesian product order (not polygon order)."""
        return list(self._corners)

    def contains(self, x, y):
        """True for points inside or on the corridor boundary."""
        return self.x_min <= x <= self.x_max and self.y_min <= y <= self.y_max

    def range_bounds(self):
        """Nearest and farthest corridor distances from the radar, in m."""
        dx = max(self.x_min - self.radar_x, 0.0, self.radar_x - self.x_max)
        dy = max(self.y_min - self.radar_y, 0.0, self.radar_y - self.y_max)
        r_min = hypot(dx, dy)
        r_max = max(hypot(x - self.radar_x, y - self.radar_y)
                    for x, y in self.corners)
        return r_min, r_max

    def angular_bounds(self):
        """Unwrapped (theta_min, theta_max) in radians, CCW from +x.

        Find the shortest circular arc containing the noncoincident corners.
        A radar strictly inside the rectangle requires a full circle.
        theta_min is in [-pi, pi); theta_max may exceed pi.
        """
        if (self.x_min < self.radar_x < self.x_max and
                self.y_min < self.radar_y < self.y_max):
            return -pi, pi
        angles = sorted(atan2(y - self.radar_y, x - self.radar_x) % (2*pi)
                        for x, y in self.corners
                        if (x, y) != (self.radar_x, self.radar_y))
        gaps = [b - a for a, b in zip(angles, angles[1:])]
        gaps.append(angles[0] + 2*pi - angles[-1])
        i = max(range(len(gaps)), key=gaps.__getitem__)
        start = (angles[(i + 1) % len(angles)] + pi) % (2*pi) - pi
        return start, start + (2*pi - gaps[i])

    @property
    def angular_span(self):
        """Corridor angular span in radians."""
        low, high = self.angular_bounds()
        return high - low

    def beam_count(self, beam_spacing_deg):
        """Geometric beam count for contiguous angular coverage.

        Assumes each beam covers at least its spacing. Does not model
        antenna pattern, overlap losses or steering limitations.
        """
        if not isfinite(beam_spacing_deg) or not 0 < beam_spacing_deg <= 360:
            raise ValueError("Beam spacing must be in (0, 360] degrees.")
        return max(1, ceil(degrees(self.angular_span) / beam_spacing_deg))

    def detectable_area(self, radius):
        """Area of rectangle intersected with a disk centred on the radar.

        Assumes the entire corridor angular sector is scanned uniformly.
        The input radius is supplied by a separate model; no radar link
        budget is evaluated here. Numerical integration is deterministic.
        """
        if not isfinite(radius) or radius < 0:
            raise ValueError("Radius must be finite and nonnegative.")
        r_min, r_max = self.range_bounds()
        if radius <= r_min:
            return 0.0
        if radius >= r_max:
            return self.area

        # Translate to radar-centred coordinates.
        x0, x1 = self.x_min - self.radar_x, self.x_max - self.radar_x
        y0, y1 = self.y_min - self.radar_y, self.y_max - self.radar_y
        left, right = max(x0, -radius), min(x1, radius)
        if left >= right:
            return 0.0

        def overlap_height(x):
            h = sqrt(max(0.0, (radius - abs(x)) * (radius + abs(x))))
            return max(0.0, min(y1, h) - max(y0, -h))

        # Breakpoints where the circle crosses a horizontal rectangle edge.
        cuts = [0.0]
        for y in (y0, y1):
            if abs(y) < radius:
                x = sqrt((radius - abs(y)) * (radius + abs(y)))
                cuts.extend((-x, x))
        points = sorted({x for x in cuts if left < x < right})
        value, _ = quad(overlap_height, left, right, points=points,
                        epsabs=1e-7, epsrel=1e-9)
        return min(self.area, max(0.0, value))

    def coverage_fraction(self, radius):
        """Fraction of corridor area inside the supplied radius, in [0, 1]."""
        return self.detectable_area(radius) / self.area

    def plot(self, ax=None):
        """Plot the corridor and radar location; matplotlib is optional."""
        import matplotlib.pyplot as plt
        from matplotlib.patches import Rectangle

        if ax is None:
            _, ax = plt.subplots(figsize=(10, 4))
        ax.add_patch(Rectangle((self.x_min, self.y_min), self.length, self.width,
                               facecolor="tab:green", alpha=0.2,
                               edgecolor="tab:green", label="UAV corridor"))
        ax.scatter(self.radar_x, self.radar_y, color="tab:red", marker="^",
                   label="Radar", zorder=3)
        ax.autoscale_view()
        ax.set_aspect("equal", adjustable="box")
        ax.set(xlabel="x (m)", ylabel="y (m)", title="UAV corridor geometry")
        ax.grid(alpha=0.25)
        ax.legend()
        return ax


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plot", action="store_true", help="Show corridor plot")
    args = parser.parse_args()
    corridor = Corridor([(-400, 400), (400, 440)])
    print(f"Corners: {corridor.corners}")
    r_min, r_max = corridor.range_bounds()
    theta_min, theta_max = map(degrees, corridor.angular_bounds())
    print(f"Length: {corridor.length:.1f} m")
    print(f"Width: {corridor.width:.1f} m")
    print(f"Area: {corridor.area:.1f} m^2")
    print(f"Angular bounds: [{theta_min:.3f}, {theta_max:.3f}] deg")
    print(f"Angular span: {degrees(corridor.angular_span):.3f} deg")
    print(f"Range bounds: [{r_min:.3f}, {r_max:.3f}] m")
    print(f"Contains (1400, 0): {corridor.contains(1400, 0)}")
    print(f"Coverage at illustrative radius 1400 m: "
          f"{corridor.coverage_fraction(1400):.4%}")
    if args.plot:
        import matplotlib.pyplot as plt
        corridor.plot()
        plt.show()
