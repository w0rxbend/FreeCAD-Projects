"""Sculpted 3D case, tail, arm fairings, motor pods, and landing gear for Yastrub 7" (Cinema Pro Studio Shell)."""

from functools import lru_cache
from math import cos, pi, sin  # noqa: F401

from build123d import (
    Axis,
    Compound,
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
)  # noqa: F401

from yastrub import gear as G
from yastrub import geometry as GEO
from yastrub import params as P


def _sec_wire(y: float, half_pts: list[tuple[float, float]]) -> Wire:
    pts = [Vector(x, y, z) for x, z in half_pts]
    pts += [Vector(-x, y, z) for x, z in reversed(half_pts[:-1])]
    return Wire.make_polygon(pts, close=True)


def _section_half(bw: float, z0: float, z1: float, top_frac: float) -> list[tuple[float, float]]:
    h = max(z1 - z0, 2.0)
    return [
        (bw, z0),
        (bw, z0 + 0.45 * h),
        (bw * 0.90, z0 + 0.56 * h),
        (bw * 0.88, z0 + 0.84 * h),
        (max(bw * top_frac, 0.8), z1),
        (0.0, z1),
    ]


TOP_STATIONS = [
    (-88.2, 12.0, P.Z_SPLIT + 16.0, 0.58),
    (-83.0, 19.5, P.Z_SPLIT + 26.0, 0.68),
    (-74.0, 22.8, P.Z_TOP - 1.0, 0.80),
    (-62.0, 23.6, P.Z_TOP, 0.88),
    (-46.0, 27.2, P.Z_TOP, 0.86),
    (-34.0, 36.2, P.Z_TOP, 0.78),
    (34.0, 36.2, P.Z_TOP, 0.78),
    (48.0, 31.2, P.Z_TOP, 0.76),
    (60.0, 27.2, P.Z_TOP - 2.5, 0.70),
    (71.0, 21.0, P.Z_TOP - 9.0, 0.62),
    (78.2, 11.5, P.Z_SPLIT + 16.0, 0.54),
]

BELLY_STATIONS = [
    (-88.0, 11.5, 0.5),
    (-81.0, 20.5, P.Z_BELLY),
    (-64.0, 26.0, P.Z_BELLY),
    (-35.0, 36.0, P.Z_BELLY),
    (35.0, 36.0, P.Z_BELLY),
    (56.0, 27.5, P.Z_BELLY),
    (71.0, 20.0, P.Z_BELLY),
    (78.0, 11.0, 0.5),
]


def _loft_from_stations(stations, z_base: float, inset: float = 0.0, z_drop: float = 0.0) -> Part:
    wires = []
    for y, bw, zt, tf in stations:
        b = max(bw - inset, 2.0)
        z_hi = max(zt - z_drop, z_base + 2.0)
        wires.append(_sec_wire(y, _section_half(b, z_base, z_hi, tf)))
    return Solid.make_loft(wires, ruled=True)


@lru_cache
def carbon_room() -> Part:
    parts = [
        GEO.prism(offset(GEO.body_outline(), P.GAP, kind=Kind.ARC), P.Z_BOTTOM - P.GAP, P.Z_ARM + P.GAP),
        GEO.prism(offset(GEO.clamp_outline(), P.GAP, kind=Kind.ARC), P.Z_CLAMP - P.GAP, P.Z_FLOOR + P.GAP),
        GEO.prism(offset(GEO.deck_outline(), P.GAP, kind=Kind.ARC), P.Z_DECK - P.GAP, P.Z_TOP + 12.0),
    ]
    for q in P.QUADS:
        parts.append(GEO.prism(offset(GEO.arm(q).face, P.GAP, kind=Kind.ARC), P.Z_ARM - P.GAP, P.Z_CLAMP + P.GAP))
    for x, y in P.STACK_STANDOFFS:
        parts.append(GEO.cyl(x, y, P.Z_FLOOR - 0.5, P.Z_DECK + 0.5, P.STANDOFF_D + 2 * P.GAP))
    for x, y in P.REAR_STANDOFFS:
        parts.append(GEO.cyl(x, y, P.Z_ARM - 0.5, P.Z_DECK + 0.5, P.STANDOFF_D + 2 * P.GAP))
    return Compound(children=parts)


