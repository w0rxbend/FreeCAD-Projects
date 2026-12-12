"""Structural and layout studies for Buran 7-inch: wheelbase clearance and Euler-Bernoulli arm cantilever."""

from dataclasses import dataclass
from math import hypot, pi, sqrt

import numpy as np

from buran import params as P

E = P.E_CARBON
STRENGTH = P.STRENGTH
RHO = 1.55e-3
TIP_MASS = 62.0  # g: 2806.5 motor + 7" prop + TPU motor pod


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
    rows = [beam(f"uniform {w:g} mm, 6 mm", lambda x, w=w: w) for w in (14.0, 18.0, P.W_CLAMP)]
    rows.append(beam(f"taper {P.W_CLAMP:g} -> {P.W_MIN:g} mm, 5 mm", P.arm_width, t=5.0))
    rows.append(beam(f"taper {P.W_CLAMP:g} -> {P.W_MIN:g} mm, 6 mm (Buran)", P.arm_width, t=P.T_ARM))
    return rows


def chosen() -> Arm:
    return arm_study()[-1]


@dataclass
class Wheelbase:
    wheelbase: float
    tip_gap: float
    body_clearance: float


def wheelbase_study() -> list[Wheelbase]:
    out = []
    pts = P.BODY_HALF + [(-x, y) for x, y in reversed(P.BODY_HALF)][1:-1]
    skin = P.GAP + P.WALL
    for wb in (284.0, 290.0, P.WHEELBASE, 304.0, 312.0):
        a = wb / 2 / sqrt(2)
        clear = (
            min(hypot(sx * a - x, sy * a - y) for x, y in pts for sx in (1, -1) for sy in (1, -1))
            - P.PROP_KEEPOUT
            - skin
        )
        out.append(Wheelbase(wb, wb / sqrt(2) - P.PROP_D, clear))
    return out


def tables() -> str:
    out = ["wheelbase  tip gap  shell clearance (mm)", "-" * 48]
    for w in wheelbase_study():
        out.append(f"{w.wheelbase:9.1f} {w.tip_gap:8.1f} {w.body_clearance:10.1f}")
    out += [""]
    head = (
        f"{'arm, clamp to motor':38s} {'g':>5s} {'k up':>6s} {'k side':>7s} {'F up':>6s} {'F side':>7s} {'f1 Hz':>6s}"
    )
    out += [head, "-" * len(head)]
    for a in arm_study():
        out.append(
            f"{a.name:38s} {a.mass:5.1f} {a.k_vertical:6.1f} {a.k_side:7.1f} {a.f_vertical:6.0f} {a.f_side:7.0f}"
            f" {a.freq:6.0f}"
        )
    return "\n".join(out)
