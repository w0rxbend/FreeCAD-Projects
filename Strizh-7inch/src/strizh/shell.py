"""The printed skin: lofted shells that sit on the carbon plate's mid-plane and print standing on that rim.

Every shell is built "upward" from its rim at Z_MID; the lower ones are then mirrored through Z_MID.
A cross-section's outside is a straight skirt over the plate's edge, then (the top shell) a drafted side
facet, a bevel and a flat top, or (the sleeves) a quarter superellipse to the crest.
Its inside is the largest outline that keeps the wall and never leans in faster than 45 deg going up,
ending in a flat ceiling the printer bridges:
    x(z) = min over the heights z2 above z (up to the ceiling) of inset(z2) + (z2 - z)
"""

from dataclasses import dataclass
from functools import lru_cache
from math import cos, hypot, pi, radians, sin, sqrt, tan

from build123d import (
    Axis,
    Circle,
    Cylinder,
    Edge,
    Kind,
    Part,
    Plane,
    Polygon,
    Pos,
    SlotCenterToCenter,
    Solid,
    Vector,
    Wire,
    extrude,
    offset,
    revolve,
)

from strizh import geometry as GEO
from strizh import params as P

N_PROFILE = 24
MIRROR = Plane.XY.offset(P.Z_MID)


def mirrored(part: Part) -> Part:
    return part.mirror(MIRROR)


# --- one cross-section -----------------------------------------------------------------------------
def outer_profile(b: float, zt: float, fullness: float, skirt: float, z_flat=None, n: int = 120) -> list:
    """Right half of the outside, rim to crest, as (x, z); cut flat at z_flat if given."""
    za = P.Z_MID + skirt
    out = [(b, P.Z_MID)]
    for i in range(n + 1):
        th = pi / 2 * i / n
        out.append((b * cos(th) ** (2 / fullness), za + (zt - za) * sin(th) ** (2 / fullness)))
    if z_flat is not None:
        clipped = []
        for (x0, z0), (x1, z1) in zip(out, out[1:], strict=False):
            if z0 <= z_flat:
                clipped.append((x0, z0))
            if (z0 - z_flat) * (z1 - z_flat) < 0:
                clipped.append((x0 + (x1 - x0) * (z_flat - z0) / (z1 - z0), z_flat))
        clipped.append((0.0, min(z_flat, out[-1][1])))
        out = clipped
    return out


def _clip(out: list, z_flat) -> list:
    if z_flat is None:
        return out
    clipped = []
    for (x0, z0), (x1, z1) in zip(out, out[1:], strict=False):
        if z0 <= z_flat:
            clipped.append((x0, z0))
        if (z0 - z_flat) * (z1 - z_flat) < 0:
            clipped.append((x0 + (x1 - x0) * (z_flat - z0) / (z1 - z0), z_flat))
    clipped.append((0.0, min(z_flat, out[-1][1])))
    return clipped


def facet_profile(b: float, zt: float, z_flat=None, step: float = 0.5) -> list:
    """Right half of the faceted outside, rim to crest: skirt, drafted side facet, bevel, flat top at zt;
    cut flat at z_flat if given. Every segment is split into pieces of at most `step`, so the inset of the
    corners follows the true normals closely."""
    corners = facet_corners(b, zt)
    out = [corners[0]]
    for (x0, z0), (x1, z1) in zip(corners, corners[1:], strict=False):
        k = max(1, int(hypot(x1 - x0, z1 - z0) / step + 0.999))
        out += [(x0 + (x1 - x0) * i / k, z0 + (z1 - z0) * i / k) for i in range(1, k + 1)]
    return _clip(out, z_flat)


def facet_corners(b: float, zt: float, z_flat=None) -> list:
    """The five corners of a faceted section: rim, skirt top, shoulder, bevel's top, crest's middle."""
    za = P.Z_MID + P.SKIRT
    h = max(zt - za, 0.01)
    z2 = za + P.FACET_SHOULDER * h
    x2 = b - tan(radians(P.FACET_DRAFT)) * (z2 - za)
    x3 = P.FACET_FLAT * b
    if z_flat is not None and zt > z_flat:
        x3, zt = x2 + (x3 - x2) * (z_flat - z2) / (zt - z2), z_flat
    return [(b, P.Z_MID), (b, za), (x2, z2), (x3, zt), (0.0, zt)]


