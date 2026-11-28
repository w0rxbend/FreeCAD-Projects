"""Why Lebid is shaped the way it is: two small studies, numbers only.

layout_study()  where the motors go: true X against a wide X, for the room left between the front props
                (the nose channel) and the gaps between prop tips.
arm_study()     the arm as a cantilever from the tub's wall to the motor: a flat printed plank (what a
                carbon arm becomes when you print it), a solid arm as tall as Lebid's, and Lebid's
                two-chord truss.

Beam theory (Euler-Bernoulli). Printed PA-CF, loaded along its layers (the arms are printed lying flat,
so bending stretches the extruded lines, not the bonds between layers): E 4.2 GPa, strength 60 MPa,
1.2 g/cm3 printed solid. Those are typical data-sheet values for the X-Y direction, not measured here.
"""

from dataclasses import dataclass
from math import hypot, pi, sqrt

import numpy as np

from lebid import geometry as GEO
from lebid import params as P

E = 4_200.0  # MPa
STRENGTH = P.STRENGTH
RHO = 1.2e-3  # g / mm3
TIP_MASS = 33.0  # g: a 2004 motor, a 3.5 inch prop, nut and screws
QUAD = "front_right"


@dataclass
class Layout:
    name: str
    x: float
    y: float
    diagonal: float
    nose_channel: float  # mm: |x| below this is clear of every prop disc at any y
    tip_gap_side: float  # front prop to rear prop
    tip_gap_front: float  # left prop to right prop
    roll_inertia: float  # of the four motors, relative to the chosen layout
    pitch_inertia: float


def _layout(name, x, y) -> Layout:
    return Layout(
        name,
        x,
        y,
        2 * hypot(x, y),
        x - P.PROP_KEEPOUT,
        2 * y - P.PROP_D,
        2 * x - P.PROP_D,
        x**2 / P.X_M**2,
        y**2 / P.Y_M**2,
    )


def layout_study() -> list[Layout]:
    a_tight = (P.PROP_D + P.TIP_GAP_MIN) / 2
    a_nose = P.X_M
    return [
        _layout("true X, smallest for the tip gap", a_tight, a_tight),
        _layout("true X, wide enough for the nose", a_nose, a_nose),
        _layout("wide X (Lebid)", P.X_M, P.Y_M),
    ]


@dataclass
class Arm:
    name: str
    mass: float  # g, the free length (tub wall to collar)
    k_vertical: float  # N/mm at the motor
    k_side: float
    f_vertical: float  # N at the motor that brings the most loaded line to the strength
    f_side: float
    freq: float  # Hz, first bending mode with the motor on the tip


def beam(name: str, height, chord=None, scale: float = 1.0, n: int = 400) -> Arm:
    """chord None: a solid arm; else a function of u giving each chord's width where the windows are."""
    _s, _d, _n, length = GEO.arm_axes(QUAD)
    u = np.linspace(P.U_ROOT, GEO.u_collar(QUAD), n)
    w = scale * np.array([GEO.arm_half_width(QUAD, x) for x in u])
    h = np.array([height(x) for x in u])
    m = length - u  # moment arm of a load on the motor's axis
    du = u[1] - u[0]
    u0, u1 = GEO.window_zone(QUAD)
    c = np.array([min(chord(x), wx) if chord else wx for x, wx in zip(u, w, strict=True)])
    open_ = (u > u0) & (u < u1) & (c < w - 1.0)  # where there are windows
    iv = np.where(open_, 2 * c * h**3 / 12, 2 * w * h**3 / 12)
    iside = np.where(open_, 2 * (h * c**3 / 12 + c * h * (w - c / 2) ** 2), h * (2 * w) ** 3 / 12)
    area = np.where(open_, 2 * c * h, 2 * w * h)
    k_v = 1 / np.trapezoid(m**2 / (E * iv), dx=du)
    k_s = 1 / np.trapezoid(m**2 / (E * iside), dx=du)
    fv = STRENGTH * iv / (h / 2 * m)
    fs = STRENGTH * iside / (w * m)
    mass = RHO * np.trapezoid(area, dx=du)
    if open_.any():  # the diagonal ribs across the windows
        bays = GEO.N_BAYS
        bay = (u1 - u0) / bays
        gap = [
            2 * (GEO.arm_half_width(QUAD, u0 + bay * (k + 0.5)) - min(chord(u0 + bay * (k + 0.5)), 99))
            for k in range(bays)
        ]
        mass += RHO * P.RIB * sum(hypot(bay, g) for g in gap) * float(np.mean(h[open_]))
    freq = sqrt(k_v * 1000 / ((TIP_MASS + 0.24 * mass) / 1000)) / (2 * pi)
    return Arm(name, mass, k_v, k_s, float(fv.min()), float(fs.min()), freq)


def arm_study() -> list[Arm]:
    def top(x):
        return GEO.arm_top(QUAD, x)

    def stressed(x):
        return GEO.chord_width(QUAD, x)

    thin = P.CHORD_MIN
    lebid = beam("truss, fully stressed chords (Lebid)", top, stressed)
    solid = beam("", top)
    narrow = beam("solid, as tall, narrowed to Lebid's mass", top, scale=lebid.mass / solid.mass)
    return [
        beam("flat plank 5 mm, same outline", lambda x: 5.0),
        beam("flat plank 8 mm, same outline", lambda x: 8.0),
        beam(f"solid, {P.Z_ROOT:g} -> {P.Z_COLLAR:g} mm tall", top),
        beam(f"truss, chords {thin:g} mm, {P.Z_ROOT:g} -> {P.Z_COLLAR:g} mm", top, lambda x: thin),
        narrow,
        lebid,
    ]


def chosen() -> Arm:
    return arm_study()[-1]


def tables() -> str:
    out = [f"Layout (prop keepout radius {P.PROP_KEEPOUT:.1f} mm)"]
    head = (("X", 6), ("Y", 6), ("diag", 6), ("nose", 6), ("gap F-R", 8), ("gap L-R", 8), ("roll I", 7), ("pitch I", 7))
    out.append(f"{'':38s} " + " ".join(f"{h:>{w}s}" for h, w in head))
    for r in layout_study():
        out.append(
            f"{r.name:38s} {r.x:6.1f} {r.y:6.1f} {r.diagonal:6.1f} {r.nose_channel:6.1f} {r.tip_gap_side:8.1f}"
            f" {r.tip_gap_front:8.1f} {r.roll_inertia:7.2f} {r.pitch_inertia:7.2f}"
        )
    out.append("")
    out.append(f"Arm, tub wall to motor collar; load on the motor axis; E {E / 1000:g} GPa, strength {STRENGTH:g} MPa")
    out.append(f"{'':40s} {'g':>5s} {'k up':>6s} {'k side':>7s} {'F up':>6s} {'F side':>7s} {'Hz':>5s}")
    for r in arm_study():
        out.append(
            f"{r.name:40s} {r.mass:5.1f} {r.k_vertical:6.1f} {r.k_side:7.1f} {r.f_vertical:6.0f}"
            f" {r.f_side:7.0f} {r.freq:5.0f}"
        )
    return "\n".join(out)
