"""The two printed structural parts: the unibody and the canopy.

Plan shapes are polygons sampled from smooth curves (a spline for the tub, analytic edges for the
arms); outlines are rounded by offsetting out and in, so every place an arm meets the tub or a motor
pad becomes a 6 mm fillet. Heights come from side profiles: the arms fall from the rim to the
motor collars along a cosine. The canopy is lofted through horizontal sections of the tub outline,
each grown a little more going up, so its sides lean out and it prints roof-down without support.
"""

from functools import lru_cache
from math import cos, hypot, pi, radians, sin

from build123d import (
    Align,
    Box,
    Circle,
    Cylinder,
    Edge,
    Face,
    Kind,
    Part,
    Plane,
    Polygon,
    Pos,
    Rectangle,
    Sketch,
    Solid,
    Vector,
    Wire,
    extrude,
    offset,
)

from lebid import params as P

MIN_Z = (Align.CENTER, Align.CENTER, Align.MIN)


# --- 2D helpers ----------------------------------------------------------------------------------
def poly(points) -> Sketch:
    """A polygon facing +Z whatever order its points come in."""
    pts = [tuple(p) for p in points]
    area2 = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1], strict=True))
    return Polygon(*(pts if area2 > 0 else pts[::-1]), align=None)


def disc(xy, d: float) -> Sketch:
    return Pos(xy[0], xy[1]) * Circle(d / 2)


def close(shape, r: float):
    """Fill every inside corner with radius r."""
    return offset(offset(shape, r, kind=Kind.ARC), -r, kind=Kind.ARC)


def open_(shape, r: float):
    """Round every outside corner with radius r."""
    return offset(offset(shape, -r, kind=Kind.ARC), r, kind=Kind.ARC)


def rect(x0, y0, x1, y1) -> Sketch:
    return poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def strip(p0, p1, w: float) -> Sketch:
    (x0, y0), (x1, y1) = p0, p1
    n = hypot(x1 - x0, y1 - y0)
    nx, ny = -(y1 - y0) / n * w / 2, (x1 - x0) / n * w / 2
    return poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)])


def cyl(x, y, z0, z1, d) -> Part:
    return Pos(x, y, z0) * Cylinder(d / 2, z1 - z0, align=MIN_Z)


def box(x0, y0, z0, x1, y1, z1) -> Part:
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def prism(face, z0: float, z1: float) -> Part:
    return Pos(0, 0, z0) * extrude(face, amount=z1 - z0)


# --- the tub outline -----------------------------------------------------------------------------
N_BODY = 160


@lru_cache
def body_points() -> tuple:
    pts = P.BODY + [(-x, y) for x, y in reversed(P.BODY)][1:-1]
    e = Edge.make_spline([Vector(x, y, 0) for x, y in pts], periodic=True)
    out = [e.position_at(i / N_BODY) for i in range(N_BODY)]
    return tuple((p.X, p.Y) for p in out)


def grown(points, g: float) -> list:
    """Each point of a closed CCW-or-CW outline moved g outward along the outline's normal."""
    pts = list(points)
    a2 = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1], strict=True))
    s = 1 if a2 > 0 else -1  # CCW: outward normal of edge direction (dx, dy) is (dy, -dx)
    out = []
    for i, (x, y) in enumerate(pts):
        (xa, ya), (xb, yb) = pts[i - 1], pts[(i + 1) % len(pts)]
        dx, dy = xb - xa, yb - ya
        n = hypot(dx, dy)
        out.append((x + s * g * dy / n, y - s * g * dx / n))
    return out


@lru_cache
def body_face() -> Sketch:
    return poly(body_points())


@lru_cache
def body_inner() -> Sketch:
    return poly(grown(body_points(), -P.T_WALL))


def half_width(y: float) -> float:
    """The tub's half width at y (right side)."""
    pts = [p for p in body_points() if p[0] >= 0]
    best = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:], strict=False):
        if (y0 - y) * (y1 - y) <= 0 and y0 != y1:
            best = max(best, x0 + (x1 - x0) * (y - y0) / (y1 - y0))
    return best