FACET_POINTS = (2, 9, 6, 8)  # points per facet (skirt, side, bevel, top): the kinks fall on the same
# point of every section, so the loft between sections runs straight along each crease


def facet_section_points(b: float, zt: float, z_flat=None) -> list:
    c = facet_corners(b, zt, z_flat)
    out = [c[0]]
    for ((x0, z0), (x1, z1)), k in zip(zip(c, c[1:], strict=False), FACET_POINTS, strict=True):
        out += [(x0 + (x1 - x0) * i / k, z0 + (z1 - z0) * i / k) for i in range(1, k + 1)]
    return out


def _inset(prof: list, t: float) -> list:
    out = []
    for i in range(1, len(prof) - 1):
        (xa, za), (xb, zb) = prof[i - 1], prof[i + 1]
        dx, dz = xb - xa, zb - za
        n = hypot(dx, dz)
        if n < 1e-9:
            continue
        x, z = prof[i]
        out.append((x - t * dz / n, z + t * dx / n))
    return out


def _limit(inset: list, zq: float) -> float:
    best = None
    for (x0, z0), (x1, z1) in zip(inset, inset[1:], strict=False):
        if min(z0, z1) <= zq <= max(z0, z1) and z1 != z0:
            x = x0 + (x1 - x0) * (zq - z0) / (z1 - z0)
            best = x if best is None else min(best, x)
    if best is None:
        best = inset[0][0] if zq < inset[0][1] else -1.0
    return best


def raw_ceiling(prof: list, t: float, bridge_half: float) -> float:
    """The highest flat ceiling at most 2 * bridge_half wide (in a narrow section, 60 % of its width)."""
    inset = _inset(prof, t)
    want = min(bridge_half, 0.6 * _limit(inset, P.Z_MID))
    z = P.Z_MID
    while _limit(inset, z + 0.25) >= want:
        z += 0.25
    return z - 0.3


def inner_profile(prof: list, t: float, ceiling: float) -> list:
    inset = _inset(prof, t)
    zs = [P.Z_MID - 1.0 + k * 0.25 for k in range(int((ceiling - P.Z_MID + 1.0) / 0.25) + 1)]
    lim = [_limit(inset, z) for z in zs]
    out = []
    for i, z in enumerate(zs):
        x = min(lim[j] + (zs[j] - z) for j in range(i, len(zs)))
        if x <= 0:
            x0, z0 = out[-1]
            out.append((0.0, z0 + x0))
            return out
        out.append((x, z))
    out.append((0.0, out[-1][1]))
    return out


def _resample(pts: list, n: int) -> list:
    d = [0.0]
    for (x0, z0), (x1, z1) in zip(pts, pts[1:], strict=False):
        d.append(d[-1] + hypot(x1 - x0, z1 - z0))
    out, j = [], 0
    for k in range(n):
        s = d[-1] * k / (n - 1)
        while j < len(d) - 2 and d[j + 1] < s:
            j += 1
        t = (s - d[j]) / (d[j + 1] - d[j]) if d[j + 1] > d[j] else 0
        out.append((pts[j][0] + (pts[j + 1][0] - pts[j][0]) * t, pts[j][1] + (pts[j + 1][1] - pts[j][1]) * t))
    return out


def section(place, half: list, z_bottom: float, smooth: bool, resample: bool = True) -> Wire:
    """A closed section through the half profile and its mirror; place(x, z) -> 3D point."""
    if not resample:  # the points as given (one per facet division), one spline through both halves
        right = [place(x, z) for x, z in half[:-1]] + [place(0.0, half[-1][1])]
        left = [place(-x, z) for x, z in reversed(half[:-1])]
        rb, lb = place(half[0][0], z_bottom), place(-half[0][0], z_bottom)
        edges = [Edge.make_spline(right + left)]
    elif not smooth and half[-1][1] == half[-2][1]:  # a flat ceiling: keep its corner sharp
        right = [place(x, z) for x, z in _resample(half[:-1], N_PROFILE - 1)] + [place(0.0, half[-1][1])]
        left = [place(-x, z) for x, z in reversed(_resample(half[:-1], N_PROFILE - 1))]
        rb, lb = place(half[0][0], z_bottom), place(-half[0][0], z_bottom)
        edges = [Edge.make_spline(right[:-1]), Edge.make_line(right[-2], left[0]), Edge.make_spline(left)]
    else:
        pts = _resample(half, N_PROFILE)
        right = [place(x, z) for x, z in pts[:-1]] + [place(0.0, pts[-1][1])]
        left = [place(-x, z) for x, z in reversed(pts[:-1])]
        rb, lb = place(pts[0][0], z_bottom), place(-pts[0][0], z_bottom)
        if smooth:
            edges = [Edge.make_spline(right + left)]
        else:
            edges = [Edge.make_spline(right), Edge.make_spline([right[-1], *left])]
    first, last = edges[0].start_point(), edges[-1].end_point()
    if (first - rb).length > 1e-6:
        edges = [Edge.make_line(rb, first), *edges]
    if (last - lb).length > 1e-6:
        edges = [*edges, Edge.make_line(last, lb)]
    return Wire([*edges, Edge.make_line(lb, rb)])


