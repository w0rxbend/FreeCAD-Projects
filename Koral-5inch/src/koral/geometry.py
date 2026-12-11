"""The two printed structural parts: the unibody and the belly plate.

The unibody is designed to print upside down on its flat top, so every shape below it is either a
vertical wall (it simply grows) or a window whose upper edge in the printer, its lower edge on the quad,
comes to a point at 55 deg (a droplet). Plan shapes are polygons sampled from smooth curves and rounded
by offsetting out and in (large fillets in plan); side profiles are sampled splines; the chord along
each arm is a circle swept along a spline; the shins are lofts between two slots.
"""

from functools import lru_cache
from math import cos, hypot, pi, radians, sin, sqrt, tan

from build123d import (
    Align,
    Axis,
    Box,
    Circle,
    Cone,
    Cylinder,
    Edge,
    Kind,
    Part,
    Plane,
    Polygon,
    Pos,
    RectangleRounded,
    Sketch,
    SkipClean,
    SlotOverall,
    Vector,
    Wire,
    extrude,
    loft,
    offset,
    sweep,
)

from koral import params as P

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


def slot(p0, p1, w: float) -> Sketch:
    return strip(p0, p1, w) + disc(p0, w) + disc(p1, w)


def cyl(x, y, z0, z1, d) -> Part:
    return Pos(x, y, z0) * Cylinder(d / 2, z1 - z0, align=MIN_Z)


def box(x0, y0, z0, x1, y1, z1) -> Part:
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def prism(face, z0: float, z1: float) -> Part:
    return Pos(0, 0, z0) * extrude(face, amount=z1 - z0)


def prism_x(face, x0: float, x1: float) -> Part:
    """A profile drawn as (y, z), extruded along X."""
    return extrude(Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * face, amount=x1 - x0)


def prism_y(face, y0: float, y1: float) -> Part:
    """A profile drawn as (x, z), extruded along Y."""
    return extrude(Plane(origin=(0, y1, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * face, amount=y1 - y0)


def droplet(c, a: float, n: int = 28) -> list:
    """A round window whose lower end comes to a point: printed upside down, that point is the top of
    the hole, two sides at 90 - TIP_DROP deg, no bridge. c is the circle's centre, a its radius."""
    phi = radians(P.TIP_DROP)
    t0, t1 = -phi, pi + phi
    pts = [(c[0] + a * cos(t0 + (t1 - t0) * i / n), c[1] + a * sin(t0 + (t1 - t0) * i / n)) for i in range(n + 1)]
    pts.append((c[0], c[1] - a / sin(phi)))
    return pts


def droplet_height(a: float) -> float:
    return a + a / sin(radians(P.TIP_DROP))


# --- the keel outline ----------------------------------------------------------------------------
N_BODY = 220


@lru_cache
def keel_points() -> tuple:
    pts = P.KEEL + [(-x, y) for x, y in reversed(P.KEEL)][1:-1]
    e = Edge.make_spline([Vector(x, y, 0) for x, y in pts], periodic=True)
    out = [e.position_at(i / N_BODY) for i in range(N_BODY)]
    return tuple((p.X, p.Y) for p in out)


def grown(points, g: float) -> list:
    """Each point of a closed outline moved g outward along the outline's normal."""
    pts = list(points)
    a2 = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1], strict=True))
    s = 1 if a2 > 0 else -1
    out = []
    for i, (x, y) in enumerate(pts):
        (xa, ya), (xb, yb) = pts[i - 1], pts[(i + 1) % len(pts)]
        dx, dy = xb - xa, yb - ya
        n = hypot(dx, dy)
        out.append((x + s * g * dy / n, y - s * g * dx / n))
    return out


def _inside(pts, x: float, y: float) -> bool:
    c = False
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1], strict=True):
        if (y0 > y) != (y1 > y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0):
            c = not c
    return c


def inside_keel(x: float, y: float) -> bool:
    return _inside(list(keel_points()), x, y)


def inside_bay(x: float, y: float) -> bool:
    return _inside(grown(keel_points(), -P.T_WALL), x, y)


@lru_cache
def keel_outer() -> Sketch:
    return poly(keel_points())