# --- arms ----------------------------------------------------------------------------------------
def arm_axes(quad: str):
    """Start point, unit direction, unit bow normal (pointing away from the X axis) and length."""
    sx, sy = P.sign(quad)
    s = (sx * P.ARM_START[0], sy * P.ARM_START[1])
    m = P.MOTORS[quad]
    length = hypot(m[0] - s[0], m[1] - s[1])
    d = ((m[0] - s[0]) / length, (m[1] - s[1]) / length)
    n = (-d[1], d[0])
    if n[1] * sy < 0:
        n = (-n[0], -n[1])
    return s, d, n, length


def arm_half_width(quad: str, u: float) -> float:
    length = arm_axes(quad)[3]
    if u <= P.U_ROOT:
        return P.W_ROOT
    return P.W_TIP + (P.W_ROOT - P.W_TIP) * (length - u) / (length - P.U_ROOT)


def arm_point(quad: str, u: float, v: float = 0.0) -> tuple[float, float]:
    """A point u along the arm and v off its (bowed) centre line, + towards the bow."""
    s, d, n, length = arm_axes(quad)
    c = P.BOW * sin(pi * u / length) + v
    return (s[0] + u * d[0] + c * n[0], s[1] + u * d[1] + c * n[1])


def arm_band(quad: str, u0: float, u1: float, inset=0.0, steps: int = 30) -> Sketch:
    """The arm between u0 and u1; inset (a number or a function of u) pulls both edges in."""
    cut = inset if callable(inset) else (lambda _u: inset)
    us = [u0 + (u1 - u0) * i / steps for i in range(steps + 1)]
    left = [arm_point(quad, u, arm_half_width(quad, u) - cut(u)) for u in us]
    right = [arm_point(quad, u, -(arm_half_width(quad, u) - cut(u))) for u in us]
    return poly(left + right[::-1])


def chord_width(quad: str, u: float) -> float:
    """Each chord as wide as it must be to carry F_DESIGN at STRENGTH: a fully stressed truss.

    Two chords of width c and height h: sigma = M (h/2) / I, I = 2 c h^3 / 12, M = F (L - u),
    so c = 3 F (L - u) / (sigma h^2)."""
    length = arm_axes(quad)[3]
    h = arm_top(quad, u)
    return max(P.CHORD_MIN, 3 * P.F_DESIGN * (length - u) / (P.STRENGTH * h * h))


def arm_face(quad: str) -> Sketch:
    return arm_band(quad, 0.0, arm_axes(quad)[3])


def u_collar(quad: str) -> float:
    return arm_axes(quad)[3] - P.PAD_R


def arm_top(quad: str, u: float) -> float:
    """Height of the arm's top: Z_ROOT where it leaves the tub, a cosine down to the collar."""
    u0, u1 = P.U_ROOT + 2.0, u_collar(quad)
    if u <= u0:
        return P.Z_ROOT
    if u >= u1:
        return P.Z_COLLAR
    t = (u - u0) / (u1 - u0)
    return P.Z_COLLAR + (P.Z_ROOT - P.Z_COLLAR) * (1 + cos(pi * t)) / 2


def arm_height_prism(quad: str) -> Part:
    """Everything under the arm's top line, as a slab across the arm."""
    s, d, _n, length = arm_axes(quad)
    u0, u1 = P.U_ROOT + 2.0, u_collar(quad)
    top = [Vector(u0 + (u1 - u0) * i / 16, arm_top(quad, u0 + (u1 - u0) * i / 16)) for i in range(17)]
    a, b = Vector(-25, P.Z_ROOT), Vector(length + 25, P.Z_COLLAR)
    face = Face(
        Wire(
            [
                Edge.make_line(Vector(-25, -1), a),
                Edge.make_line(a, top[0]),
                Edge.make_spline(top, tangents=[Vector(1, 0), Vector(1, 0)]),
                Edge.make_line(top[-1], b),
                Edge.make_line(b, Vector(length + 25, -1)),
                Edge.make_line(Vector(length + 25, -1), Vector(-25, -1)),
            ]
        )
    )
    pl = Plane(origin=(s[0], s[1], 0), x_dir=(d[0], d[1], 0), z_dir=(d[1], -d[0], 0))
    return extrude(pl * face, amount=45, both=True)


def window_zone(quad: str) -> tuple[float, float]:
    return P.U_ROOT + 5.0, u_collar(quad) - 3.5


N_BAYS = 4