def _belly_outer(inset: float = 0.0) -> Part:
    wires = []
    z_top = P.Z_SPLIT - P.GAP
    for y, bw, zb in BELLY_STATIONS:
        b = max(bw - inset, 2.0)
        z_lo = zb + inset
        z_ch = min(z_lo + 3.0, z_top - 1.2)
        x_lo = max(b - 3.0, 1.0)
        half = [(b, z_top), (b, z_ch), (x_lo, z_lo), (0.0, z_lo)]
        pts = [Vector(x, y, z) for x, z in half] + [Vector(-x, y, z) for x, z in reversed(half[:-1])]
        wires.append(Wire.make_polygon(pts, close=True))
    return Solid.make_loft(wires, ruled=True)


@lru_cache
def fuselage_top() -> Part:
    outer = _loft_from_stations(TOP_STATIONS, P.Z_SPLIT)
    inner_st = [(y, bw, zt, tf) for y, bw, zt, tf in TOP_STATIONS if -84.0 <= y <= 74.0]
    inner_st = [(-84.5, 16.0, P.Z_SPLIT + 22.0, 0.60), *inner_st, (74.5, 15.5, P.Z_SPLIT + 21.0, 0.58)]
    cavity = _loft_from_stations(inner_st, P.Z_SPLIT - 1.0, inset=P.WALL, z_drop=P.WALL)
    stack_bay = GEO.box(-24.2, -24.0, P.Z_SPLIT - 1.0, 24.2, 40.0, P.Z_DECK - 0.4)
    tail_bay = GEO.box(-16.0, -78.0, P.Z_SPLIT - 1.0, 16.0, -22.0, P.Z_DECK - 0.4)
    nose_bay = GEO.box(-14.5, 38.0, P.Z_SPLIT - 1.0, 14.5, 64.0, P.Z_DECK - 0.4)
    deck_cut = GEO.prism(offset(GEO.deck_outline(), P.GAP, kind=Kind.ARC), P.Z_DECK - 0.4, P.Z_TOP + 6.0)
    cuts = [cavity, stack_bay, tail_bay, nose_bay, deck_cut, G.eye(), carbon_room()]
    for y in (-14.0, -7.0, 0.0, 7.0, 14.0):
        cuts.append(Pos(0, y, P.Z_FLOOR + 12.0) * GEO.box(-46.0, -1.3, -4.5, 46.0, 1.3, 4.5))
    for y in (-50.0, -56.0, -62.0, -68.0):
        cuts.append(GEO.box(-10.0, y - 1.4, P.Z_DECK - 3.0, 10.0, y + 1.4, P.Z_TOP + 4.0))

    return outer - Compound(children=cuts)


@lru_cache
def belly_tub() -> Part:
    outer = _belly_outer(0.0)
    inner = _belly_outer(P.WALL)
    win = GEO.box(-16.0, -72.0, P.Z_BELLY - 2.0, 16.0, 60.0, P.Z_SPLIT + 0.2)
    return outer - Compound(children=[inner, win, carbon_room()])


@lru_cache
def tail_unit() -> Part:
    """Low-profile architectural cinema tail pod carrying GPS and 35-deg SMA."""
    z0 = P.Z_TOP + 0.35
    gx, gy, _gz = G.GPS
    x, y, z = G.GPS_POS
    pod = Solid.make_loft(
        [
            Wire.make_polygon(
                [Vector(-15.5, -52.8, z0), Vector(15.5, -52.8, z0), Vector(15.5, -84.0, z0), Vector(-15.5, -84.0, z0)],
                close=True,
            ),
            Wire.make_polygon(
                [
                    Vector(-15.2, -53.0, z + 6.5),
                    Vector(15.2, -53.0, z + 6.5),
                    Vector(15.2, -83.8, z + 6.5),
                    Vector(-15.2, -83.8, z + 6.5),
                ],
                close=True,
            ),
        ],
        ruled=True,
    )
    sma_boss = GEO.box(-6.5, -84.0, z + 2.0, 6.5, -75.5, P.SMA_POS[2] + 5.5)
    gps_cut = GEO.box(x - gx / 2 - 0.3, y - gy / 2 - 0.3, z, x + gx / 2 + 0.3, y + gy / 2 + 0.3, z + 20.0)
    sma_bore = G.along(P.SMA_POS, P.sma_dir(), -14.0, 12.0, 6.6)
    return (pod + sma_boss) - Compound(children=[gps_cut, sma_bore])


