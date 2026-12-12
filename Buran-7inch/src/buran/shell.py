"""Sculpted aerospace orbiter case, dorsal fin, arm fairings, motor pods, and landing skids for Buran 7-inch."""

from functools import lru_cache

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
)

from buran import gear as G
from buran import geometry as GEO
from buran import params as P


def _sec_wire(y: float, half_pts: list[tuple[float, float]]) -> Wire:
    """Closed symmetric XZ wire at station y from right-half points (bottom-to-top, ending at x=0)."""
    pts = [Vector(x, y, z) for x, z in half_pts]
    pts += [Vector(-x, y, z) for x, z in reversed(half_pts[:-1])]
    return Wire.make_polygon(pts, close=True)


def _orbiter_half(bw: float, z0: float, z1: float, top_frac: float = 0.66) -> list[tuple[float, float]]:
    """Chamfered spacecraft cross-section: vertical waist skirt, drafted lower flank, shoulder bevel, flat crown."""
    h = max(z1 - z0, 2.0)
    z_sk = z0 + min(4.5, 0.22 * h)
    z_sh = z0 + 0.66 * h
    x_sh = max(bw * 0.88, 1.5)
    x_top = max(bw * top_frac, 0.8)
    return [
        (bw, z0),
        (bw, z_sk),
        (x_sh, z_sh),
        (x_top, z1),
        (0.0, z1),
    ]


# Stations for the orbiter upper fuselage: (y, half_width, z_top, top_frac)
# Widest amidships (36.5 mm half-width clears 34 mm plates + gap + wall), tapering cleanly to nose & tail.
TOP_STATIONS = [
    (-88.2, 12.0, 20.0, 0.55),
    (-83.0, 19.5, 31.0, 0.65),
    (-74.0, 23.0, 39.5, 0.78),
    (-62.0, 24.2, P.Z_TOP, 0.88),
    (-46.0, 27.5, P.Z_TOP, 0.86),
    (-34.0, 36.5, P.Z_TOP, 0.78),
    (34.0, 36.5, P.Z_TOP, 0.78),
    (48.0, 31.5, P.Z_TOP, 0.75),
    (60.0, 27.5, 37.5, 0.68),
    (71.0, 21.0, 31.0, 0.60),
    (78.2, 11.5, 20.0, 0.52),
]

# Stations for the obsidian thermal belly tub: (y, half_width, z_bottom)
BELLY_STATIONS = [
    (-88.0, 11.5, 0.5),
    (-81.0, 20.5, P.Z_BELLY),
    (-64.0, 26.5, P.Z_BELLY),
    (-35.0, 36.3, P.Z_BELLY),
    (35.0, 36.3, P.Z_BELLY),
    (56.0, 28.0, P.Z_BELLY),
    (71.0, 20.0, P.Z_BELLY),
    (78.0, 11.0, 0.5),
]


def _loft_from_stations(stations, z_base: float, inset: float = 0.0, z_drop: float = 0.0) -> Part:
    wires = []
    for y, bw, zt, tf in stations:
        b = max(bw - inset, 2.0)
        z_hi = max(zt - z_drop, z_base + 2.0)
        wires.append(_sec_wire(y, _orbiter_half(b, z_base, z_hi, tf)))
    return Solid.make_loft(wires, ruled=True)


@lru_cache
def carbon_room() -> Part:
    """Every carbon plate & standoff enlarged by GAP so no printed case intersects carbon."""
    parts = [
        GEO.prism(offset(GEO.body_outline(), P.GAP, kind=Kind.ARC), P.Z_BOTTOM - P.GAP, P.Z_ARM + P.GAP),
        GEO.prism(offset(GEO.clamp_outline(), P.GAP, kind=Kind.ARC), P.Z_CLAMP - P.GAP, P.Z_FLOOR + P.GAP),
        GEO.prism(offset(GEO.deck_outline(), P.GAP, kind=Kind.ARC), P.Z_DECK - P.GAP, P.Z_TOP + 12.0),
    ]
    for q in P.QUADS:
        arm_face = GEO.arm(q).face
        parts.append(GEO.prism(offset(arm_face, P.GAP, kind=Kind.ARC), P.Z_ARM - P.GAP, P.Z_CLAMP + P.GAP))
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
        z_ch = min(z_lo + 3.2, z_top - 1.5)
        x_lo = max(b - 3.2, 1.0)
        half = [(b, z_top), (b, z_ch), (x_lo, z_lo), (0.0, z_lo)]
        pts = [Vector(x, y, z) for x, z in half] + [Vector(-x, y, z) for x, z in reversed(half[:-1])]
        wires.append(Wire.make_polygon(pts, close=True))
    return Solid.make_loft(wires, ruled=True)