def arm_windows(quad: str) -> Sketch:
    """Warren truss: the arm's inside between its two chords, less diagonal ribs, corners rounded."""
    u0, u1 = window_zone(quad)
    inner = arm_band(quad, u0, u1, inset=lambda u: chord_width(quad, u))
    ribs = None
    for k in range(N_BAYS + 1):
        side = 1 if k % 2 == 0 else -1
        ua = u0 + (u1 - u0) * k / N_BAYS
        if k < N_BAYS:
            ub = u0 + (u1 - u0) * (k + 1) / N_BAYS
            a = arm_point(quad, ua, side * (arm_half_width(quad, ua) - chord_width(quad, ua) + 0.6))
            b = arm_point(quad, ub, -side * (arm_half_width(quad, ub) - chord_width(quad, ub) + 0.6))
            r = strip(a, b, P.RIB)
            ribs = r if ribs is None else ribs + r
    return open_(inner - ribs, 1.2)


# --- the unibody ---------------------------------------------------------------------------------
@lru_cache
def plan() -> Sketch:
    out = Sketch() + body_face()
    for q in P.QUADS:
        out = out + arm_face(q) + disc(P.MOTORS[q], 2 * P.PAD_R)
    return close(out, P.BLEND)


QUAD_BOX = {
    q: rect(
        min(0, P.sign(q)[0] * 120), min(0, P.sign(q)[1] * 120), max(0, P.sign(q)[0] * 120), max(0, P.sign(q)[1] * 120)
    )
    for q in P.QUADS
}


def stack_holes() -> list:
    h = P.STACK / 2
    return [(sx * h, sy * h) for sx in (1, -1) for sy in (1, -1)]


def motor_holes(quad: str) -> list:
    mx, my = P.MOTORS[quad]
    h = P.MOTOR_HOLES / 2
    return [(mx + sx * h, my + sy * h) for sx in (1, -1) for sy in (1, -1)]


FLOOR_WINDOWS = [((0.0, 0.0), 10.0)]  # under the stack: the ESC's wires and air
FLOOR_SLOTS = [((0.0, 24.0), (0.0, 33.0), 7.0), ((0.0, -40.0), (0.0, -47.0), 6.0)]


CAM_PIVOT = (0.0, 35.5, 15.5)


@lru_cache
def unibody() -> Part:
    tub = prism(body_face(), 0, P.Z_RIM) - prism(body_inner(), P.T_FLOOR, P.Z_RIM + 1)
    out = tub
    outside = plan() - body_face()
    # above the rim the arm roots stand beside the canopy, not under it, and leave no slivers
    room = canopy_outer(0.3)
    beside = open_(plan() - offset(body_face(), 0.6, kind=Kind.ARC), 1.3)
    for q in P.QUADS:
        h = arm_height_prism(q)
        low = prism(outside & QUAD_BOX[q], 0, P.Z_RIM) & h
        high = (prism(beside & QUAD_BOX[q], P.Z_RIM, P.Z_ROOT) & h) - room
        out = out + low + high
    for q in P.QUADS:
        mx, my = P.MOTORS[q]
        out = out - cyl(mx, my, P.Z_PAD, P.Z_ROOT + 1, 2 * P.COLLAR_R)
        # the motor's wires leave through the collar on the side towards the body
        _s, d, _n, _l = arm_axes(q)
        a = (mx - d[0] * (P.COLLAR_R - 1), my - d[1] * (P.COLLAR_R - 1))
        b = (mx - d[0] * (P.PAD_R + 1), my - d[1] * (P.PAD_R + 1))
        out = out - prism(strip(a, b, P.WIRE_SLOT), P.Z_PAD, P.Z_ROOT + 1)
        out = out - prism(arm_windows(q), -1, P.Z_ROOT + 1)
        out = out - cyl(mx, my, -1, P.Z_PAD + 1, P.MOTOR_BORE)
        for xy in motor_holes(q):
            out = out - cyl(*xy, -1, P.Z_PAD + 1, P.D_M2)
    for xy in stack_holes():
        out = out + cyl(*xy, P.T_FLOOR - 0.5, P.T_FLOOR + P.BOSS_H, P.BOSS_D)
        out = out - cyl(*xy, -1, P.T_FLOOR + P.BOSS_H + 1, P.D_M2)
    for xy in P.POSTS:
        out = out + cyl(*xy, P.T_FLOOR - 0.5, P.Z_RIM, P.POST_D)
        out = out - cyl(*xy, -1, P.Z_RIM + 1, P.D_M2)
    from lebid import gear as G

    out = out - G.eye()  # the chin: the lens looks over it
    x0, t, y0, y1, zt = CHEEK
    for sx in (1, -1):
        lo, hi = sorted((sx * x0, sx * (x0 + t)))
        out = out + box(lo, y0, P.T_FLOOR - 0.5, hi, y1, zt)
        lo, hi = sorted((sx * (x0 + t - 0.5), sx * (x0 + t + 2.5)))  # tied into the tub wall below the rim
        out = out + (box(lo, y0, P.T_FLOOR - 0.5, hi, y1, P.Z_RIM) & prism(body_face(), 0, P.Z_RIM))
    out = out - Pos(0, CAM_PIVOT[1], CAM_PIVOT[2]) * Cylinder(P.D_M2 / 2, 2 * (x0 + t + 1), rotation=(0, 90, 0))
    for sx in (1, -1):
        out = out - box(
            sx * P.STRAP_X - P.STRAP[1] / 2,
            P.STRAP_Y - P.STRAP[0] / 2,
            -1,
            sx * P.STRAP_X + P.STRAP[1] / 2,
            P.STRAP_Y + P.STRAP[0] / 2,
            P.T_FLOOR + 1,
        )
    for xy, d in FLOOR_WINDOWS:
        out = out - cyl(*xy, -1, P.T_FLOOR + 1, d)
    for a, b, w in FLOOR_SLOTS:
        out = out - prism(strip(a, b, w) + disc(a, w) + disc(b, w), -1, P.T_FLOOR + 1)
    return out