def stations(y0: float, y1: float, n: int = 22) -> list:
    return [y0 + (y1 - y0) * (1 - cos(pi * k / (n - 1))) / 2 for k in range(n)]


# --- the body shells ---------------------------------------------------------------------------------
def _ypoint(y):
    return lambda x, z: Vector(x, y, z)


def curve(points, y: float) -> float:
    ys = [c[0] for c in points]
    y = min(max(y, ys[0]), ys[-1])
    for (y0, z0), (y1, z1) in zip(points, points[1:], strict=False):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            return z0 + (z1 - z0) * (1 - cos(pi * t)) / 2
    return points[-1][1]


CAVITY_TIP_IN = 0.3  # the cavity stops this far short of the plate's tips (+ GAP): the tips keep their wall


@dataclass(frozen=True)
class Body:
    """A shell over the plate's body, built upward from the rim."""

    name: str
    crest: tuple  # (y, z) points
    z_flat: float | None
    ceiling_cap: float
    bridge_half: float = 8.0

    def b(self, y: float, grow: float = 0.0) -> float:
        return GEO.half_width(y, P.GAP + P.T_SHELL + grow)

    def outer(self, y: float, grow: float = 0.0) -> list:
        return facet_profile(self.b(y, grow), curve(self.crest, y) + grow, self.z_flat)

    def inner_outer(self, y: float) -> list:
        """The outside the cavity is inset from: narrowed to the true plan offset of the plate (GAP) and
        lowered where the crest falls steeply, so the wall stays T_SHELL thick at the nose and the tail too
        (the way Skat 7" fixed Krapla's engine: its tips thinned the skirt to ~0.6 mm)."""
        b = max(GEO.half_width(y, P.GAP), 0.6) + P.T_SHELL
        slope = curve(self.crest, y + 0.5) - curve(self.crest, y - 0.5)
        zt = curve(self.crest, y) - P.T_SHELL * (sqrt(1 + slope * slope) - 1)
        return facet_profile(b, zt, self.z_flat)

    @property
    def y_range(self):
        ys = [p[1] for p in GEO.body_points()]
        g = P.GAP + P.T_SHELL - 0.3  # just inside the grown tips, where the section still has width
        return min(ys) - g, max(ys) + g

    def solid(self, grow: float = 0.0) -> Part:
        y0, y1 = self.y_range
        secs = []
        for y in stations(y0 - grow, y1 + grow, 30):
            pts = facet_section_points(self.b(y, grow), curve(self.crest, y) + grow, self.z_flat)
            secs.append(section(_ypoint(y), pts[1:], P.Z_MID, smooth=True, resample=False))
        return Solid.make_loft(secs)

    def ceilings(self, ys) -> list:
        # the terraces are planned on the outside, as in Krapla (the inside's narrower tips would drop the
        # tail's terrace onto the VTX); each section then clamps its ceiling to what its inside holds
        raw = [min(raw_ceiling(self.outer(y), P.T_SHELL, self.bridge_half), self.ceiling_cap) for y in ys]
        return raw

    @lru_cache  # noqa: B019 - two module-level instances, built once each
    def cavity(self) -> Part:
        """Flat ceilings in terraces 2 mm apart: no ceiling slopes between a bridge and a 45 deg wall."""
        ys0 = [p[1] for p in GEO.body_points()]
        y0, y1 = min(ys0) - P.GAP + CAVITY_TIP_IN, max(ys0) + P.GAP - CAVITY_TIP_IN
        ys = stations(y0, y1, 40)
        raw = self.ceilings(ys)
        top = max(raw)
        levels = []
        z = top
        while z > P.Z_MID + 1.0:
            levels.append(z)
            z -= 2.0

        def level(r):  # never above the section's own limit, so every section ends in a flat ceiling
            return max((v for v in levels if v <= r + 1e-9), default=r)

        ceil = [level(r) for r in raw]
        # a step between terraces happens over RISER mm of length: add stations either side of it
        pts = []
        for i, y in enumerate(ys):
            pts.append((y, ceil[i]))
            if i + 1 < len(ys) and ceil[i + 1] != ceil[i]:
                # the higher terrace is only known to be safe at its own station: step right next to it
                if ceil[i] > ceil[i + 1]:
                    pts += [(y + 0.15, ceil[i]), (y + 0.45, ceil[i + 1])]
                else:
                    pts += [(ys[i + 1] - 0.45, ceil[i]), (ys[i + 1] - 0.15, ceil[i + 1])]
        pts.sort()
        secs = []
        for y, c in pts:
            prof = self.inner_outer(y)
            # a step station sits 0.15 mm past its terrace's own station; at the nose's tip the section
            # narrows so fast that the terrace may not fit there: never above what the section itself holds
            c = min(c, raw_ceiling(prof, P.T_SHELL, self.bridge_half))
            secs.append(section(_ypoint(y), inner_profile(prof, P.T_SHELL, c), P.Z_MID - 1.0, smooth=False))
        return Solid.make_loft(secs, ruled=True)


