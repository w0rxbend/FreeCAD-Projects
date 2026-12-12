"""Euler-Bernoulli arm cantilever and wheelbase study for Valkyria 7"."""

from dataclasses import dataclass
from itertools import combinations
from math import hypot, pi, sqrt

import numpy as np

from valkyria import params as P

E = P.E_CARBON
STRENGTH = P.STRENGTH
RHO = 1.55e-3
TIP_MASS = 62.0


@dataclass
class Arm:
    name: str
    mass: float
    k_vertical: float
    k_side: float
    f_vertical: float
    f_side: float
    freq: float


def beam(name: str, width, t: float = P.T_ARM, n: int = 400) -> Arm:
    u = np.linspace(P.U_CLAMP, P.U_MOTOR, n)
    b = np.array([width(x) for x in u])
    m = P.U_MOTOR - u
    du = u[1] - u[0]
    iv, iside = b * t**3 / 12, t * b**3 / 12
    k_v = 1 / np.trapezoid(m**2 / (E * iv), dx=du)
    k_s = 1 / np.trapezoid(m**2 / (E * iside), dx=du)
    with np.errstate(divide="ignore"):
        fv = STRENGTH * b * t**2 / (6 * m)
        fs = STRENGTH * t * b**2 / (6 * m)
    mass = RHO * t * np.trapezoid(b, dx=du)
    freq = sqrt(k_v * 1000 / ((TIP_MASS + 0.24 * mass) / 1000)) / (2 * pi)
    return Arm(name, mass, k_v, k_s, float(fv[:-1].min()), float(fs[:-1].min()), freq)


def arm_study() -> list[Arm]:
    rows = [beam(f"uniform {w:g} mm, {P.T_ARM:g} mm", lambda x, w=w: w) for w in (14.0, 18.0, P.W_CLAMP)]
    rows.append(beam(f"taper {P.W_CLAMP:g} -> {P.W_MIN:g} mm, 5 mm", P.arm_width, t=5.0))
    rows.append(beam(f"taper {P.W_CLAMP:g} -> {P.W_MIN:g} mm, {P.T_ARM:g} mm (Valkyria-7inch)", P.arm_width, t=P.T_ARM))
    return rows


def chosen() -> Arm:
    return arm_study()[-1]


def min_tip_gap() -> float:
    return min(hypot(a[0] - b[0], a[1] - b[1]) - P.PROP_D for a, b in combinations(P.MOTORS.values(), 2))


def tables() -> str:
    out = [
        f"layout: {P.LAYOUT}, wheelbase: {P.WHEELBASE:.1f} mm, min prop tip gap: {min_tip_gap():.1f} mm",
        "",
    ]
    head = (
        f"{'arm, clamp to motor':40s} {'g':>5s} {'k up':>6s} {'k side':>7s} {'F up':>6s} {'F side':>7s} {'f1 Hz':>6s}"
    )
    out += [head, "-" * len(head)]
    for a in arm_study():
        out.append(
            f"{a.name:40s} {a.mass:5.1f} {a.k_vertical:6.1f} {a.k_side:7.1f} {a.f_vertical:6.0f} {a.f_side:7.0f}"
            f" {a.freq:6.0f}"
        )
    return "\n".join(out)