@lru_cache
def fuselage_top() -> Part:
    """Arctic-white faceted aerospace orbiter upper shell, sitting cleanly on Z_SPLIT."""
    outer = _loft_from_stations(TOP_STATIONS, P.Z_SPLIT)
    inner_st = [(y, bw, zt, tf) for y, bw, zt, tf in TOP_STATIONS if -84.0 <= y <= 74.0]
    inner_st = [(-84.5, 16.0, 26.0, 0.58), *inner_st, (74.5, 15.5, 25.5, 0.56)]
    cavity = _loft_from_stations(inner_st, P.Z_SPLIT - 1.0, inset=P.WALL, z_drop=P.WALL)
    # stepped central bay clearing ESC/FC stack, tail VTX, and nose camera while keeping continuous side walls
    stack_bay = GEO.box(-24.2, -24.0, P.Z_SPLIT - 1.0, 24.2, 40.0, P.Z_DECK - 0.4)
    tail_bay = GEO.box(-16.0, -78.0, P.Z_SPLIT - 1.0, 16.0, -22.0, P.Z_DECK - 0.4)
    nose_bay = GEO.box(-14.5, 38.0, P.Z_SPLIT - 1.0, 14.5, 64.0, P.Z_DECK - 0.4)
    # deck window so the carbon top deck drops in flush
    deck_cut = GEO.prism(offset(GEO.deck_outline(), P.GAP, kind=Kind.ARC), P.Z_DECK - 0.4, P.Z_TOP + 6.0)
    # side cooling louvers along the ESC/FC waist
    cuts = [cavity, stack_bay, tail_bay, nose_bay, deck_cut, G.eye(), carbon_room()]
    for y in (-14.0, -7.0, 0.0, 7.0, 14.0):
        cuts.append(Pos(0, y, 22.0) * GEO.box(-45.0, -1.3, -4.5, 45.0, 1.3, 4.5))
    # VTX top cooling slots in the tail
    for y in (-50.0, -56.0, -62.0, -68.0):
        cuts.append(GEO.box(-10.0, y - 1.4, P.Z_DECK - 3.0, 10.0, y + 1.4, P.Z_TOP + 4.0))
    # side stripe relief grooves so vermilion thermal stripes sit flush without clash
    for sx in (1, -1):
        x0, x1 = sorted((sx * 33.5, sx * 40.0))
        cuts.append(GEO.box(x0, -28.0, P.Z_SPLIT + 4.0, x1, 28.0, P.Z_SPLIT + 9.2))
    return outer - Compound(children=cuts)


@lru_cache
def thermal_belly() -> Part:
    """Obsidian beveled lower heat-shield tub wrapping the bottom carbon plate."""
    outer = _belly_outer(0.0)
    inner = _belly_outer(P.WALL)
    # central screw access window + VTX under-fan intake vent
    win = GEO.box(-16.0, -72.0, P.Z_BELLY - 2.0, 16.0, 60.0, P.Z_ARM + 0.2)
    return outer - Compound(children=[inner, win, carbon_room()])


@lru_cache
def thermal_stripe(right: bool = True) -> Part:
    """Vermilion aerospace accent strake seated in the fuselage waist flank."""
    sx = 1 if right else -1
    x_in = 34.5
    x_out = 38.0
    # sleek swept parallelogram bar along Y = -27..+27
    pts = [
        (x_in, -26.8),
        (x_out, -23.0),
        (x_out, 23.0),
        (x_in, 26.8),
    ]
    face = GEO.poly([(sx * x, y) for x, y in pts])
    return GEO.prism(face, P.Z_SPLIT + 4.4, P.Z_SPLIT + 8.8)


@lru_cache
def dorsal_fin() -> Part:
    """Swept orbiter tail dorsal fin rising behind the battery deck: carries GPS, SMA bulkhead & dual RX tubes."""
    z0 = P.Z_TOP + 0.35
    # sculpted vertical fin tapering back & up from behind battery (-54) to tail (-85)
    # bottom base widens to 28 mm to seat cleanly on tail deck/shell; upper crest carries GPS + SMA
    st = [
        # (z, y_front, y_back, half_w)
        (z0, -54.0, -84.0, 13.5),
        (z0 + 7.0, -55.0, -84.5, 14.5),
        (48.0, -55.5, -83.5, 14.5),
        (56.0, -58.0, -83.0, 14.0),
        (60.5, -75.0, -83.0, 7.5),
    ]
    # build two clean joined blocks: lower GPS saddle + swept rear SMA fin
    base = Solid.make_loft(
        [
            Wire.make_polygon(
                [
                    Vector(-hw, yf, z),
                    Vector(hw, yf, z),
                    Vector(hw, yb, z),
                    Vector(-hw, yb, z),
                ],
                close=True,
            )
            for z, yf, yb, hw in st[:4]
        ],
        ruled=True,
    )
    tail_crest = Solid.make_loft(
        [
            Wire.make_polygon(
                [
                    Vector(-8.0, -76.0, 54.0),
                    Vector(8.0, -76.0, 54.0),
                    Vector(8.0, -83.0, 54.0),
                    Vector(-8.0, -83.0, 54.0),
                ],
                close=True,
            ),
            Wire.make_polygon(
                [
                    Vector(-5.5, -78.5, 62.0),
                    Vector(5.5, -78.5, 62.0),
                    Vector(5.5, -83.0, 62.0),
                    Vector(-5.5, -83.0, 62.0),
                ],
                close=True,
            ),
        ],
        ruled=True,
    )
    fin = base + tail_crest
    # GPS pocket on top (holds GPS 25x25x8 at Y=-68, Z=48..56)
    gx, gy, _gz = G.GPS
    x, y, z = G.GPS_POS
    gps_cut = GEO.box(x - gx / 2 - 0.3, y - gy / 2 - 0.3, z, x + gx / 2 + 0.3, y + gy / 2 + 0.3, z + 20.0)
    # SMA bulkhead bore at SMA_POS along sma_dir
    d = P.sma_dir()
    sma_bore = G.along(P.SMA_POS, d, -14.0, 12.0, 6.6)
    # dual RX antenna wire channels angled outward and backward at 40 deg
    rx_cuts = []
    for sx in (1, -1):
        p0 = (sx * 9.0, -79.0, 46.0)
        dv = (sx * 0.55, -0.55, 0.63)
        rx_cuts.append(G.along(p0, dv, -6.0, 18.0, 3.6))
    return fin - Compound(children=[gps_cut, sma_bore, *rx_cuts])


