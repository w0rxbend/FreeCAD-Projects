"""Why Koral is shaped the way it is: numbers only.

layout_study()  where the motors go: true X at three tip gaps against a wide and a stretched X.
arm_study()     each arm as a cantilever from the keel wall to the motor: a flat printed plank (picture 1),
                a plank thick enough to match Koral's vertical strength, a Lebid-style plan truss sized
                for the same strength, Koral's T-beam with a solid web, and Koral as built.
layer_checks()  the printed layers: interlayer shear in the web, the chord's lines where it slopes,
                the shin bent across its layers by a sideways or fore-aft blow on the foot.

Beam theory (Euler-Bernoulli) on the gross sections, windows included (where a window cuts the web the
section is flange + bead only); the shear flexibility of the struts between windows is not modelled,
so real stiffness is lower than the table says. Material: printed PA-CF, data-sheet class values,
not measured: along the lines E 4.2 GPa and 60 MPa; across the layers 25 MPa; layer-bond shear 18 MPa;
1.2 g/cm3 printed solid.
"""

from dataclasses import dataclass
from math import atan, cos, degrees, hypot, pi, sin, sqrt

import numpy as np

from koral import geometry as GEO
from koral import params as P

E = P.E_XY
STRENGTH = P.STRENGTH
RHO = 1.2e-3  # g / mm3
TIP_MASS = 40.0  # g: a 2207 motor, a 5 inch prop, nut and screws


# --- layout --------------------------------------------------------------------------------------
@dataclass
class Layout:
    name: str
    x: float
    y: float
    diagonal: float
    gap_side: float  # left prop to right prop
    gap_fore_aft: float
    arm: float  # keel wall to motor, the longest arm
    battery_clear: float  # prop disc to the battery's footprint, the closest
    roll_inertia: float  # of the four motors, relative to Koral
    pitch_inertia: float
    same_arms: bool


BATTERY_BOX = (17.5, P.STRAP_Y - 37.5, P.STRAP_Y + 37.5)  # half width, y0, y1 of the 35 x 75 pack


def _battery_clear(x: float, y: float) -> float:
    hw, y0, y1 = BATTERY_BOX
    out = []
    for sx in (1, -1):
        for sy in (1, -1):
            mx, my = sx * x, sy * y
            dx = max(abs(mx) - hw, 0.0)
            dy = max(y0 - my, my - y1, 0.0)
            out.append(hypot(dx, dy) - P.PROP_D / 2)
    return min(out)


def _layout(name, x, y) -> Layout:
    r = hypot(x, y)
    return Layout(
        name,
        x,
        y,
        2 * r,
        2 * x - P.PROP_D,
        2 * y - P.PROP_D,
        r - GEO.r_wall(),
        _battery_clear(x, y),
        x**2 / P.X_M**2,
        y**2 / P.Y_M**2,
        abs(x - y) < 1e-9,
    )


def layout_study() -> list[Layout]:
    def tx(gap):
        return (P.PROP_D + gap) / 2

    nose = 15.0 + P.PROP_KEEPOUT  # Lebid's rule: a 15 mm channel for the camera between the front discs
    return [
        _layout("true X, tip gap 20", tx(20), tx(20)),
        _layout(f"true X, tip gap {P.TIP_GAP:g} (Koral)", P.X_M, P.Y_M),
        _layout("true X, tip gap 35", tx(35), tx(35)),
        _layout("wide X (Lebid rule: 15 mm nose channel)", nose, tx(20)),
        _layout("stretched X", tx(20), tx(35)),
    ]


# --- sections ------------------------------------------------------------------------------------
@dataclass
class Section:
    area: float
    i_v: float  # about the horizontal axis through the centroid
    i_lat: float  # about the vertical axis
    c_v: float  # farthest fibre from the neutral axis, up or down
    c_lat: float
    zc: float  # neutral axis height
    rects: list  # (y0, y1, z0, z1) pieces, for the shear flow
    bead: tuple | None  # (z, r)


def _poly_props(pts) -> tuple[float, float, float, float]:
    """Area, centroid height, and second moments about z = 0 and about y = 0 of a polygon (y, z)."""
    a = cz = izz = iyy = 0.0
    for (y0, z0), (y1, z1) in zip(pts, pts[1:] + pts[:1], strict=True):
        c = y0 * z1 - y1 * z0
        a += c / 2
        cz += (z0 + z1) * c / 6
        izz += (z0 * z0 + z0 * z1 + z1 * z1) * c / 12
        iyy += (y0 * y0 + y0 * y1 + y1 * y1) * c / 12
    s = 1 if a > 0 else -1
    return s * a, cz / a, s * izz, s * iyy