def flat_half(y: float) -> float:
    """Half width of the top shell's flat top (at Z_FLAT) at y; 0 where the crest is lower."""
    prof = facet_profile(TOP.b(y), curve(TOP.crest, y))
    for (x0, z0), (x1, z1) in zip(prof, prof[1:], strict=False):
        if (z0 - P.Z_FLAT) * (z1 - P.Z_FLAT) <= 0 and z1 != z0:
            return x0 + (x1 - x0) * (P.Z_FLAT - z0) / (z1 - z0)
    return 0.0


TOP = Body("shell_top", tuple(P.CREST), P.Z_FLAT, P.Z_DECK - P.T_SHELL)


# --- arm sleeves -------------------------------------------------------------------------------------
def pod_r() -> float:
    return P.PAD_D / 2 + P.GAP + P.T_SHELL


def sleeve_u() -> tuple[float, float]:
    return P.U_SLEEVE, P.U_MOTOR - pod_r() + 2.0


def _upoint(quad, u):
    def place(x, z):
        px, py = P.on_arm(quad, u, x)
        return Vector(px, py, z)

    return place


def sleeve_outer(quad: str, spec: dict, grow: float = 0.0) -> Part:
    u0, u1 = sleeve_u()
    secs = []
    for u in stations(u0 - grow, u1 + grow, 10):
        t = (u - u0) / (u1 - u0)
        crest = spec["crest_root"] + (spec["crest_tip"] - spec["crest_root"]) * min(max(t, 0), 1) + grow
        b = P.arm_width(u) / 2 + P.GAP + P.T_SHELL + grow
        prof = outer_profile(b, crest, spec["fullness"], P.T_PLATE - P.Z_MID + 0.4)
        secs.append(section(_upoint(quad, u), prof[1:], P.Z_MID, smooth=True))
    return Solid.make_loft(secs)


def sleeve_cavity(quad: str, spec: dict, extra: float = 8.0, u_end: float | None = None) -> Part:
    """Hugs the arm, with room on top for the motor's wires; open at both ends."""
    u0, u1 = sleeve_u()
    if u_end is not None:
        u1, extra = u_end, 0.0
    top = P.T_PLATE + P.GAP + spec["wire"]
    secs = []
    for u in stations(u0 - extra, u1 + extra, 10):
        h = P.arm_width(max(u, 0.0)) / 2 + P.GAP
        f = _upoint(quad, u)
        pts = [f(h, P.Z_MID - 1.0), f(h, top), f(-h, top), f(-h, P.Z_MID - 1.0)]
        secs.append(Wire.make_polygon(pts, close=True))
    return Solid.make_loft(secs, ruled=True)