@lru_cache
def keel_inner() -> Sketch:
    return poly(grown(keel_points(), -P.T_WALL))


def half_width(y: float, pts=None) -> float:
    pts = [p for p in (pts or keel_points()) if p[0] >= 0]
    best = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:], strict=False):
        if (y0 - y) * (y1 - y) <= 0 and y0 != y1:
            best = max(best, x0 + (x1 - x0) * (y - y0) / (y1 - y0))
    return best


@lru_cache
def r_wall() -> float:
    return P.keel_r()


# --- the arm, in its own frame: r along it from the centre, a across it (+ to the left) ----------
ANGLE = 45.0  # the front-right arm's direction; the others are its mirror images


def to_global(r: float, a: float, quad: str = "front_right") -> tuple[float, float]:
    c = 1 / sqrt(2)
    x, y = (r - a) * c, (r + a) * c
    sx, sy = P.sign(quad)
    return (sx * x, sy * y)


def flange_half_width(r: float) -> float:
    r0, r1 = r_wall(), P.R_M - P.PAD_R
    if r <= r0:
        return P.W_ROOT
    if r >= r1:
        return P.W_TIP
    t = (r - r0) / (r1 - r0)
    return P.W_TIP + (P.W_ROOT - P.W_TIP) * (1 - t) ** 1.15


def edge_strip(r: float) -> float:
    """Width of each solid edge strip of the flange: just wide enough that F_SIDE at the motor brings
    the flange's outer edge to STRENGTH; the flange is solid over the web (STRIP) and between."""
    w, t = flange_half_width(r), P.T_DECK
    m = P.F_SIDE * (P.R_M - r)

    def ok(c):
        i = t * (2 * P.STRIP) ** 3 / 12 + 2 * t * (w**3 - (w - c) ** 3) / 3
        return m * w / i <= P.STRENGTH

    lo, hi = 2.4, w - P.STRIP
    if ok(lo):
        return lo
    if not ok(hi):
        return hi
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if ok(mid) else (mid, hi)
    return hi


FLANGE_WINDOWS = 1  # one leaf-shaped window each side of the web strip
RIB = 4.0
MIN_LEAF = 2.6


def flange_window_spans() -> list[tuple[float, float]]:
    r0, r1 = r_wall() + 1.5, P.R_M - P.PAD_R - 2.0
    out, step = [], (r1 - r0 + RIB) / FLANGE_WINDOWS
    for k in range(FLANGE_WINDOWS):
        out.append((r0 + k * step, r0 + (k + 1) * step - RIB))
    return out


def flange_window(r: float, side: int) -> tuple[float, float] | None:
    """The window's inner and outer offsets (positive) at r, or None where there is none."""
    for a0, a1 in flange_window_spans():
        if a0 <= r <= a1:
            # never wider than the stress allows; a smooth envelope closes it to a point at both ends
            env = sin(pi * (r - a0) / (a1 - a0)) ** 0.45
            w = (flange_half_width(r) - edge_strip(r) - P.STRIP) * env
            return (P.STRIP, P.STRIP + w) if w >= MIN_LEAF else None
    return None


def _leaf(points) -> Sketch | None:
    """A window polygon with its corners rounded; None if it is too thin to round."""
    for r in (2.4, 1.6, 1.0):
        try:
            out = open_(poly(points), r)
            if out.area > 4.0:
                return out
        except Exception:  # noqa: BLE001 - offsetting a sliver collapses it
            continue
    return None


def flange_windows(quad: str) -> Sketch | None:
    out = None
    for a0, a1 in flange_window_spans():
        for side in (1, -1):
            runs, run = [], []
            for i in range(41):
                r = a0 + (a1 - a0) * i / 40
                win = flange_window(r, side)
                if win is None:
                    if run:
                        runs.append(run)
                    run = []
                    continue
                run.append((to_global(r, side * win[0], quad), to_global(r, side * win[1], quad)))
            if run:
                runs.append(run)
            for run in runs:
                if len(run) < 6:
                    continue
                leaf = _leaf([p for p, _ in run] + [q for _, q in run][::-1])
                if leaf is not None:
                    out = leaf if out is None else out + leaf
    return out