def _section(rects: list, bead=None) -> Section:
    """rects: (y0, y1, z0, z1) pieces; bead: (z of its centre, its outline about the centre) or None."""
    a = sum((y1 - y0) * (z1 - z0) for y0, y1, z0, z1 in rects)
    sz = sum((y1 - y0) * (z1 - z0) * (z0 + z1) / 2 for y0, y1, z0, z1 in rects)
    if bead:
        ab, cb, izb, iyb = _poly_props(bead[1])
        a += ab
        sz += ab * (bead[0] + cb)
    zc = sz / a
    iv = sum((y1 - y0) * ((z1 - zc) ** 3 - (z0 - zc) ** 3) / 3 for y0, y1, z0, z1 in rects)
    il = sum((z1 - z0) * (y1**3 - y0**3) / 3 for y0, y1, z0, z1 in rects)
    zs = [z for r in rects for z in r[2:]]
    if bead:
        # about the bead's own centre, then moved to the section's neutral axis
        iv += izb - ab * cb**2 + ab * (bead[0] + cb - zc) ** 2
        il += iyb
        zs += [bead[0] + p[1] for p in bead[1]]
    cv = max(abs(z - zc) for z in zs)
    cl = max(max(abs(r[0]), abs(r[1])) for r in rects)
    return Section(a, iv, il, cv, cl, zc, rects, bead)


def _web_gap(r: float) -> tuple[float, float] | None:
    """The z range a web window opens at r, if any."""
    for w in GEO.web_windows():
        zs = []
        for (r0, z0), (r1, z1) in zip(w, w[1:] + w[:1], strict=True):
            if (r0 - r) * (r1 - r) <= 0 and r0 != r1:
                zs.append(z0 + (z1 - z0) * (r - r0) / (r1 - r0))
        if len(zs) >= 2:
            return (min(zs), max(zs))
    return None


def koral_section(r: float, windows: bool = True) -> Section:
    w, t = GEO.flange_half_width(r), P.T_DECK
    rects = []
    win = GEO.flange_window(r, 1) if windows else None
    if win:
        a0, a1 = win
        rects += [(-w, -a1, -t, 0.0), (-a0, a0, -t, 0.0), (a1, w, -t, 0.0)]
    else:
        rects.append((-w, w, -t, 0.0))
    zb = GEO.chord_z(r)
    bead = GEO.bead_section()
    top = zb + max(p[1] for p in bead)  # the web starts where the teardrop's point ends
    hw = P.T_WEB / 2
    gap = _web_gap(r) if windows else None
    if gap:
        if gap[1] < -t:
            rects.append((-hw, hw, gap[1], -t))
        if gap[0] > top:
            rects.append((-hw, hw, top, gap[0]))
    else:
        rects.append((-hw, hw, top, -t))
    return _section(rects, (zb, bead))


def plank_section(r: float, t: float) -> Section:
    w = GEO.flange_half_width(r)
    return _section([(-w, w, -t, 0.0)])


TRUSS_H = (15.0, 8.0)  # a Lebid-style arm scaled to 5": tall at the keel, low at the pad


def truss_height(r: float) -> float:
    r0, r1 = GEO.r_wall(), P.R_M - P.PAD_R
    s = min(max((r - r0) / (r1 - r0), 0.0), 1.0)
    return TRUSS_H[1] + (TRUSS_H[0] - TRUSS_H[1]) * (1 + cos(pi * s)) / 2


def truss_section(r: float, force: float) -> Section:
    """Two plan chords at the flange's edges, each as wide as `force` needs at STRENGTH (>= 2.4)."""
    w, h = GEO.flange_half_width(r), truss_height(r)
    c = max(2.4, 3 * force * (P.R_M - r) / (STRENGTH * h * h))
    c = min(c, w)
    return _section([(-w, -w + c, -h, 0.0), (w - c, w, -h, 0.0)])


# --- the beam ------------------------------------------------------------------------------------
@dataclass
class Arm:
    name: str
    mass: float  # g, keel wall to pad
    k_vertical: float  # N/mm at the motor
    k_side: float
    f_vertical: float  # N at the motor that brings the most loaded fibre to STRENGTH
    f_side: float
    freq: float  # Hz, first bending mode with the motor on the tip


N = 500


def stations() -> np.ndarray:
    return np.linspace(GEO.r_wall(), P.R_M - P.PAD_R, N)


def beam(name: str, section, extra_mass: float = 0.0) -> Arm:
    r = stations()
    secs = [section(x) for x in r]
    m = P.R_M - r
    iv = np.array([s.i_v for s in secs])
    il = np.array([s.i_lat for s in secs])
    cv = np.array([s.c_v for s in secs])
    cl = np.array([s.c_lat for s in secs])
    a = np.array([s.area for s in secs])
    k_v = 1 / np.trapezoid(m**2 / (E * iv), r)
    k_s = 1 / np.trapezoid(m**2 / (E * il), r)
    mass = RHO * np.trapezoid(a, r) + extra_mass
    freq = sqrt(k_v * 1000 / ((TIP_MASS + 0.24 * mass) / 1000)) / (2 * pi)
    return Arm(
        name, mass, k_v, k_s, float((STRENGTH * iv / (cv * m)).min()), float((STRENGTH * il / (cl * m)).min()), freq
    )