# --- the canopy ----------------------------------------------------------------------------------
# Lofted along Y through cross-sections. The outside of each section is a straight skirt over the rim,
# then a quarter superellipse to the crest. The inside is the largest shape that keeps T_CANOPY of wall and
# never leans in faster than 45 deg going up: printed standing on its rim, it needs no support.
N_PROFILE = 24


def crest(y: float) -> float:
    ys = [c[0] for c in P.CREST]
    y = min(max(y, ys[0]), ys[-1])
    for (y0, z0), (y1, z1) in zip(P.CREST, P.CREST[1:], strict=False):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            return z0 + (z1 - z0) * (1 - cos(pi * t)) / 2
    return P.CREST[-1][1]


def outer_profile(y: float, n: int = 120, grow: float = 0.0) -> list:
    """Right half of the outside, rim to crest, as (x, z)."""
    b, za, zt = half_width(y) + grow, P.Z_RIM + P.SKIRT, crest(y) + grow
    out = [(b, P.Z_RIM)]
    for i in range(n + 1):  # a superellipse: fuller shoulders than an ellipse, room for the stack's top
        th = pi / 2 * i / n
        out.append((b * cos(th) ** (2 / P.FULLNESS), za + (zt - za) * sin(th) ** (2 / P.FULLNESS)))
    return out


BRIDGE_HALF = 8.0  # the flat ceiling the printer bridges is at most 16 mm wide where the canopy is wide
CEILING_FLAT = 18.0  # the ceiling is flat over |y| < this, at the lowest of those sections' limits


def _inset(y: float) -> list:
    """The outside of the section moved T_CANOPY inward along its normal, as (x, z)."""
    pts = outer_profile(y)
    out = []
    for i in range(1, len(pts) - 1):
        (xa, za), (xb, zb) = pts[i - 1], pts[i + 1]
        dx, dz = xb - xa, zb - za
        n = hypot(dx, dz)
        x, z = pts[i]
        out.append((x - P.T_CANOPY * dz / n, z + P.T_CANOPY * dx / n))
    return out


def _limit(inset: list, zq: float) -> float:
    """The inset's x at height zq; below its first point, that point's x; above its top, -1."""
    best = None
    for (x0, z0), (x1, z1) in zip(inset, inset[1:], strict=False):
        if min(z0, z1) <= zq <= max(z0, z1) and z1 != z0:
            x = x0 + (x1 - x0) * (zq - z0) / (z1 - z0)
            best = x if best is None else min(best, x)
    if best is None:
        best = inset[0][0] if zq < inset[0][1] else -1.0
    return best