@lru_cache
def arm_fairing(quad: str) -> Part:
    """Streamlined aerodynamic arm blade fairing with internal wire channel."""
    u0 = 64.0
    u1 = P.arm_len(quad) - 22.8
    z_lo = P.Z_ARM + 0.4
    z_hi = P.Z_CLAMP + 8.0

    def _w(u: float, hw: float, z0: float, z1: float, top_f: float = 0.56) -> Wire:
        zm = z0 + 0.58 * (z1 - z0)
        pts = [(hw, z0), (hw, zm), (hw * top_f, z1), (-hw * top_f, z1), (-hw, zm), (-hw, z0)]
        return Wire.make_polygon([Vector(*P.on_arm(quad, u, v), z) for v, z in pts], close=True)

    outer = Solid.make_loft(
        [
            _w(u0, P.arm_width(u0) / 2 + P.GAP + 2.0, z_lo, z_hi),
            _w(u1, P.arm_width(u1) / 2 + P.GAP + 2.0, z_lo, z_hi - 1.4),
        ],
        ruled=True,
    )
    slot = Solid.make_loft(
        [
            _w(u0 - 2.0, P.arm_width(u0) / 2 + P.GAP, z_lo - 1.0, P.Z_CLAMP + 3.6, 0.85),
            _w(u1 + 2.0, P.arm_width(u1) / 2 + P.GAP, z_lo - 1.0, P.Z_CLAMP + 3.6, 0.85),
        ],
        ruled=True,
    )
    return outer - Compound(children=[slot, carbon_room()])


@lru_cache
def motor_pod(quad: str) -> Part:
    """Protective TPU motor bumper collar wrapping the 38 mm carbon motor pad."""
    mx, my = P.MOTORS[quad]
    r_pad = P.PAD_D / 2 + P.GAP
    r_out = r_pad + 2.2
    r_in = P.MOTOR_D / 2 + 0.9
    z0 = P.Z_ARM
    z_top = P.Z_CLAMP + 8.2
    prof = [
        (r_pad, z0),
        (r_out, z0),
        (r_out, z_top - 1.5),
        (r_out - 1.5, z_top),
        (r_in, z_top),
        (r_in, P.Z_CLAMP + P.GAP),
        (r_pad, P.Z_CLAMP + P.GAP),
    ]
    cup = Pos(mx, my, 0) * revolve(Plane.XZ * Polygon(*prof, align=None), Axis.Z)
    u_m = P.arm_len(quad)
    arm_cut = GEO.prism(GEO.arm_strip(quad, u_m - 30.0, u_m - 8.0, grow=P.GAP + 0.4), z0 - 1.0, z_top + 1.0)
    return cup - Compound(children=[arm_cut, carbon_room()])


@lru_cache
def landing_leg(quad: str) -> Part:
    """Wide arched landing ski/sled runner aligned with flight axis +Y."""
    mx, my = P.MOTORS[quad]
    z0 = P.Z_GROUND
    z1 = P.Z_ARM - 0.35
    yz = [
        (-24.0, z0 + 4.0),
        (-17.0, z0),
        (17.0, z0),
        (24.0, z0 + 4.0),
        (17.0, z0 + 7.0),
        (14.0, z1),
        (-14.0, z1),
        (-17.0, z0 + 7.0),
    ]
    ski = extrude(Plane(origin=(mx - 9.5, my, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * GEO.poly(yz), amount=19.0)
    arch = extrude(
        Plane(origin=(mx - 12.0, my, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        * GEO.poly([(-10.0, z0 + 5.8), (10.0, z0 + 5.8), (6.5, z1 - 4.5), (-6.5, z1 - 4.5)]),
        amount=24.0,
    )
    pocket = GEO.cyl(mx, my, z1 - 2.6, z1 + 1.0, 23.0)
    return ski - Compound(children=[arch, pocket, carbon_room()])


@lru_cache
def action_shoe() -> Part:
    """Cinema action-camera / GoPro mounting shoe on the forward nose crown ahead of the battery."""
    gx, gy, _gz = G.GOPRO
    x, y, z = G.GOPRO_POS
    z0 = P.Z_TOP + 0.35
    base = GEO.box(-17.0, 38.5, z0, 17.0, 56.0, z + 1.2)
    for sx in (1, -1):
        x0, x1 = sorted((sx * 13.0, sx * 17.0))
        base = base + GEO.box(x0, 41.0, z0, x1, 53.0, z + 10.0)
    cut = GEO.box(x - gx / 2 - 0.3, y - gy / 2 - 0.3, z, x + gx / 2 + 0.3, y + gy / 2 + 0.3, z + 35.0)
    return base - cut


@lru_cache
def side_accent(right: bool = True) -> Part:
    sx = 1 if right else -1
    x0, x1 = sorted((sx * 36.6, sx * 39.6))
    return GEO.box(x0, -24.0, P.Z_SPLIT + 5.0, x1, 24.0, P.Z_SPLIT + 9.0) - _loft_from_stations(
        TOP_STATIONS, P.Z_SPLIT, inset=-0.35
    )
