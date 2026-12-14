"""First-order imaging with independent ray-height and slope limits."""

from dataclasses import dataclass
import numpy as np


def space(d):
    return np.array([[1.0, d], [0.0, 1.0]])


def lens(f):
    return np.array([[1.0, 0.0], [-1 / f, 1.0]])


@dataclass(frozen=True)
class Relay:
    """Lengths in mm and ray slopes in radians in the paraxial approximation."""

    f1: float = 30.0
    f2: float = 15.0
    core: float = 0.18
    half_angle: float = 0.05

    def __post_init__(self):
        if not all(
            np.isfinite(v) and v > 0
            for v in (self.f1, self.f2, self.core, self.half_angle)
        ):
            raise ValueError("Positive finite parameters required")

    def matrix(self, offset=0.0, gap=None):
        """Offset increases the distance from the input face to the first lens."""
        spacing = self.f1 + self.f2 if gap is None else gap
        if not (
            np.isfinite(spacing)
            and spacing >= 0
            and np.isfinite(offset)
            and self.f1 + offset > 0
        ):
            raise ValueError("Invalid relay geometry")
        return (
            space(self.f2)
            @ lens(self.f2)
            @ space(spacing)
            @ lens(self.f1)
            @ space(self.f1 + offset)
        )

    def width(self, offset=0.0):
        """Full geometric support for a rectangular input in ray phase space."""
        a, b = self.matrix(offset)[0]
        return abs(a) * self.core + 2 * abs(b) * self.half_angle

    def contrast(self, offset, period):
        """Absolute transfer of a sinusoidal pattern for independent uniform inputs."""
        if not np.isfinite(period) or period <= 0:
            raise ValueError("Invalid spatial period")
        a, b = self.matrix(offset)[0]
        return abs(
            np.sinc(a * self.core / period) * np.sinc(2 * b * self.half_angle / period)
        )

    def corner_rays(self, offset=0.0):
        """Trace the four corners through the optical system."""
        self.matrix(offset)
        slopes = np.array([-1.0, 1.0, -1.0, 1.0]) * self.half_angle
        heights = np.array([-1.0, -1.0, 1.0, 1.0]) * self.core / 2
        l1 = heights + (self.f1 + offset) * slopes
        slopes = slopes - l1 / self.f1
        l2 = l1 + (self.f1 + self.f2) * slopes
        end = l2 + self.f2 * (slopes - l2 / self.f2)
        return np.cumsum([0, self.f1 + offset, self.f1 + self.f2, self.f2]), np.stack(
            [heights, l1, l2, end]
        )


def select_peak(settings, scores, *, min_span):
    """Select an interior global maximum, rejecting flat and clipped scans."""
    x, y = np.asarray(settings, float), np.asarray(scores, float)
    if (
        x.ndim != 1
        or x.shape != y.shape
        or x.size < 3
        or not np.isfinite([*x, *y, min_span]).all()
        or min_span < 0
        or (np.diff(x) <= 0).any()
    ):
        raise ValueError("Invalid scan")
    if np.ptp(y) <= min_span or (y == y.max()).sum() != 1:
        return None
    i = int(y.argmax())
    if i == 0 or i == len(y) - 1:
        return None
    return float(x[i])