def _truss_ribs(force: float) -> float:
    """Mass of a Lebid-style truss's diagonals: four bays, 2 mm ribs, the truss's mean height."""
    r0, r1 = GEO.r_wall() + 5, P.R_M - P.PAD_R - 3.5
    bay = (r1 - r0) / 4
    out = 0.0
    for k in range(4):
        x = r0 + bay * (k + 0.5)
        s = truss_section(x, force)
        gap = 2 * (GEO.flange_half_width(x) - (s.rects[0][1] - s.rects[0][0]))
        out += RHO * 2.0 * hypot(bay, max(gap, 0.0)) * truss_height(x)
    return out


def _plank_for(force: float) -> float:
    lo, hi = 2.0, 30.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if beam("", lambda x, t=mid: plank_section(x, t)).f_vertical < force else (lo, mid)
    return hi


def arm_study() -> list[Arm]:
    koral = beam("Koral as built: flange + web + chord, windows", koral_section)
    f = koral.f_vertical
    t = _plank_for(f)
    rows = [
        beam("flat plank 5 mm, same outline (picture 1)", lambda x: plank_section(x, 5.0)),
        beam(f"flat plank {t:.1f} mm: Koral's vertical strength", lambda x: plank_section(x, t)),
        beam(
            f"Lebid-style plan truss {TRUSS_H[0]:g} -> {TRUSS_H[1]:g} mm, same strength",
            lambda x: truss_section(x, f),
            _truss_ribs(f),
        ),
        beam("Koral, web without windows", lambda x: koral_section(x, windows=False)),
        koral,
    ]
    return rows


def chosen() -> Arm:
    return arm_study()[-1]


# --- the printed layers --------------------------------------------------------------------------
def _shear_flow_peak(sec: Section) -> float:
    """Largest V Q / (I t) over horizontal cuts through the web, per newton of shear: the stress on a
    layer bond (the unibody prints upside down, so every horizontal plane is a layer)."""
    best = 0.0
    zs = sorted({z for r in sec.rects for z in r[2:]})
    lo, hi = zs[0], zs[-1]
    for k in range(1, 80):
        z = lo + (hi - lo) * k / 80
        q, t = 0.0, 0.0
        for y0, y1, z0, z1 in sec.rects:
            if z0 < z:
                top = min(z1, z)
                q += (y1 - y0) * (top - z0) * ((z0 + top) / 2 - sec.zc)
            if z0 < z < z1:
                t += y1 - y0
        if sec.bead and sec.bead[0] + max(p[1] for p in sec.bead[1]) <= z:
            ab, cb, _i, _j = _poly_props(sec.bead[1])
            q += ab * (sec.bead[0] + cb - sec.zc)
        if t > 0:
            best = max(best, abs(q) / (sec.i_v * t))
    return best


@dataclass
class Layers:
    web_shear_per_n: float  # MPa per N of vertical load at the motor, worst solid station
    f_web_shear: float  # N at the motor that brings the layer bonds in the web to SHEAR_Z
    chord_slope: float  # deg, steepest the chord gets before the shin
    f_chord_cross: float  # N at the motor that brings the chord's lines, resolved across layers, to STRENGTH_Z
    f_foot_side: float  # N sideways on one foot (across the arm) that brings the shin to STRENGTH_Z
    f_foot_fore_aft: float  # N along the arm on one foot, shin alone (the chord's support ignored)
    f_foot_up: float  # N up on one foot (landing) that brings the arm to STRENGTH
    pad_pull_through: float  # N per motor screw: head (5.5 mm) shearing out of the 5 mm pad, at SHEAR_Z


def _stadium(length: float, width: float) -> tuple[float, float]:
    """Second moments of a slot: about its long axis (bending across) and about its short axis."""
    s, r = length - width, width / 2
    i_long = s * width**3 / 12 + pi * r**4 / 4
    # the two half discs about the short axis: their own pi r^4 / 8 each, moved out to s / 2 + their centroid
    i_short = width * s**3 / 12 + pi * r**4 / 4 + pi * r**2 * (s / 2) ** 2 + 4 / 3 * r**3 * s
    return i_long, i_short