def pod_envelope(quad: str, grow: float = 0.0) -> Part:
    mx, my = P.MOTORS[quad]
    return GEO.cyl(mx, my, -20, 40, 2 * (pod_r() + grow))


@lru_cache
def sleeve(quad: str, low: bool) -> Part:
    spec = P.SLEEVE_LOW if low else P.SLEEVE
    out = sleeve_outer(quad, spec) - sleeve_cavity(quad, spec) - pod_envelope(quad, P.GAP)
    if low:  # under the body the sleeve stops at the belly pad's window
        out = mirrored(out) - GEO.prism(belly_window(), P.Z_FOOT - 1, P.Z_MID + 1)
    else:  # inside the top shell it stops at the shell's inner wall
        out = out - TOP.cavity()
    return out - carbon_room()


def sleeve_room(quad: str) -> Part:
    """What the body shells leave for a sleeve (both halves), GAP all round."""
    up = sleeve_outer(quad, P.SLEEVE, P.GAP)
    down = mirrored(sleeve_outer(quad, P.SLEEVE_LOW, P.GAP))
    return up + down


# --- motor pods --------------------------------------------------------------------------------------
def _revolved(quad: str, prof: list) -> Part:
    mx, my = P.MOTORS[quad]
    return Pos(mx, my, 0) * revolve(Plane.XZ * Polygon(*prof, align=None), Axis.Z)


def arm_notch(quad: str, z0: float, z1: float) -> Part:
    """The carbon arm's way out through a pod's skirt."""
    band = GEO.arm_band(quad, P.U_MOTOR - 30.0, P.U_MOTOR, grow=P.GAP)
    return GEO.prism(band, z0, z1)


@lru_cache
def pod_top(quad: str) -> Part:
    r_out, r_pad = pod_r(), P.PAD_D / 2 + P.GAP
    r_in, z_top, rd = P.POD["r_in"], P.POD["z_top"], P.POD["round"]
    z_in = P.T_PLATE + P.GAP
    prof = [(r_pad, P.Z_MID), (r_out, P.Z_MID), (r_out, z_top - rd)]
    for k in range(1, 8):
        a = pi / 2 * k / 8
        prof.append((r_out - rd + rd * cos(a), z_top - rd + rd * sin(a)))
    prof += [(r_out - rd, z_top), (r_in, z_top), (r_in, z_in), (r_pad, z_in)]
    out = _revolved(quad, prof)
    out = out - carbon_room() - sleeve_cavity(quad, P.SLEEVE, u_end=P.U_MOTOR - P.MOTOR_D / 2 + 1.0)
    return out


FOOT_CHAMFER = 2.5
FOOT_HOLE = 9.0  # radius: the shaft's clip and the bottom of the motor stay reachable
HEADS = 2.0  # under the pad: room for the motor screws' heads


@lru_cache
def pod_foot(quad: str) -> Part:
    """Printed foot-down: a flat ring, a 45 deg chamfer, a straight skirt up to the parting line."""
    r_out, r_pad = pod_r(), P.PAD_D / 2 + P.GAP
    c = FOOT_CHAMFER
    prof = [
        (FOOT_HOLE, P.Z_FOOT),
        (r_out - c, P.Z_FOOT),
        (r_out, P.Z_FOOT + c),
        (r_out, P.Z_MID),
        (r_pad, P.Z_MID),
        (r_pad, -HEADS),
        (FOOT_HOLE, -HEADS),
    ]
    out = _revolved(quad, prof) - carbon_room()
    for xy in leg_screws(quad):  # the leg's screws go down through the ring, heads under the motor's pad
        out = out - GEO.cyl(*xy, P.Z_FOOT - 1, -HEADS + 1, P.D_M2)
    return out


def leg_screws(quad: str) -> list:
    """Four M2 screws per leg, on the arm's line and across it: clear of the motor's diagonal slots."""
    r = 13.5
    return [P.on_arm(quad, P.U_MOTOR + a, b) for a, b in ((r, 0), (-r, 0), (0, r), (0, -r))]


LEG_PILOT = (1.8, 3.5)  # the leg's screw pilots: diameter, depth (1.5 mm of floor under them)
LEG_LAND = 1.0


