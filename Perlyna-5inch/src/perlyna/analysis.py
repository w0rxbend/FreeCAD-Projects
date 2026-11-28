"""Why Perlyna is shaped the way it is: two small studies, numbers only.

wheelbase_study()  how small the quad can be: the props' tip gap, and how far each prop disc stays from
                   the pebble (the top shell's widest outline, wherever it is inside the props' band).
arm_study()        the 5 mm arm as a cantilever from the body to the motor: uniform widths against the
                   fully stressed taper. Beam theory (Euler-Bernoulli), woven carbon: E 60 GPa, 600 MPa.
"""

from dataclasses import dataclass
from math import hypot, pi, sqrt

import numpy as np

from perlyna import geometry as GEO
from perlyna import params as P

E = P.E_CARBON
STRENGTH = P.STRENGTH
RHO = 1.55e-3
TIP_MASS = 40.0  # g: a 2207 motor and a 5.1" prop


@dataclass
class Arm:
    name: str
    mass: float
    k_vertical: float
    k_side: float
    f_vertical: float
    f_side: float
    freq: float


def beam(name: str, width, t: float = P.T_PLATE, n: int = 400) -> Arm:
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
    rows = [beam(f"uniform {w:g} mm", lambda x, w=w: w) for w in (12.0, 16.0, P.W_CLAMP)]
    rows.append(beam(f"taper {P.W_CLAMP:g} -> {P.W_MIN:g} mm, 4 mm thick", P.arm_width, t=4.0))
    rows.append(beam(f"taper {P.W_CLAMP:g} -> {P.W_MIN:g} mm (Perlyna)", P.arm_width))
    return rows


def chosen() -> Arm:
    return arm_study()[-1]


@dataclass
class Wheelbase:
    wheelbase: float
    tip_gap: float
    pebble_clearance: float  # mm from the shell's widest outline to the nearest prop's keepout circle


def wheelbase_study() -> list[Wheelbase]:
    out = []
    pts = GEO.body_points()
    skin = P.GAP + P.T_SHELL  # the top shell's footprint is the plate's body grown by this
    for wb in (211.4, 220.0, 225.0, 230.0, P.WHEELBASE, 240.0):
        a = wb / 2 / sqrt(2)
        clear = (
            min(hypot(sx * a - x, sy * a - y) for x, y in pts for sx in (1, -1) for sy in (1, -1))
            - P.PROP_KEEPOUT
            - skin
        )
        out.append(Wheelbase(wb, wb / sqrt(2) - P.PROP_D, clear))
    return out


def tables() -> str:
    out = [
        "wheelbase  tip gap  pebble clearance (footprint, all heights)",
        "-" * 60,
    ]
    for w in wheelbase_study():
        out.append(f"{w.wheelbase:9.1f} {w.tip_gap:8.1f} {w.pebble_clearance:10.1f}")
    out += [""]
    head = f"{'arm, body to motor':36s} {'g':>5s} {'k up':>6s} {'k side':>7s} {'F up':>6s} {'F side':>7s} {'f1 Hz':>6s}"
    out += [head, "-" * len(head)]
    for a in arm_study():
        out.append(
            f"{a.name:36s} {a.mass:5.1f} {a.k_vertical:6.1f} {a.k_side:7.1f} {a.f_vertical:6.0f} {a.f_side:7.0f}"
            f" {a.freq:6.0f}"
        )
    return "\n".join(out)
