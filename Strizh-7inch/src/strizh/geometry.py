"""The carbon skeleton: the 5 mm plate, the 2 mm deck and four standoffs.

Each carbon part is a `Plate`: one face (outline, holes, windows) and a thickness. The same face goes to
the DXF and is extruded for the model. The plate's outline is the body's spline, the four tapered arms
and the motor pads, rounded by offsetting out and in, so every inside corner is a 6 mm fillet.
"""

from dataclasses import dataclass
from functools import lru_cache
from math import hypot

from build123d import Align, Box, Circle, Cylinder, Edge, Kind, Part, Polygon, Pos, Sketch, Vector, extrude, offset

from strizh import params as P

MIN_Z = (Align.CENTER, Align.CENTER, Align.MIN)


@dataclass
class Plate:
    name: str
    face: Sketch
    thickness: float
    z: float
    count: int = 1

    def solid(self) -> Part:
        return extrude(self.face, amount=self.thickness)

    def placed(self) -> Part:
        return Pos(0, 0, self.z) * self.solid()


# --- 2D helpers ----------------------------------------------------------------------------------
def poly(points) -> Sketch:
    pts = [tuple(p) for p in points]
    area2 = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1], strict=True))
    return Polygon(*(pts if area2 > 0 else pts[::-1]), align=None)


def disc(xy, d: float) -> Sketch:
    return Pos(xy[0], xy[1]) * Circle(d / 2)


def close(shape, r: float):
    return offset(offset(shape, r, kind=Kind.ARC), -r, kind=Kind.ARC)


def open_(shape, r: float):
    return offset(offset(shape, -r, kind=Kind.ARC), r, kind=Kind.ARC)


def soften(shape, r: float):
    return close(open_(shape, r), r)


def rect(x0, y0, x1, y1) -> Sketch:
    return poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def slot(p0, p1, w: float) -> Sketch:
    (x0, y0), (x1, y1) = p0, p1
    n = hypot(x1 - x0, y1 - y0)
    nx, ny = -(y1 - y0) / n * w / 2, (x1 - x0) / n * w / 2
    body = poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)])
    return body + disc(p0, w) + disc(p1, w)


def cyl(x, y, z0, z1, d) -> Part:
    return Pos(x, y, z0) * Cylinder(d / 2, z1 - z0, align=MIN_Z)


def box(x0, y0, z0, x1, y1, z1) -> Part:
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def prism(face, z0: float, z1: float) -> Part:
    return Pos(0, 0, z0) * extrude(face, amount=z1 - z0)


# --- outlines ------------------------------------------------------------------------------------
N_BODY = 160


@lru_cache
def body_points() -> tuple:
    pts = P.BODY + [(-x, y) for x, y in reversed(P.BODY)][1:-1]
    e = Edge.make_spline([Vector(x, y, 0) for x, y in pts], periodic=True)
    return tuple((p.X, p.Y) for p in (e.position_at(i / N_BODY) for i in range(N_BODY)))


@lru_cache
def body_face() -> Sketch:
    return poly(body_points())


@lru_cache
def grown_points(g: float) -> tuple:
    """The body outline moved g outward along its normal (a true offset, round at the tips)."""
    pts = list(body_points())
    if g == 0:
        return tuple(pts)
    face = offset(poly(pts), g, kind=Kind.ARC)
    w = face.faces()[0].outer_wire()
    return tuple((p.X, p.Y) for p in (w.position_at(i / 400) for i in range(400)))


def half_width(y: float, g: float = 0.0) -> float:
    """The plate body's half width at y, or that of its outline grown by g."""
    pts = [p for p in grown_points(round(g, 4)) if p[0] >= 0]
    best = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:], strict=False):
        if (y0 - y) * (y1 - y) <= 0 and y0 != y1:
            best = max(best, x0 + (x1 - x0) * (y - y0) / (y1 - y0))
    return best


def arm_band(quad: str, u0: float, u1: float, grow: float = 0.0, steps: int = 24) -> Sketch:
    us = sorted({u0 + (u1 - u0) * i / steps for i in range(steps + 1)} | {u for u in (P.U_CLAMP,) if u0 < u < u1})
    left = [P.on_arm(quad, u, P.arm_width(u) / 2 + grow) for u in us]
    right = [P.on_arm(quad, u, -(P.arm_width(u) / 2 + grow)) for u in reversed(us)]
    return poly(left + right)


@lru_cache
def outline() -> Sketch:
    out = Sketch() + body_face()
    for q in P.QUADS:
        out = out + arm_band(q, 0.0, P.U_MOTOR) + disc(P.MOTORS[q], P.PAD_D)
    return close(out, P.BLEND)


