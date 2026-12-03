"""The printed skin: lofted shells that sit on the carbon plate's mid-plane and print standing on that rim.

Every shell is built "upward" from its rim at Z_MID; the lower ones are then mirrored through Z_MID.
A cross-section's outside is a straight skirt over the plate's edge, then a quarter superellipse to the
crest. Its inside is the largest outline that keeps the wall and never leans in faster than 45 deg going
up, ending in a flat ceiling the printer bridges:
    x(z) = min over the heights z2 above z (up to the ceiling) of inset(z2) + (z2 - z)
"""

from dataclasses import dataclass
from functools import lru_cache
from math import cos, hypot, pi, radians, sin, sqrt

from build123d import (
    Align,
    Axis,
    Circle,
    Compound,
    Cone,
    Cylinder,
    Edge,
    Kind,
    Part,
    Plane,
    Polygon,
    Pos,
    Solid,
    Vector,
    Wire,
    extrude,
    offset,
    revolve,
)

from skat import geometry as GEO
from skat import params as P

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
    return _clip(out, z_flat)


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


def chine_keys(b: float, zt: float, skirt: float, chine) -> list:
    """The corners of a faceted half section: rim, top of the skirt, the chine, the ridge (x = 0).

    Above the skirt the side flares out to the chine, the stingray's sharp edge, then leans in to the ridge."""
    za = P.Z_MID + skirt
    flare, height, frac = chine
    if zt <= za + 0.2:
        zt = za + 0.2
    return [(b, P.Z_MID), (b, za), (b * (1 + flare), za + min(height, frac * (zt - za))), (0.0, zt)]


def chine_profile(b: float, zt: float, skirt: float, chine, z_flat=None, step: float = 0.25) -> list:
    """The faceted section's right half, rim to ridge, finely sampled (the cavity's rules work on points)."""
    keys = chine_keys(b, zt, skirt, chine)
    out = [keys[0]]
    for (x0, z0), (x1, z1) in zip(keys, keys[1:], strict=False):
        n = max(2, int(hypot(x1 - x0, z1 - z0) / step))
        out += [(x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n) for k in range(1, n + 1)]
    return _clip(out, z_flat)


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


def section(place, half: list, z_bottom: float, smooth: bool) -> Wire:
    """A closed section through the half profile and its mirror; place(x, z) -> 3D point."""
    if not smooth and half[-1][1] == half[-2][1]:  # a flat ceiling: keep its corner sharp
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


def facets(place, keys: list) -> Wire:
    """A closed faceted section through the key corners and their mirror: every crease stays sharp."""
    right = [place(x, z) for x, z in keys]
    left = [place(-x, z) for x, z in reversed(keys[:-1])]
    return Wire.make_polygon(right + left, close=True)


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


@dataclass(frozen=True)
class Body:
    """A shell over the plate's body, built upward from the rim."""

    name: str
    crest: tuple  # (y, z) points
    z_flat: float | None
    ceiling_cap: float
    bridge_half: float = 8.0
    cap_front: tuple | None = None  # (y, cap): ahead of y there is no deck over the cavity, only the shell

    def cap(self, y: float) -> float:
        if self.cap_front is not None and y > self.cap_front[0]:
            return self.cap_front[1]
        return self.ceiling_cap

    def b(self, y: float, grow: float = 0.0) -> float:
        return GEO.half_width(y, P.GAP + P.T_SHELL + grow)

    def outer(self, y: float, grow: float = 0.0, flat: bool = True) -> list:
        z_flat = self.z_flat if flat else None
        return chine_profile(self.b(y, grow), curve(self.crest, y) + grow, P.SKIRT, P.CHINE, z_flat)

    def inner_outer(self, y: float) -> list:
        """The outside the cavity is inset from: narrowed to the true plan offset of the plate (GAP) and
        lowered where the ridge falls steeply, so the wall stays T_SHELL thick at the nose and the tail too."""
        b = max(GEO.half_width(y, P.GAP), 0.6) + P.T_SHELL
        slope = curve(self.crest, y + 0.5) - curve(self.crest, y - 0.5)
        zt = curve(self.crest, y) - P.T_SHELL * (sqrt(1 + slope * slope) - 1)
        return chine_profile(b, zt, P.SKIRT, P.CHINE, self.z_flat)

    def keys(self, y: float, grow: float = 0.0) -> list:
        return chine_keys(self.b(y, grow), curve(self.crest, y) + grow, P.SKIRT, P.CHINE)

    @property
    def y_range(self):
        ys = [p[1] for p in GEO.body_points()]
        g = P.GAP + P.T_SHELL - 0.3  # just inside the grown tips, where the section still has width
        return min(ys) - g, max(ys) + g

    def solid(self, grow: float = 0.0) -> Part:
        y0, y1 = self.y_range
        secs = [facets(_ypoint(y), self.keys(y, grow)) for y in stations(y0 - grow, y1 + grow, 30)]
        out = Solid.make_loft(secs)
        if self.z_flat is not None:  # the flat top: the ridge is cut off where the deck lies
            out = out - GEO.box(-80, -120, self.z_flat, 80, 120, 120)
        return out

    def ceilings(self, ys) -> list:
        raw = [min(raw_ceiling(self.inner_outer(y), P.T_SHELL, self.bridge_half), self.cap(y)) for y in ys]
        return raw

    @lru_cache  # noqa: B019 - two module-level instances, built once each
    def cavity(self) -> Part:
        """Flat ceilings in terraces 2 mm apart: no ceiling slopes between a bridge and a 45 deg wall."""
        ys0 = [p[1] for p in GEO.body_points()]
        y0, y1 = min(ys0) - P.GAP + 0.3, max(ys0) + P.GAP - 0.3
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
            secs.append(section(_ypoint(y), inner_profile(prof, P.T_SHELL, c), P.Z_MID - 1.0, smooth=False))
        return Solid.make_loft(secs, ruled=True)