@lru_cache
def leg(quad: str) -> Part:
    """A short TPU landing leg under a motor's foot: a flange screwed to the foot's ring, then a hollow cone
    narrowing 23 deg to a ring on the ground. Printed flange-down: the cone leans in going up."""
    g = P.LEG
    zf, zl, h = P.Z_FOOT, P.Z_LEG, g["h"]

    def r_o(z):
        return g["r_bot"] + (g["r_top"] - g["r_bot"]) * (z - zl) / h

    z_fl = zf - g["flange"]
    prof = [
        (11.0, z_fl),
        (r_o(z_fl) - g["wall"], z_fl),
        (g["r_bot"] - g["wall"], zl + LEG_LAND),  # short upright lands at the cone's two acute edges:
        (g["r_bot"] - g["wall"], zl),  # no knife edge on the ground ring or at the flange's rim
        (g["r_bot"], zl),
        (g["r_top"], zf - LEG_LAND),
        (g["r_top"], zf),
        (11.0, zf),
    ]
    out = _revolved(quad, prof)
    d, depth = LEG_PILOT
    for xy in leg_screws(quad):
        out = out - GEO.cyl(*xy, zf - depth, zf + 1, d)
    return out


# --- the body shells, finished --------------------------------------------------------------------------
@lru_cache
def carbon_room() -> Part:
    """The plate and the standoffs, GAP all round: no printed part may enter it."""
    out = GEO.prism(offset(GEO.outline(), P.GAP, kind=Kind.ARC), -P.GAP, P.T_PLATE + P.GAP)
    for x, y in P.STANDOFFS:
        out = out + GEO.cyl(x, y, P.T_PLATE, P.Z_DECK, P.STANDOFF_D + 2 * P.GAP)
    return out


VENTS = [(-12.0 + 3.0 * k) for k in range(9)]  # y of each vent hole over the ESC, both sides
VENT_Z, VENT_D = 11.0, 1.8


@lru_cache
def shell_top() -> Part:
    from strizh import gear as G

    out = TOP.solid() - TOP.cavity() - carbon_room()
    for q in P.QUADS:
        out = out - sleeve_room(q)
    deck = GEO.deck_outline()
    out = out - GEO.prism(offset(deck, P.GAP, kind=Kind.ARC), P.Z_DECK, 60)  # the deck's rebate
    out = out - GEO.prism(offset(deck, -2.5, kind=Kind.ARC), 0, 60)  # its window: the deck sits on a lip
    out = out - G.eye()  # the camera's side screws go in before the shell: no holes on the nose
    for y in VENTS:
        out = out - Pos(0, y, VENT_Z) * Cylinder(VENT_D / 2, 80, rotation=(0, 90, 0))
    # the VTX's SMA bulkhead: a boss proud of the tail, and its bore
    mouth, d = sma_axis()
    _y, _rake, bore, boss_d, proud = P.SMA
    out = out + (along(mouth, d, -4.0, proud, boss_d) - TOP.cavity())
    out = out - along(mouth, d, -12.0, proud + 1.0, bore)
    # the receiver's two antenna tubes
    for p0, dv in rx_tube_axes():
        out = out - along(p0, dv, -8.0, 8.0, P.RX_TUBES[2])
    # the grille over the VTX's fan: a staggered field of round holes
    for x, y in grille_holes():
        out = out - GEO.cyl(x, y, 12.0, 60.0, P.GRILLE[3])
    # the light bar across the nose
    return out - light_slot(0.0, 50.0, 90.0)


def light_slot(grow: float, y0: float, y1: float) -> Part:
    """The light bar's stadium, grow bigger all round, as a bar along y from y0 to y1."""
    w, zc, h = P.LIGHT_BAR
    face = SlotCenterToCenter(2 * w - h, h + 2 * grow)
    return extrude(Plane(origin=(0, y0, zc), x_dir=(1, 0, 0), z_dir=(0, 1, 0)) * face, amount=y1 - y0)


@lru_cache
def light_pipe() -> Part:
    """Clear PETG: a flange behind the nose's wall and a tongue through the slot, flush with the outside."""
    margin, t, yb = P.PIPE_FLANGE
    flange = light_slot(margin, yb, yb + t)
    tongue = light_slot(-0.15, yb + t - 0.5, 90.0) & TOP.solid()
    return flange + tongue


def along(p0, d, s0: float, s1: float, dia: float) -> Part:
    """A cylinder of diameter dia on the line p0 + s d, from s0 to s1."""
    o = tuple(p0[i] + s0 * d[i] for i in range(3))
    return extrude(Plane(origin=o, z_dir=d) * Circle(dia / 2), amount=s1 - s0)