def arm_band(quad: str) -> Sketch:
    rs = [18.0 + (P.R_M - 18.0) * i / 40 for i in range(41)]
    left = [to_global(r, flange_half_width(r), quad) for r in rs]
    right = [to_global(r, -flange_half_width(r), quad) for r in rs]
    return poly(left + right[::-1])


# --- the chord, the web and its windows (in the arm's vertical plane: (r, z)) --------------------
@lru_cache
def chord_points() -> tuple:
    r0 = r_wall() - 1.2
    pts = [(r0 + dr, z) for dr, z in P.CHORD]
    pts.append((shin_r(-26.6), -26.6))
    return tuple(pts)


@lru_cache
def chord_edge() -> Edge:
    return Edge.make_spline([Vector(r, 0, z) for r, z in chord_points()])


@lru_cache
def chord_samples(n: int = 160) -> tuple:
    e = chord_edge()
    return tuple((p.X, p.Z) for p in (e.position_at(i / n) for i in range(n + 1)))


def chord_z(r: float) -> float:
    pts = chord_samples()
    if r <= pts[0][0]:
        return pts[0][1]
    for (r0, z0), (r1, z1) in zip(pts, pts[1:], strict=False):
        if r0 <= r <= r1:
            return z0 + (z1 - z0) * (r - r0) / (r1 - r0)
    return pts[-1][1]


def shin_r(z: float) -> float:
    """Where the shin's centre is at height z: it leans out by SPLAY going down."""
    return P.R_SHIN - z * tan(radians(P.SPLAY))


def shin_half(z: float) -> tuple[float, float]:
    """Half length (along the arm) and half width (across) of the shin at height z."""
    t = min(max(z / P.Z_FOOT, 0.0), 1.0)
    return (
        (P.SHIN_TOP[0] + (P.SHIN_FOOT[0] - P.SHIN_TOP[0]) * t) / 2,
        (P.SHIN_TOP[1] + (P.SHIN_FOOT[1] - P.SHIN_TOP[1]) * t) / 2,
    )


def window_top(r: float) -> float:
    on_pad = abs(r - P.R_M) <= P.PAD_R + 0.5
    return (-P.T_PAD if on_pad else -P.T_DECK) - 0.9


def bead_section() -> list:
    """The chord's teardrop section about its centre: (across, up)."""
    phi = radians(P.BEAD_DROP)
    ts = [-phi + (pi + 2 * phi) * i / 24 for i in range(25)]
    return [(P.R_BEAD * cos(t), -P.R_BEAD * sin(t)) for t in ts] + [(0.0, P.R_BEAD / sin(phi))]


def window_bottom(r: float) -> float:
    return chord_z(r) + P.R_BEAD / sin(radians(P.BEAD_DROP)) + 0.6


def _fits(pts, placed) -> bool:
    for r, z in pts:
        if r < r_wall() + 2.0 or z > window_top(r) or z < window_bottom(r):
            return False
        if r > shin_r(z) - shin_half(z)[0] - P.STRUT:
            return False
    for other in placed:
        for r, z in pts[::2]:
            if min(hypot(r - r2, z - z2) for r2, z2 in other[::2]) < P.STRUT:
                return False
    return True


A_MIN = 2.6


def _best(rc: float, placed) -> tuple[float, list] | None:
    """The largest droplet centred at rc that fits under the flange and above the chord."""
    a = 12.0
    while a >= A_MIN:
        top = min(window_top(rc - a), window_top(rc), window_top(rc + a))
        pts = droplet((rc, top - a), a)
        if _fits(pts, placed):
            return a, pts
        a -= 0.2
    return None


@lru_cache
def web_windows() -> tuple:
    """Droplets packed along the web from the keel outward, each as large as the depth allows:
    the web carries shear between flange and chord, so what stays is a row of struts >= STRUT."""
    placed: list = []
    rc = r_wall() + 2.0
    end = P.R_SHIN
    while rc < end:
        got = _best(rc, placed)
        if got is None:
            rc += 0.5
            continue
        # slide on while the droplet keeps growing: settle where it is largest
        a, pts = got
        while rc + 0.5 < end:
            nxt = _best(rc + 0.5, placed)
            if nxt is None or nxt[0] <= a:
                break
            rc += 0.5
            a, pts = nxt
        placed.append(pts)
        rc += a + 0.5
    return tuple(tuple(p) for p in placed)