def flat_half(y: float) -> float:
    """Half width of the top shell's flat top (at Z_FLAT) at y; 0 where the crest is lower."""
    prof = TOP.outer(y, flat=False)
    for (x0, z0), (x1, z1) in zip(prof, prof[1:], strict=False):
        if (z0 - P.Z_FLAT) * (z1 - P.Z_FLAT) <= 0 and z1 != z0:
            return x0 + (x1 - x0) * (P.Z_FLAT - z0) / (z1 - z0)
    return 0.0


# under the deck the ceiling stops short of the deck's rebate; ahead of the deck, over the camera, it may
# rise to the flat top's own thickness
TOP = Body(
    "shell_top", tuple(P.CREST), P.Z_FLAT, P.Z_DECK - P.T_SHELL, cap_front=(P.DECK_Y1 + 1.2, P.Z_FLAT - P.T_SHELL)
)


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


def _sleeve_at(spec: dict, u: float, grow: float = 0.0) -> tuple:
    """(half width, eave, crest) of a sleeve at u: the crest sweeps down from the root like a wing's."""
    u0, u1 = sleeve_u()
    t = min(max((u - u0) / (u1 - u0), 0.0), 1.0)
    sweep = (1 - t) ** spec.get("sweep", 1.0)
    crest = spec["crest_tip"] + (spec["crest_root"] - spec["crest_tip"]) * sweep + grow
    b = P.arm_width(max(u, 0.0)) / 2 + P.GAP + P.T_SHELL + grow
    eave = spec.get("eave_tip", 0.0) + (spec.get("eave_root", 0.0) - spec.get("eave_tip", 0.0)) * sweep + grow
    return b, eave, crest


def creased(b: float, eave: float, crest: float) -> list:
    """A gable: straight sides up to the eave, two flat roof facets meeting in a sharp crest."""
    return [(b, P.Z_MID), (b, eave), (0.0, crest)]


def creased_profile(b: float, eave: float, crest: float, step: float = 0.2) -> list:
    keys = creased(b, eave, crest)
    out = [keys[0]]
    for (x0, z0), (x1, z1) in zip(keys, keys[1:], strict=False):
        n = max(2, int(hypot(x1 - x0, z1 - z0) / step))
        out += [(x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n) for k in range(1, n + 1)]
    return out


def sleeve_outer(quad: str, spec: dict, grow: float = 0.0) -> Part:
    u0, u1 = sleeve_u()
    secs = []
    for u in stations(u0 - grow, u1 + grow, 10):
        b, eave, crest = _sleeve_at(spec, u, grow)
        if spec.get("crease"):
            secs.append(facets(_upoint(quad, u), creased(b, eave, crest)))
        else:
            prof = outer_profile(b, crest, spec["fullness"], P.T_PLATE - P.Z_MID + 0.4)
            secs.append(section(_upoint(quad, u), prof[1:], P.Z_MID, smooth=True))
    return Solid.make_loft(secs)


def creased_inner(spec: dict, u: float) -> list:
    """The inside of a creased sleeve at u: its walls, then 45 deg up to a flat the printer bridges."""
    b, eave, crest = _sleeve_at(spec, u)
    prof = creased_profile(b, eave, crest)
    c = raw_ceiling(prof, P.T_SHELL, spec["bridge_half"])
    return inner_profile(prof, P.T_SHELL, c)


def sleeve_cavity(quad: str, spec: dict, extra: float = 8.0, u_end: float | None = None) -> Part:
    """Hugs the arm, with room on top for the motor's wires; open at both ends."""
    u0, u1 = sleeve_u()
    if u_end is not None:
        u1, extra = u_end, 0.0
    if spec.get("crease") and u_end is None:
        secs = [
            section(_upoint(quad, u), creased_inner(spec, u), P.Z_MID - 1.0, smooth=False)
            for u in stations(u0 - extra, u1 + extra, 12)
        ]
        return Solid.make_loft(secs, ruled=True)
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
    return largest(out - carbon_room())