def surface_z(y: float, x: float) -> float:
    """Height of the top shell's outside at (x, y), before it is cut flat."""
    prof = TOP.outer(y)
    for (x0, z0), (x1, z1) in zip(prof, prof[1:], strict=False):
        if (x0 - x) * (x1 - x) <= 0 and x0 != x1:
            return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
    return prof[-1][1]


def sma_axis():
    y, rake, *_ = P.SMA
    r = radians(rake)
    return (0.0, y, surface_z(y, 0.0)), (0.0, -cos(r), sin(r))


def rx_tube_axes() -> list:
    (x, y), (dx, dy, dz), _bore = P.RX_TUBES
    n = (dx * dx + dy * dy + dz * dz) ** 0.5
    out = []
    for sx in (1, -1):
        out.append(((sx * x, y, surface_z(y, x)), (sx * dx / n, dy / n, dz / n)))
    return out


def grille_holes() -> list:
    y0, y1, w, _d, pitch = P.GRILLE
    out, row, y = [], 0, y0
    while y <= y1 + 1e-9:
        x = -w + (pitch / 2 if row % 2 else 0.0)
        while x <= w + 1e-9:
            out.append((x, y))
            x += pitch
        y += pitch * 0.866
        row += 1
    return out


BELLY_CHAMFER = 3.9  # 45 deg, from the sole up to the skirt
BELLY_IN = P.GAP + 0.04  # the inside's offset from the plate: not on the carbon room's face (OCCT)
BELLY_UNDER = 0.1  # how far under the carbon room's floor the inside's chamfer starts


def _belly_section(y: float, inner: bool) -> Wire:
    """Flat sole, 45 deg chamfer, straight skirt to the parting line; the inside is T_SHELL in, along the
    true normal: where the outline runs across the frame (nose, tail) the section's inset in x is wider."""
    b = GEO.half_width(y, P.GAP + P.T_SHELL)
    c = min(BELLY_CHAMFER, 0.6 * b)
    t = P.T_SHELL
    if inner:
        tx = min(b - GEO.half_width(y, BELLY_IN), 3.0 * t)  # t / |n_x|: the wall's width in this section
        b_in = b - tx
        d = (tx + t) / 2**0.5  # the chamfer's inside, moved t along its true normal
        # the chamfer's inside tops out under the carbon room's floor: above it the room would bite a 0.1 mm
        # ledge out of the chamfer all along the plate's edge (a bridge, and slivers no slicer mesh survives)
        z_w = max(min(P.Z_FOOT + c - tx + d, -P.GAP - BELLY_UNDER), P.Z_FOOT + t + 0.05)
        x_s = max(min(b - c - d + t, b_in - 0.05), 0.05)
        half = [(b_in, P.Z_MID + 1.0), (b_in, z_w), (x_s, P.Z_FOOT + t), (0.0, P.Z_FOOT + t)]
    else:
        half = [(b, P.Z_MID), (b, P.Z_FOOT + c), (b - c, P.Z_FOOT), (0.0, P.Z_FOOT)]
    pts = [Vector(x, y, z) for x, z in half] + [Vector(-x, y, z) for x, z in reversed(half[:-1])]
    return Wire.make_polygon(pts, close=True)


def belly_solid(inner: bool = False) -> Part:
    ys = [p[1] for p in GEO.grown_points(round(P.GAP + P.T_SHELL, 4))]
    y0, y1 = min(ys) + 0.05, max(ys) - 0.05
    if inner:
        y0, y1 = y0 + P.T_SHELL, y1 - P.T_SHELL
    return Solid.make_loft([_belly_section(y, inner) for y in stations(y0, y1, 34)])


@lru_cache
def shell_belly() -> Part:
    """Printed sole-down: a flat ring round the pad's window, a 45 deg chamfer, a skirt up to the plate."""
    out = belly_solid() - belly_solid(inner=True) - GEO.prism(belly_window(), P.Z_FOOT - 1, P.Z_MID + 1)
    out = out - carbon_room()
    for q in P.QUADS:
        out = out - sleeve_room(q)
    return out


def belly_window() -> object:
    return offset(GEO.body_face(), -P.BELLY_WINDOW, kind=Kind.ARC)