# --- holes ---------------------------------------------------------------------------------------
def stack_holes() -> list:
    h = P.STACK / 2
    return [(sx * h, sy * h) for sx in (1, -1) for sy in (1, -1)]


def motor_holes(quad: str) -> list:
    """Both patterns' screw positions: 16x16 and 19x19 lie on the same diagonals."""
    out = []
    for size in P.MOTOR_HOLES:
        h = size / 2
        out += [P.on_arm(quad, P.U_MOTOR + a * h, b * h) for a in (1, -1) for b in (1, -1)]
    return out


def motor_slots(quad: str) -> list:
    """One slot per corner, from the 16x16 hole to the 19x19 one."""
    a, b = (s / 2 for s in P.MOTOR_HOLES)
    return [
        slot(P.on_arm(quad, P.U_MOTOR + sa * a, sb * a), P.on_arm(quad, P.U_MOTOR + sa * b, sb * b), P.D_M3)
        for sa in (1, -1)
        for sb in (1, -1)
    ]


def vtx_holes() -> list:
    """The VTX tray's screws (the Rush Tank Max Solo has no standard mounting pattern)."""
    return list(P.VTX_TRAY_HOLES)


def plate_windows() -> list[Sketch]:
    """Weight out of the body where no bolt and no shell needs it; nobody sees them."""
    return [
        soften(rect(-9.0, -9.0, 9.0, 9.0), 3.0),  # inside the stack
        slot((18.0, -31.0), (16.5, -44.0), 5.0),  # beside the VTX's tray
        slot((-18.0, -31.0), (-16.5, -44.0), 5.0),
        slot((18.5, 25.0), (17.0, 36.0), 5.0),  # beside the capacitor
        slot((-18.5, 25.0), (-17.0, 36.0), 5.0),
        slot((0.0, -36.0), (0.0, -54.0), 10.0),  # under the VTX's tray: air to its fan
        slot((14.5, -7.0), (14.5, 7.0), 6.0),
        slot((-14.5, -7.0), (-14.5, 7.0), 6.0),
    ]


@lru_cache
def plate() -> Plate:
    face = outline()
    for xy in sorted(set(stack_holes()) | set(P.STANDOFFS)):
        face -= disc(xy, P.D_M3)
    for xy in vtx_holes() + list(P.CRADLE_HOLES) + list(P.CAP_HOLES):
        face -= disc(xy, P.D_M2)
    for q in P.QUADS:
        face -= disc(P.MOTORS[q], P.MOTOR_BORE)
        for sl in motor_slots(q):
            face -= sl
    for w in plate_windows():
        face -= w
    return Plate("plate", face, P.T_PLATE, 0.0)


@lru_cache
def deck_outline() -> Sketch:
    """The deck follows the top shell's flat top, DECK_INSET in: a pebble-shaped inlay, flush."""
    from strizh import shell as S

    pts = []
    y = -70.0
    while y <= 70.0:
        d = S.flat_half(y) - P.DECK_INSET
        if d >= P.DECK_MIN and y <= P.DECK_Y1:
            pts.append((d, y))
        y += 1.0
    right = pts
    left = [(-x, yy) for x, yy in reversed(pts)]
    return soften(poly(right + left), 3.0)


@lru_cache
def deck() -> Plate:
    face = deck_outline()
    for xy in P.STANDOFFS:
        face -= disc(xy, P.D_M3)
    length, w = P.STRAP
    for sx in (1, -1):
        face -= slot(
            (sx * P.STRAP_X, P.STRAP_Y - length / 2 + w / 2), (sx * P.STRAP_X, P.STRAP_Y + length / 2 - w / 2), w
        )
    face -= slot((0.0, -28.0), (0.0, 14.0), 10.0)  # the battery lead and the air down to the stack
    return Plate("deck", face, P.T_DECK, P.Z_DECK)


def standoff() -> Part:
    h = P.Z_DECK - P.T_PLATE
    return Cylinder(P.STANDOFF_D / 2, h, align=MIN_Z) - Cylinder(1.25, h, align=MIN_Z)


@lru_cache
def build() -> dict[str, tuple[Part, str]]:
    out = {"plate": (plate().placed(), "carbon"), "deck": (deck().placed(), "carbon")}
    for i, (x, y) in enumerate(P.STANDOFFS):
        out[f"standoff_{i}"] = (Pos(x, y, P.T_PLATE) * standoff(), "aluminium")
    for name, (part, _m) in out.items():
        part.label = name
    return out


def parts() -> dict[str, Part]:
    return {n: p for n, (p, _m) in build().items()}


PLATES = {"plate": plate, "deck": deck}