def _raw_ceiling(y: float) -> float:
    """The highest flat ceiling at most 2 * BRIDGE_HALF wide (in a narrow section, 60 % of its width)
    that keeps T_CANOPY of wall."""
    inset = _inset(y)
    want = min(BRIDGE_HALF, 0.6 * _limit(inset, P.Z_RIM))
    z = P.Z_RIM
    while _limit(inset, z + 0.25) >= want:
        z += 0.25
    return z - 0.3


@lru_cache
def ceilings(ys: tuple) -> tuple:
    """The ceiling along the length: flat (a bridge) over the middle; towards nose and tail each
    section's own limit, which falls as steeply as the crest does (CREST is egg-shaped for that)."""
    raw = [_raw_ceiling(y) for y in ys]
    flat = min(r for r, y in zip(raw, ys, strict=True) if abs(y) <= CEILING_FLAT)
    return tuple(min(flat, r) for r in raw)


def inner_profile(y: float, ceiling: float) -> list:
    """Right half of the inside, from just under the rim up to its flat ceiling (or apex), as (x, z).

    The largest outline that keeps T_CANOPY of wall and never leans in faster than 45 deg going up:
    x(z) = min over the heights z2 above z (up to the ceiling) of inset(z2) + (z2 - z)."""
    inset = _inset(y)
    zs = [P.Z_RIM - 1.0 + k * 0.25 for k in range(int((ceiling - P.Z_RIM + 1.0) / 0.25) + 1)]
    lim = [_limit(inset, z) for z in zs]
    prof = []
    for i, z in enumerate(zs):
        x = min(lim[j] + (zs[j] - z) for j in range(i, len(zs)))
        if x <= 0:
            x0, z0 = prof[-1]
            prof.append((0.0, z0 + x0))
            return prof
        prof.append((x, z))
    prof.append((0.0, prof[-1][1]))  # the flat ceiling, out to the centre line
    return prof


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


def _section(y: float, half: list, z_bottom: float, smooth: bool) -> Wire:
    if not smooth and half[-1][1] == half[-2][1]:  # a flat ceiling: keep its corner sharp
        right = [Vector(x, y, z) for x, z in _resample(half[:-1], N_PROFILE - 1)]
        right.append(Vector(0, y, half[-1][1]))
        left = [Vector(-v.X, y, v.Z) for v in reversed(right)]
        edges = [Edge.make_spline(right[:-1]), Edge.make_line(right[-2], left[1]), Edge.make_spline(left[1:])]
        rb, lb = Vector(right[0].X, y, z_bottom), Vector(-right[0].X, y, z_bottom)
        if right[0].Z > z_bottom + 1e-6:
            edges = [Edge.make_line(rb, right[0]), *edges, Edge.make_line(left[-1], lb)]
        return Wire([*edges, Edge.make_line(lb, rb)])
    right = [Vector(x, y, z) for x, z in _resample(half, N_PROFILE)]
    right[-1] = Vector(0, y, right[-1].Z)
    left = [Vector(-v.X, y, v.Z) for v in reversed(right)]
    rb, lb = Vector(right[0].X, y, z_bottom), Vector(-right[0].X, y, z_bottom)
    if smooth:
        edges = [Edge.make_spline(right + left[1:], tangents=[Vector(0, 0, 1), Vector(0, 0, -1)])]
    else:
        edges = [Edge.make_spline(right), Edge.make_spline(left)]
    if right[0].Z > z_bottom + 1e-6:
        edges = [Edge.make_line(rb, right[0]), *edges, Edge.make_line(left[-1], lb)]
    edges.append(Edge.make_line(lb, rb))
    return Wire(edges)


def stations(y0: float, y1: float, n: int = 22) -> list:
    return [y0 + (y1 - y0) * (1 - cos(pi * k / (n - 1))) / 2 for k in range(n)]


CANOPY_Y = (-52.6, 50.6)  # the tub's own tips: the canopy closes over them
CAVITY_Y = (-49.0, 47.5)


def canopy_outer(grow: float = 0.0, z_bottom: float = P.Z_RIM) -> Part:
    secs = []
    for y in stations(CANOPY_Y[0] - grow, CANOPY_Y[1] + grow):
        prof = outer_profile(y, 60, grow)
        secs.append(_section(y, prof[1:], z_bottom, smooth=True))
    return Solid.make_loft(secs)