def largest(part: Part, crumbs: float = 0.01) -> Part:
    """The one real solid of a boolean that also left zero-volume crumbs on coincident faces."""
    solids = sorted(part.solids(), key=lambda s: s.volume, reverse=True)
    if len(solids) > 1 and sum(s.volume for s in solids[1:]) < crumbs:
        return Part(Compound([solids[0]]).wrapped)
    return part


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
# the landing leg: it leaves the foot's floor this far outboard of the motor's axis and rakes outward
LEG = {"u": 13.0, "rake": 12.0, "root": 4.4, "tip": 3.3, "spigot": 2.3, "spigot_len": 6.0, "sole": 1.6}


def leg_axis(quad: str) -> tuple:
    """(start, direction, length): from inside the foot's floor down and outward to the spigot's end."""
    dx, dy = P.arm_dir(quad)
    a = radians(LEG["rake"])
    x, y = P.on_arm(quad, P.U_MOTOR + LEG["u"])
    z0 = P.Z_FOOT + 1.2
    return (x, y, z0), (dx * sin(a), dy * sin(a), -cos(a)), (z0 - P.Z_LEG) / cos(a)


def _cone(p0, d, s0: float, s1: float, r0: float, r1: float) -> Part:
    o = tuple(p0[i] + s0 * d[i] for i in range(3))
    return Plane(origin=o, z_dir=d) * Cone(r0, r1, s1 - s0, align=(Align.CENTER, Align.CENTER, Align.MIN))


@lru_cache
def pod_foot(quad: str) -> Part:
    """The motor's foot and its slim landing leg in one piece, printed standing on its rim, leg up.

    The foot is a flat ring with a 45 deg chamfer and a straight skirt up to the parting line; the leg
    is a raked, tapered post ending in a spigot for its TPU boot."""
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
    p0, d, length = leg_axis(quad)
    n = LEG["spigot_len"]
    leg = _cone(p0, d, 0.0, length - n, LEG["root"], LEG["tip"]) + along(
        p0, d, length - n - 0.5, length, 2 * LEG["spigot"]
    )
    mx, my = P.MOTORS[quad]
    leg = leg - GEO.cyl(mx, my, -HEADS, 20.0, 2 * r_pad) - GEO.cyl(mx, my, -40.0, 20.0, 2 * FOOT_HOLE)
    return _revolved(quad, prof) + leg - carbon_room()


def leg_boot(quad: str) -> Part:
    """A soft TPU tip pushed on the leg's spigot, its sole cut level: the only thing that touches the ground."""
    p0, d, length = leg_axis(quad)
    n = LEG["spigot_len"]
    boot = _cone(p0, d, length - n, length + 4.0, LEG["tip"], LEG["tip"] + 0.5)
    boot = boot - along(p0, d, length - n - 1.0, length, 2 * (LEG["spigot"] + 0.1))
    return boot & GEO.box(-200, -200, ground_z(), 200, 200, P.Z_FOOT)


def ground_z() -> float:
    return P.Z_LEG - LEG["sole"]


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
    from skat import gear as G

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
    return out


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


def _belly_section(y: float, inner: bool) -> Wire:
    """Flat sole, 45 deg chamfer, straight skirt to the parting line; the inside is the same, T_SHELL in."""
    t = P.T_SHELL
    b = GEO.half_width(y, P.GAP + P.T_SHELL)
    c = min(BELLY_CHAMFER, 0.6 * b)
    if inner:  # the inside follows the plate's true offset (GAP): the wall keeps its thickness round the tips
        k = t * (2**0.5 - 1)  # a 45 deg line moved t along its normal shifts t*(sqrt2 - 1) along each axis
        xi = GEO.half_width(y, P.GAP) + 0.1  # a hair outside the carbon's room: no coincident faces
        ci = max(0.0, min(c, xi + t - k - 0.2))
        half = [(xi, P.Z_MID + 1.0), (xi, P.Z_FOOT + ci + k), (xi + t - ci - k, P.Z_FOOT + t), (0.0, P.Z_FOOT + t)]
    else:
        half = [(b, P.Z_MID), (b, P.Z_FOOT + c), (b - c, P.Z_FOOT), (0.0, P.Z_FOOT)]
    pts = [Vector(x, y, z) for x, z in half] + [Vector(-x, y, z) for x, z in reversed(half[:-1])]
    return Wire.make_polygon(pts, close=True)


def belly_solid(inner: bool = False) -> Part:
    ys = [p[1] for p in GEO.grown_points(round(P.GAP + P.T_SHELL, 4))]
    y0, y1 = min(ys) + 0.05, max(ys) - 0.05
    if inner:
        ys = [p[1] for p in GEO.grown_points(P.GAP)]
        y0, y1 = min(ys) + 0.2, max(ys) - 0.2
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
