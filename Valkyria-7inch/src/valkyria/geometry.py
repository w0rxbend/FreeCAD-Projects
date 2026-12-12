"""Carbon skeleton geometry for Valkyria 7"."""

from dataclasses import dataclass
from functools import lru_cache
from math import hypot

from build123d import Align, Box, Circle, Cylinder, Kind, Part, Polygon, Pos, Sketch, extrude, offset

from valkyria import params as P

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


def poly(points) -> Sketch:
    pts = [tuple(p) for p in points]
    area2 = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1], strict=True))
    return Polygon(*(pts if area2 > 0 else pts[::-1]), align=None)


def whole(right_half) -> list[tuple[float, float]]:
    return list(right_half) + [(-x, y) for x, y in reversed(right_half)][1:-1]


def disc(xy, d: float) -> Sketch:
    return Pos(xy[0], xy[1]) * Circle(d / 2)


def rect(x0, y0, x1, y1) -> Sketch:
    return poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def slot(p0, p1, w: float) -> Sketch:
    (x0, y0), (x1, y1) = p0, p1
    n = hypot(x1 - x0, y1 - y0)
    nx, ny = -(y1 - y0) / n * w / 2, (x1 - x0) / n * w / 2
    return (
        poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)])
        + disc(p0, w)
        + disc(p1, w)
    )


def soften(shape: Sketch, r: float) -> Sketch:
    s = offset(offset(shape, -r, kind=Kind.ARC), r, kind=Kind.ARC)
    return offset(offset(s, r, kind=Kind.ARC), -r, kind=Kind.ARC)


def cyl(x, y, z0, z1, d) -> Part:
    return Pos(x, y, z0) * Cylinder(d / 2, z1 - z0, align=MIN_Z)


def box(x0, y0, z0, x1, y1, z1) -> Part:
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def prism(face, z0: float, z1: float) -> Part:
    return Pos(0, 0, z0) * extrude(face, amount=z1 - z0)


@lru_cache
def body_outline() -> Sketch:
    return soften(poly(whole(P.BODY_HALF)), P.BODY_ROUND)


@lru_cache
def clamp_outline() -> Sketch:
    return soften(poly(whole(P.CLAMP_HALF)), P.BODY_ROUND)


@lru_cache
def deck_outline() -> Sketch:
    return soften(poly(whole(P.DECK_HALF)), P.BODY_ROUND)


def arm_strip(quad: str, u0: float, u1: float, grow: float = 0.0, steps: int = 16) -> Sketch:
    us = sorted({u0 + (u1 - u0) * i / steps for i in range(steps + 1)} | {u for u in (P.U_CLAMP,) if u0 < u < u1})
    left = [P.on_arm(quad, u, P.arm_width(u) / 2 + grow) for u in us]
    right = [P.on_arm(quad, u, -(P.arm_width(u) / 2 + grow)) for u in reversed(us)]
    return poly(left + right)


def quadrant(quad: str) -> Sketch:
    sx, sy = P.sign(quad)
    g, big = getattr(P, "ROOT_GAP", 1.0), 220.0
    return rect(min(sx * g, sx * big), min(sy * g, sy * big), max(sx * g, sx * big), max(sy * g, sy * big))


def in_quad(quad: str, xy) -> bool:
    sx, sy = P.sign(quad)
    return sx * xy[0] > 0 and sy * xy[1] > 0


def stack_holes() -> list[tuple[float, float]]:
    h = P.STACK / 2
    return [(sx * h, sy * h) for sx in (1, -1) for sy in (1, -1)]


def arm_bolts() -> list[tuple[float, float]]:
    u_b = getattr(P, "U_BOLT", 36.0)
    return [P.on_arm(q, u_b) for q in P.QUADS]


def clamp_bolts() -> list[tuple[float, float]]:
    return stack_holes() + arm_bolts()


def motor_holes(quad: str) -> list[tuple[float, float]]:
    out = []
    u_m = P.arm_len(quad)
    for size in P.MOTOR_HOLES:
        h = size / 2
        out += [P.on_arm(quad, u_m + a * h, b * h) for a in (1, -1) for b in (1, -1)]
    return out


def motor_slots(quad: str) -> list[Sketch]:
    a, b = (s / 2 for s in P.MOTOR_HOLES)
    u_m = P.arm_len(quad)
    return [
        slot(P.on_arm(quad, u_m + sa * a, sb * a), P.on_arm(quad, u_m + sa * b, sb * b), P.D_M3)
        for sa in (1, -1)
        for sb in (1, -1)
    ]


def standoff(h: float) -> Part:
    return Cylinder(P.STANDOFF_D / 2, h, align=MIN_Z) - Cylinder(1.25, h, align=MIN_Z)


@lru_cache
def plate_outline() -> Sketch:
    out = Sketch() + body_outline()
    for q in P.QUADS:
        out = out + arm_strip(q, 0.0, P.arm_len(q)) + disc(P.MOTORS[q], P.PAD_D)
    return offset(offset(out, 3.0, kind=Kind.ARC), -3.0, kind=Kind.ARC)


@lru_cache
def main_plate() -> Plate:
    face = plate_outline()
    for xy in sorted(set(stack_holes()) | set(P.STANDOFFS)):
        face -= disc(xy, P.D_M3)
    for xy in list(P.VTX_TRAY_HOLES) + list(P.CRADLE_HOLES) + list(P.CAP_HOLES) + list(P.TAIL_HOLES):
        face -= disc(xy, P.D_M2)
    for q in P.QUADS:
        face -= disc(P.MOTORS[q], P.MOTOR_BORE)
        for sl in motor_slots(q):
            face -= sl
    face -= soften(rect(-8.5, -8.5, 8.5, 8.5), 3.0)
    face -= slot((0.0, -49.0), (0.0, -65.0), 10.0)
    face -= slot((0.0, 56.0), (0.0, 64.0), 8.0)
    return Plate("main_plate", face, P.T_PLATE, 0.0)


@lru_cache
def top_deck() -> Plate:
    face = deck_outline()
    for xy in P.STANDOFFS:
        face -= disc(xy, P.D_M3)
    length, w = P.STRAP
    for sx in (1, -1):
        face -= slot(
            (sx * P.STRAP_X, P.STRAP_Y - length / 2 + w / 2),
            (sx * P.STRAP_X, P.STRAP_Y + length / 2 - w / 2),
            w,
        )
    face -= slot((0.0, -34.0), (0.0, 12.0), 10.0)
    return Plate("top_deck", face, P.T_DECK, P.Z_DECK)


@lru_cache
def build() -> dict[str, tuple[Part, str]]:
    out: dict[str, tuple[Part, str]] = {
        "main_plate": (main_plate().placed(), "carbon"),
        "top_deck": (top_deck().placed(), "carbon"),
    }
    for i, (x, y) in enumerate(P.STANDOFFS):
        out[f"standoff_{i}"] = (Pos(x, y, P.T_PLATE) * standoff(P.Z_DECK - P.T_PLATE), "aluminium")
    for name, (part, _m) in out.items():
        part.label = name
    return out


PLATES = {
    "main_plate": main_plate,
    "top_deck": top_deck,
}


def parts() -> dict[str, Part]:
    return {n: p for n, (p, _m) in build().items()}