TERRACE = 2.0  # the ceiling steps down towards nose and tail in flat terraces this tall


def _reach(level: float, sign: int) -> float:
    """How far from y = 0 (forward for sign +1) every section can still take a ceiling at level."""
    lo, hi = 0.0, (CAVITY_Y[1] if sign > 0 else -CAVITY_Y[0])
    if _raw_ceiling(sign * hi) >= level:
        return hi
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _raw_ceiling(sign * mid) >= level else (lo, mid)
    return lo


@lru_cache
def terraces() -> tuple:
    """(ceiling, y0, y1) of each flat-ceilinged cavity; together they make the inside."""
    ys = tuple(stations(*CAVITY_Y))
    level = min(ceilings(ys))
    top = max(ceilings(ys))
    out, z = [], top
    while z > P.Z_RIM + 1.0:
        y0, y1 = -_reach(z, -1), _reach(z, 1)
        if y1 - y0 > 4:
            out.append((z, y0, y1))
        z -= TERRACE
    del level
    return tuple(out)


def ceiling_at(y: float) -> float:
    return max((z for z, y0, y1 in terraces() if y0 <= y <= y1), default=terraces()[-1][0])


RISER = 0.3  # mm along the length a terrace's step takes: 2 mm up in 0.3 is steep enough to print


def canopy_inner() -> Part:
    """Flat ceilings only (bridges), stepping down in terraces towards nose and tail: one ruled loft
    whose stations sit in pairs either side of every step."""
    edges = sorted({e for _z, y0, y1 in terraces()[:-1] for e in (y0, y1)})
    ys = [y for y in stations(*CAVITY_Y, 44) if all(abs(y - e) > 0.6 for e in edges)]
    for e in edges:
        ys += [e - RISER / 2, e + RISER / 2]
    ys = sorted(ys)
    secs = [_section(y, inner_profile(y, ceiling_at(y)), P.Z_RIM - 1.0, smooth=False) for y in ys]
    return Solid.make_loft(secs, ruled=True)


def antenna_axis():
    """The socket's mouth on the canopy's crest and the boot's outward direction: up and raked back."""
    y, rake, _bore = P.ANTENNA
    r = radians(rake)
    return (0.0, y, crest(y)), (0.0, -sin(r), cos(r))


CHEEK = (9.85, 1.6, 30.5, 38.5, 19.0)  # in the unibody: inner x, thickness, y0, y1, top z
GILLS = [(-11.0 + 6.5 * k) for k in range(4)]  # y of each gill's foot


@lru_cache
def canopy() -> Part:
    from lebid import gear as G

    shell = canopy_outer()
    out = shell - canopy_inner()
    for xy in P.POSTS:
        col = cyl(*xy, P.Z_RIM, 40, P.POST_D) & shell
        out = out + col
        out = out - cyl(*xy, P.Z_RIM - 1, P.Z_RIM + 9, P.D_PILOT)
    # the camera's side screws: one M2 each side, straight through wall and cheek
    out = out - Pos(0, G.CAM_PIVOT[1], G.CAM_PIVOT[2]) * Cylinder(P.D_M2 / 2, 60, rotation=(0, 90, 0))
    out = out - G.eye()
    # the antenna boot's socket in the tail
    mouth, out_dir = antenna_axis()
    bore = P.ANTENNA[2]
    start = tuple(mouth[i] + 4.0 * out_dir[i] for i in range(3))
    inward = tuple(-c for c in out_dir)
    # a slot, not a round hole: the boot's flat blade keys into it and cannot turn
    sock = extrude(Plane(origin=start, x_dir=(1, 0, 0), z_dir=inward) * Rectangle(3.5, bore), amount=14.0)
    out = out - sock
    # gills: slots raked back 35 deg through both side walls, over the ESC
    for y in GILLS:
        g = Polygon((y, 15.0), (y + 1.8, 15.0), (y + 1.8 - 8.0 * 0.70, 23.0), (y - 8.0 * 0.70, 23.0), align=None)
        slab = extrude(Plane(origin=(12.0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * g, amount=14)
        out = out - slab - slab.mirror(Plane.YZ)
    return out


CAMERA_CUT_GROW = 1.0


# --- everything ----------------------------------------------------------------------------------
@lru_cache
def parts() -> dict[str, Part]:
    return {"unibody": unibody(), "canopy": canopy()}