def web_profile() -> list:
    """The web's outline in (r, z): under the flange from the keel to the shin, down to the chord."""
    pts = chord_samples()
    top = [(pts[0][0], -2.0), (P.R_SHIN, -2.0)]
    return top + list(reversed(pts))


@lru_cache
def arm_local() -> Part:
    """One arm's web, chord and shin, in the arm's frame (x along it, y across), before placing.
    Every hole in them is cut here, on the small solid, never on the whole unibody."""
    face = poly(web_profile())
    for w in web_windows():
        face = face - poly(w)
    # room under the motor's shaft and circlip: a V, so the printer never bridges it
    h = P.MOTOR_BORE / 2 + 0.3
    face = face - poly([(P.R_M - h, -1.0), (P.R_M + h, -1.0), (P.R_M + h, -P.T_PAD - 0.3),
                        (P.R_M, -P.T_PAD - 0.3 - h * tan(radians(50))), (P.R_M - h, -P.T_PAD - 0.3)])  # fmt: skip
    pl = Plane(origin=(0, P.T_WEB / 2, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    web = extrude(pl * face, amount=P.T_WEB)
    e = chord_edge()
    p0, t0 = e.position_at(0), e.tangent_at(0)
    # a teardrop section, its point up into the web: printed upside down its flanks are 55 deg, no ledge
    bead = sweep(Plane(origin=p0, x_dir=(0, 1, 0), z_dir=t0) * Polygon(*bead_section(), align=None), path=Wire([e]))
    shin = loft(
        [
            Pos(shin_r(-0.4), 0, -0.4) * SlotOverall(P.SHIN_TOP[0], P.SHIN_TOP[1]),
            Pos(shin_r(P.Z_FOOT), 0, P.Z_FOOT) * SlotOverall(P.SHIN_FOOT[0], P.SHIN_FOOT[1]),
        ]
    )
    return web + bead + shin - shin_core_local()


def place(part: Part, quad: str) -> Part:
    out = part.rotate(Axis.Z, ANGLE)
    sx, sy = P.sign(quad)
    if sx < 0:
        out = out.mirror(Plane.YZ)
    if sy < 0:
        out = out.mirror(Plane.XZ)
    return out


# --- the unibody ---------------------------------------------------------------------------------
def shin_cap(quad: str) -> Sketch:
    """The pad drawn out over the shin's top: the pad becomes a teardrop pointing outward."""
    a = to_global(P.R_M, 0.0, quad)
    b = to_global(P.R_SHIN + P.SHIN_TOP[0] / 2 - P.SHIN_TOP[1] / 2 + 1.0, 0.0, quad)
    return slot(a, b, P.SHIN_TOP[1] + 4.0)


def xt60_box() -> tuple[float, float, float, float]:
    w, _h, length = P.XT60
    return (-w / 2, P.XT60_Y - length, w / 2, P.XT60_Y)


@lru_cache
def plan() -> Sketch:
    out = Sketch() + keel_outer() + Pos(0, P.STRAP_Y) * RectangleRounded(2 * P.WAIST[0], 2 * P.WAIST[1], 10.0)
    for q in P.QUADS:
        out = out + arm_band(q) + disc(P.MOTORS[q], 2 * P.PAD_R) + shin_cap(q)
    x0, y0, x1, _y1 = xt60_box()
    t = P.T_XT60_WALL + 3.4
    out = out + Pos(0, (y0 + P.XT60_Y + 4) / 2) * RectangleRounded(x1 - x0 + 2 * t, P.XT60_Y + 4 - y0 + 1.5, 5.0)
    return close(out, P.BLEND)


def stack_holes() -> list:
    h = P.STACK / 2
    return [(sx * h, sy * h) for sx in (1, -1) for sy in (1, -1)]


def vtx_holes() -> list:
    h = P.VTX_HOLES / 2
    return [(sx * h, P.VTX_Y + sy * h) for sx in (1, -1) for sy in (1, -1)]


def motor_holes(quad: str) -> list:
    """16x16 turned 45 deg to the arm: the web and the shin pass between the screws."""
    mx, my = P.MOTORS[quad]
    h = P.MOTOR_HOLES / sqrt(2)
    return [(mx + h, my), (mx, my + h), (mx - h, my), (mx, my - h)]


def pilasters() -> list:
    return [(sx * x, y) for x, y in P.PILASTERS for sx in (1, -1)]


def wire_slot(quad: str) -> Sketch:
    r0, r1, w = P.WIRE_SLOT
    return slot(to_global(r0 + w / 2, 0, quad), to_global(r1 - w / 2, 0, quad), w)


DECK_LEAVES = [(8.0, -13.0, 11.0, 4.2), (-8.0, -13.0, 11.0, 4.2), (0.0, 15.0, 31.0, 5.0),
               (0.0, -42.0, -24.0, 5.0)]  # fmt: skip  # (x, y0, y1, half width): air, wires, lightness


def leaf(x: float, y0: float, y1: float, h: float, n: int = 30) -> Sketch:
    """A vesica along y: pointed at both ends, h wide either side at its middle."""
    ys = [y0 + (y1 - y0) * i / n for i in range(n + 1)]
    right = [(x + h * sin(pi * (y - y0) / (y1 - y0)) ** 0.7, y) for y in ys]
    left = [(2 * x - px, y) for px, y in right[::-1]]
    return poly(right[1:-1] + [(x, y1)] + left[1:-1] + [(x, y0)])


def strap_slots() -> Sketch:
    out = None
    for sx in (1, -1):
        for x in P.STRAP_X:
            s = Pos(sx * x, P.STRAP_Y) * RectangleRounded(P.STRAP[1], P.STRAP[0], 1.2)
            out = s if out is None else out + s
    return out


def tube_axis() -> tuple:
    x, y, rake = P.TUBE
    r = radians(rake)
    return (x, y, 0.0), (0.0, -sin(r), cos(r))


def tube_hole(d: float, z0: float = -12.0, z1: float = 12.0) -> Part:
    (x, y, _z), (dx, dy, dz) = tube_axis()
    o = (x + dx * z0 / dz, y + dy * z0 / dz, z0)
    return extrude(Plane(origin=o, z_dir=(dx, dy, dz)) * Circle(d / 2), amount=(z1 - z0) / dz)


def keel_bottom(y: float) -> float:
    """The keel's lower edge in side view: flat over the belly, a cosine up to the nose and the tail."""
    y0, y1 = P.KEEL_FLAT
    nose, tail = P.KEEL[0][1], P.KEEL[-1][1]
    if y > y1:
        t = min((y - y1) / (nose - y1), 1.0)
        return P.Z_KEEL + (P.Z_NOSE_TIP - P.Z_KEEL) * (1 - cos(pi * t)) / 2
    if y < y0:
        t = min((y0 - y) / (y0 - tail), 1.0)
        return P.Z_KEEL + (P.Z_TAIL_TIP - P.Z_KEEL) * (1 - cos(pi * t)) / 2
    return P.Z_KEEL


def keel_profile_cut() -> Part:
    """Everything under the keel's lower edge, as a slab across the quad."""
    ys = [-80.0 + 160.0 * i / 160 for i in range(161)]
    pts = [(y, keel_bottom(y)) for y in ys] + [(80.0, -60.0), (-80.0, -60.0)]
    return prism_x(poly(pts), -45.0, 45.0)


def keel_windows() -> Part:
    """Droplets through the keel's side walls: the stack bay's air, and its lightness."""
    out = None
    for yc, zc, a in KEEL_WINDOWS:
        face = poly(droplet((yc, zc), a))
        x = half_width(yc)
        for sx in (1, -1):
            lo, hi = sorted((sx * (x - P.T_WALL - 2.5), sx * (x + 2.0)))
            w = prism_x(face, lo, hi)
            out = w if out is None else out + w
    return out


KEEL_WINDOWS = [(10.6, -12.2, 8.2), (-10.6, -12.2, 8.2), (-37.5, -11.5, 6.6), (-52.5, -9.5, 4.4),
                (30.0, -9.0, 3.8), (52.5, -8.5, 3.8)]  # fmt: skip  # (y, z of the circle, radius)


def pilaster(xy) -> Part:
    """A short column for a belly screw, merged into the keel wall; a 45 deg cone above it, so printed
    upside down it grows out of the wall without a ledge."""
    r = P.PILASTER_D / 2
    z1 = P.Z_KEEL + P.PILASTER_H
    col = cyl(*xy, P.Z_KEEL, z1, P.PILASTER_D)
    cone = Pos(xy[0], xy[1], z1) * Cone(r, 0.01, r, align=MIN_Z)
    return col + cone


def shin_core_local() -> Part:
    """The hollow inside a shin, open at the foot (the TPU tip covers it), in the arm's frame."""
    w = P.SHIN_WALL
    top = (P.SHIN_TOP[0] + (P.SHIN_FOOT[0] - P.SHIN_TOP[0]) * P.Z_SHIN_CORE / P.Z_FOOT,
           P.SHIN_TOP[1] + (P.SHIN_FOOT[1] - P.SHIN_TOP[1]) * P.Z_SHIN_CORE / P.Z_FOOT)  # fmt: skip
    return loft(
        [
            Pos(shin_r(P.Z_SHIN_CORE), 0, P.Z_SHIN_CORE) * SlotOverall(top[0] - 2 * w, top[1] - 2 * w),
            Pos(shin_r(P.Z_FOOT - 1.0), 0, P.Z_FOOT - 1.0)
            * SlotOverall(P.SHIN_FOOT[0] - 2 * w + 0.1, P.SHIN_FOOT[1] - 2 * w + 0.1),
        ]
    )


def eye() -> Part:
    from koral import gear as G

    return G.eye()


@lru_cache
def arms() -> Part:
    local = arm_local()
    out = None
    for q in P.QUADS:
        a = place(local, q)
        out = a if out is None else out + a
    # nothing of the arms reaches into the stack bay: trimmed 0.4 mm inside the wall, never on its face
    return out - prism(poly(grown(keel_points(), -P.T_WALL + 0.4)), P.Z_KEEL - 5, -1.0)


def tube_hole_xy() -> tuple[float, float]:
    """Where the raked tube crosses the deck's mid-plane: the deck's hole is vertical, a little wider."""
    (x, y, _z), (_dx, dy, dz) = tube_axis()
    return (x, y - dy / dz * P.T_DECK / 2)


def plate() -> Part:
    """Deck, arm flanges and pads: every hole through them cut in 2D, so the flat top stays one clean face."""
    face = plan() - strap_slots()
    for q in P.QUADS:
        face = face - flange_windows(q) - wire_slot(q) - disc(P.MOTORS[q], P.MOTOR_BORE)
        for xy in motor_holes(q):
            face = face - disc(xy, P.D_M3)
    for x, y0, y1, h in DECK_LEAVES:
        face = face - leaf(x, y0, y1, h)
    face = face - disc(P.SMA, P.D_SMA) - disc(tube_hole_xy(), P.D_TUBE + 1.8)
    for sx in (1, -1):  # zip tie round the XT60
        xc = sx * (P.XT60[0] / 2 + P.T_XT60_WALL + 1.6)
        face = face - rect(xc - 0.8, P.XT60_Y - 10.5, xc + 0.8, P.XT60_Y - 6.5)
    out = prism(face, -P.T_DECK, 0.0) - eye()
    # over the stack bay the deck is thinner: a 1 mm pocket from below, clear of the walls
    out = out - prism(poly(grown(keel_points(), -P.T_WALL - 1.5)), -P.T_DECK - 1.0, -P.T_DECK_BAY)
    for q in P.QUADS:
        pad = cyl(*P.MOTORS[q], -P.T_PAD, -0.5, 2 * P.PAD_R) - cyl(*P.MOTORS[q], -P.T_PAD - 1, 0, P.MOTOR_BORE)
        for xy in motor_holes(q):
            pad = pad - cyl(*xy, -P.T_PAD - 1.0, 0.0, P.D_M3)
        out = out + pad
    return out


def keel() -> Part:
    walls = keel_outer() - keel_inner() - rect(-P.NOSE_OPEN, P.NOSE_Y, P.NOSE_OPEN, 80)
    out = prism(walls, P.Z_KEEL, -1.0) - keel_profile_cut() - keel_windows()
    # the battery lead's way from the bay into the XT60 pocket
    out = out - prism_y(poly(droplet((0.0, -8.0), 4.4)), P.XT60_Y - 4.0, P.XT60_Y + 6.0)
    out = out - Pos(0, P.CAM_PIVOT[1], P.CAM_PIVOT[2]) * Cylinder(P.D_M2 / 2, 2 * P.NOSE_OPEN + 10, rotation=(0, 90, 0))
    for xy in pilasters():  # the front pilasters lean on the wall: their pilot holes go through it too
        out = out - cyl(*xy, P.Z_KEEL - 1, P.Z_KEEL + 8.0, P.D_PILOT_M2)
    return out - eye()


def fittings() -> list[Part]:
    """Bosses, pilasters and pocket walls under the deck, each with its own hole already in it."""
    out = []
    x0, y0, x1, y1 = xt60_box()
    h = P.XT60[1]
    for sx in (1, -1):  # the XT60 pocket: two walls under the deck's tail tab, the deck its roof
        lo, hi = sorted((sx * x1, sx * (x1 + P.T_XT60_WALL)))
        out.append(box(lo, y0, -P.T_DECK - h - 0.4, hi, y1 + 3.0, -1.0))
    for xy in stack_holes():  # M3 heat-set inserts (4 mm short ones), pushed in from below
        out.append(cyl(*xy, P.Z_BOSS, -1.0, P.BOSS_D) - cyl(*xy, P.Z_BOSS - 1, -P.T_DECK, P.D_INSERT))
    for xy in vtx_holes():
        out.append(cyl(*xy, P.Z_VTX_BOSS, -1.0, P.VTX_BOSS_D) - cyl(*xy, P.Z_VTX_BOSS - 1, -P.T_DECK, P.D_PILOT_M2))
    for xy in pilasters():
        out.append(pilaster(xy) - cyl(*xy, P.Z_KEEL - 1, P.Z_KEEL + 8.0, P.D_PILOT_M2))
    ring = cyl(*P.SMA, -P.T_DECK - 3.0, -1.0, P.SMA_BOSS) - cyl(*P.SMA, -10.0, 0.0, P.D_SMA)
    out.append(ring)
    return out


@lru_cache
def unibody() -> Part:
    # fused without build123d's clean step: unifying the deck's top face left vertices with
    # tolerances of up to 32 mm, and every later boolean near them came back empty
    pieces = [plate(), keel(), arms(), *fittings()]  # built outside: their own cuts do need the clean
    with SkipClean():
        out = pieces[0]
        for p in pieces[1:]:
            out = out + p
    return out


# --- the belly plate -----------------------------------------------------------------------------
BELLY_LEAVES = [(-12.5, -17.0, 17.0, 3.6), (0.0, -19.0, 19.0, 4.0), (12.5, -17.0, 17.0, 3.6)]


@lru_cache
def belly_outline() -> Sketch:
    y0, y1 = P.KEEL_FLAT
    return open_(keel_outer() & rect(-40, y0, 40, y1), 4.0)


@lru_cache
def belly() -> Part:
    face = belly_outline()
    for x, y0, y1, h in BELLY_LEAVES:
        face = face - leaf(x, y0, y1, h)
    for xy in pilasters():
        face = face - disc(xy, P.D_M2 + 0.2)
    out = prism(face, P.Z_KEEL - P.T_BELLY, P.Z_KEEL)
    return out - eye()


@lru_cache
def parts() -> dict[str, Part]:
    return {"unibody": unibody(), "belly": belly()}


def bedded(name: str, part: Part) -> Part:
    """A part as it lies on the bed: the unibody upside down on its flat top, the belly as it is."""
    if name == "unibody":
        out = part.rotate(Axis.Y, 180)
    else:
        out = part
    return out.translate((0, 0, -out.bounding_box().min.Z))