def shin_capacity() -> tuple[float, float]:
    best_side, best_fore = float("inf"), float("inf")
    for k in range(60):
        z = -P.T_PAD + (P.Z_FOOT + P.T_PAD) * k / 60  # from under the pad down to the foot
        lever = z - P.Z_FOOT
        if lever <= 0.5:
            continue
        hl, hw = GEO.shin_half(z)
        il, is_ = _stadium(2 * hl, 2 * hw)
        if z < P.Z_SHIN_CORE:
            w = P.SHIN_WALL
            jl, js = _stadium(2 * hl - 2 * w, 2 * hw - 2 * w)
            il, is_ = il - jl, is_ - js
        best_side = min(best_side, P.STRENGTH_Z * il / (hw * lever))
        best_fore = min(best_fore, P.STRENGTH_Z * is_ / (hl * lever))
    return best_side, best_fore


def layer_checks() -> Layers:
    r = stations()
    peaks = [_shear_flow_peak(koral_section(x)) for x in r if _web_gap(x) is None]
    peak = max(peaks)
    # the chord: bending stress in the bead, resolved across the layers where the bead slopes
    worst = float("inf")
    slope = 0.0
    pts = GEO.chord_samples()
    for (r0, z0), (r1, z1) in zip(pts, pts[1:], strict=False):
        x = (r0 + r1) / 2
        if x > P.R_M - P.PAD_R or x < GEO.r_wall():
            continue
        a = abs(atan((z1 - z0) / (r1 - r0)))
        slope = max(slope, degrees(a))
        sec = koral_section(x)
        sigma_per_n = (P.R_M - x) * (sec.zc - (sec.bead[0] - P.R_BEAD)) / sec.i_v
        cross = sigma_per_n * sin(a) ** 2
        if cross > 0:
            worst = min(worst, P.STRENGTH_Z / cross)
    side, fore = shin_capacity()
    # landing: a vertical load on the foot bends the arm like a load at R_SHIN
    secs = [(x, koral_section(x)) for x in r]
    f_up = min(STRENGTH * s.i_v / (s.c_v * (P.R_SHIN - x)) for x, s in secs)
    pull = pi * 5.5 * P.T_PAD * P.SHEAR_Z
    return Layers(peak, P.SHEAR_Z / peak, slope, worst, side, fore, f_up, pull)


def tables() -> str:
    out = [f"Layout (prop keepout radius {P.PROP_KEEPOUT:.2f} mm; battery 35 x 75 on top)"]
    head = (("X", 6), ("Y", 6), ("diag", 6), ("gap L-R", 8), ("gap F-R", 8), ("arm", 6), ("batt", 6),
            ("roll I", 7), ("pitch I", 7))  # fmt: skip
    out.append(f"{'':44s} " + " ".join(f"{h:>{w}s}" for h, w in head))
    for r in layout_study():
        out.append(
            f"{r.name:44s} {r.x:6.1f} {r.y:6.1f} {r.diagonal:6.1f} {r.gap_side:8.1f} {r.gap_fore_aft:8.1f}"
            f" {r.arm:6.1f} {r.battery_clear:6.1f} {r.roll_inertia:7.2f} {r.pitch_inertia:7.2f}"
        )
    out.append("")
    out.append(
        f"Arm, keel wall to motor pad; load on the motor axis; E {E / 1000:g} GPa, strength {STRENGTH:g} MPa,"
        f" tip mass {TIP_MASS:g} g"
    )
    out.append(f"{'':52s} {'g':>5s} {'k up':>6s} {'k side':>7s} {'F up':>6s} {'F side':>7s} {'Hz':>5s}")
    for a in arm_study():
        out.append(
            f"{a.name:52s} {a.mass:5.1f} {a.k_vertical:6.1f} {a.k_side:7.1f} {a.f_vertical:6.0f}"
            f" {a.f_side:7.0f} {a.freq:5.0f}"
        )
    lay = layer_checks()
    out.append("")
    out.append("Printed layers (the unibody prints upside down: every horizontal plane is a layer bond)")
    out.append(f"  web, layer-bond shear: {lay.web_shear_per_n * 100:.2f} MPa per 100 N at the motor;"
               f" reaches {P.SHEAR_Z:g} MPa at {lay.f_web_shear:.0f} N")  # fmt: skip
    out.append(f"  chord: steepest {lay.chord_slope:.0f} deg before the pad; its lines resolved across the layers"
               f" reach {P.STRENGTH_Z:g} MPa at {lay.f_chord_cross:.0f} N at the motor")  # fmt: skip
    out.append(f"  foot, sideways (across the arm), shin across its layers: {lay.f_foot_side:.0f} N")
    out.append(f"  foot, fore-aft (along the arm), shin alone: {lay.f_foot_fore_aft:.0f} N")
    out.append(f"  foot, straight up (landing), the arm at {STRENGTH:g} MPa: {lay.f_foot_up:.0f} N")
    out.append(f"  motor screw pulling through the 5 mm pad: {lay.pad_pull_through:.0f} N per screw")
    return "\n".join(out)
