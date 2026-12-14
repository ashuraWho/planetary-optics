"""Planar kinematics for a virtual two-link positioning experiment."""

from dataclasses import dataclass
from math import atan2, acos, isfinite, sin, cos, hypot


@dataclass(frozen=True)
class Arm:
    first: float = 120.0
    second: float = 100.0

    def __post_init__(self):
        if not all(isfinite(x) and x > 0 for x in (self.first, self.second)):
            raise ValueError("Invalid link length")

    def inverse(self, x, z):
        """Positive elbow solution. An ideal wrist keeps the optical axis vertical."""
        r = hypot(x, z)
        if not abs(self.first - self.second) < r < self.first + self.second:
            raise ValueError("Unreachable point or singular boundary")
        c = (r * r - self.first**2 - self.second**2) / (2 * self.first * self.second)
        elbow = acos(min(1.0, max(-1.0, c)))
        shoulder = atan2(z, x) - atan2(
            self.second * sin(elbow), self.first + self.second * cos(elbow)
        )
        return shoulder, elbow

    def forward(self, shoulder, elbow):
        return tuple(
            self.first * f(shoulder) + self.second * f(shoulder + elbow)
            for f in (cos, sin)
        )