@lru_cache
def arm_fairing(quad: str) -> Part:
    """Aerodynamic upper arm shroud with internal motor-wire tunnel, clipping over each 6 mm arm."""
    u0 = 62.5
    u1 = P.U_MOTOR - 22.8
    z_lo = P.Z_ARM + 0.4
    z_hi = P.Z_CLAMP + 8.5

    def _u_wire(u: float, hw: float, z0: float, z1: float, flat_frac: float = 0.55) -> Wire:
        zm = z0 + 0.58 * (z1 - z0)
        pts = [
            (hw, z0),
            (hw, zm),
            (hw * flat_frac, z1),
            (-hw * flat_frac, z1),
            (-hw, zm),
            (-hw, z0),
        ]
        return Wire.make_polygon([Vector(*P.on_arm(quad, u, v), z) for v, z in pts], close=True)

    outer = Solid.make_loft(
        [
            _u_wire(u0, P.arm_width(u0) / 2 + P.GAP + 2.0, z_lo, z_hi),
            _u_wire(u1, P.arm_width(u1) / 2 + P.GAP + 2.0, z_lo, z_hi - 1.5),
        ],
        ruled=True,
    )
    # internal wire channel above the arm (3.6 mm tall) + arm clearance pocket
    wire_slot = Solid.make_loft(
        [
            _u_wire(u0 - 2.0, P.arm_width(u0) / 2 + P.GAP, z_lo - 1.0, P.Z_CLAMP + 3.8, 0.85),
            _u_wire(u1 + 2.0, P.arm_width(u1) / 2 + P.GAP, z_lo - 1.0, P.Z_CLAMP + 3.8, 0.85),
        ],
        ruled=True,
    )
    return outer - Compound(children=[wire_slot, carbon_room()])


@lru_cache
def motor_pod(quad: str) -> Part:
    """Obsidian TPU protective motor cup & outer bash guard wrapping the 38 mm carbon pad."""
    mx, my = P.MOTORS[quad]
    r_pad = P.PAD_D / 2 + P.GAP
    r_out = r_pad + 2.4
    r_in = P.MOTOR_D / 2 + 0.9
    z0 = P.Z_ARM
    z_top = P.Z_CLAMP + 8.5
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
    # notch on the inboard side so arm & motor wires enter cleanly
    arm_cut = GEO.prism(GEO.arm_strip(quad, P.U_MOTOR - 30.0, P.U_MOTOR - 8.0, grow=P.GAP + 0.4), z0 - 1.0, z_top + 1.0)
    return cup - Compound(children=[arm_cut, carbon_room()])


@lru_cache
def orbiter_skid(quad: str) -> Part:
    """Aerospace ski-runner landing foot under each motor pod (aligned along +Y flight axis)."""
    mx, my = P.MOTORS[quad]
    z0 = P.Z_GROUND  # -18.0
    z1 = P.Z_ARM - 0.35  # 2.15 (0.35 mm below arm underside)
    # sculpted tapered pylon + upturned ski sole along Y
    # cross-section in YZ plane extruded along X (width 18 mm)
    yz = [
        (-22.0, z0 + 3.5),
        (-16.0, z0),
        (16.0, z0),
        (22.0, z0 + 3.5),
        (16.0, z0 + 6.5),
        (13.5, z1),
        (-13.5, z1),
        (-16.0, z0 + 6.5),
    ]
    ski = extrude(
        Plane(origin=(mx - 9.5, my, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * GEO.poly(yz),
        amount=19.0,
    )
    # central weight-relief arch through the pylon (printed flat on its side X-face -> zero supports!)
    arch = extrude(
        Plane(origin=(mx - 12.0, my, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        * GEO.poly([(-9.0, z0 + 5.5), (9.0, z0 + 5.5), (6.0, z1 - 4.5), (-6.0, z1 - 4.5)]),
        amount=24.0,
    )
    # top circular screw-head relief pocket under the motor screws
    pocket = GEO.cyl(mx, my, z1 - 2.6, z1 + 1.0, 23.0)
    return ski - Compound(children=[arch, pocket, carbon_room()])
