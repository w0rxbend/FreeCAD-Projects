"""Checks of the frame as modelled. Every row is (name, passed, measured detail)."""

from itertools import combinations
from math import hypot

from lebid import gear as G
from lebid import geometry as GEO
from lebid import params as P
from lebid import printcheck as PC

Row = tuple[str, bool, str]
EPS = 1e-3
DENSITY = 1.2e-3  # g / mm3: PA-CF printed solid (an upper bound: real infill only lightens it)
MASS_LIMIT = 75.0  # g, unibody + canopy
BED = 180.0  # the smallest common bed (Bambu A1 mini): everything fits it
WALL = {"unibody": 1.2, "canopy": 1.0}
# the ray test samples the surface at random; on the canopy its hits under 1 mm sit on the edges of the
# eye and the gills, so the canopy gets a looser share and a second, exact test: wall_slices()
THIN_SHARE = {"unibody": 0.02, "canopy": 0.05}
SLICES = [(y, z) for y in (-40.0, -30.0, -20.0, 20.0, 30.0) for z in (11.0, 14.0, 18.0, 24.0)] + [
    (0.0, 11.0),
    (0.0, 25.0),
]
# What each printed part may bridge or overhang, in mm2, and why. Both print standing on Z = their bottom.
PRINT = {
    "unibody": {"bed": 0.0, "bridges": 3.0, "overhang": 5.0, "why": "the tops of the horizontal camera pivot holes"},
    "canopy": {
        "bed": P.Z_RIM,
        "bridges": 1600.0,
        "overhang": 150.0,
        "why": "the flat terraced ceilings inside (widest bridge: below); the tops of the eye, gills and slots",
    },
}


def overlap(a, b) -> float:
    A, B = a.bounding_box(), b.bounding_box()
    if (
        A.max.X < B.min.X
        or B.max.X < A.min.X
        or A.max.Y < B.min.Y
        or B.max.Y < A.min.Y
        or A.max.Z < B.min.Z
        or B.max.Z < A.min.Z
    ):
        return 0.0
    try:
        r = a & b
        return float(r.volume) if r is not None else 0.0
    except Exception:  # noqa: BLE001 - OCCT throws on some touching-only contacts
        return 0.0


def bore(part, xy, d: float, z0: float, z1: float) -> tuple[bool, str]:
    """A pin of diameter d passes the part between z0 and z1, and the part is there round it."""
    pin = GEO.cyl(*xy, z0, z1, d)
    ring = GEO.cyl(*xy, z0, z1, d + 2.4) - GEO.cyl(*xy, z0 - 1, z1 + 1, d + 0.4)
    inside, around = overlap(part, pin), overlap(part, ring)
    return inside < EPS and around > EPS, f"{inside:.3f} mm3 in the bore, {around:.1f} mm3 round it"


def bridge_width() -> float:
    """Widest flat ceiling inside the canopy: at each station, the terrace that is its ceiling there."""
    best = 0.0
    for y in GEO.stations(*GEO.CAVITY_Y, 60):
        best = max(best, 2 * GEO.inner_profile(y, GEO.ceiling_at(y))[-2][0])
    return best


def wall_slices() -> float:
    """The canopy's side walls, cut by lines across it at SLICES: the thinnest piece of wall met."""
    from build123d import Box, Pos

    can = GEO.parts()["canopy"]
    best = float("inf")
    for y, z in SLICES:
        hit = can & (Pos(0, y, z) * Box(80, 0.01, 0.01))
        for sol in hit.solids() if hit is not None else []:
            best = min(best, sol.bounding_box().size.X)
    return best


def mass() -> dict:
    return {n: p.volume * DENSITY for n, p in GEO.parts().items()}


def frame_checks() -> list[Row]:
    rows: list[Row] = []
    parts = GEO.parts()
    uni, can = parts["unibody"], parts["canopy"]
    for name, part in parts.items():
        n = len(part.solids())
        rows.append((f"{name}: one valid solid", n == 1 and part.is_valid, f"{n} solid(s), {part.volume:.0f} mm3"))
    v = overlap(uni, can)
    rows.append(("unibody and canopy do not overlap", v < EPS, f"{v:.3f} mm3"))

    bad = []
    for q in P.QUADS:
        for xy in GEO.motor_holes(q):
            ok, d = bore(uni, xy, 2.0, 0.01, P.Z_PAD - 0.01)
            bad += [] if ok else [f"motor {q} {xy}: {d}"]
    for xy in GEO.stack_holes():
        ok, d = bore(uni, xy, 2.0, 0.01, P.T_FLOOR + P.BOSS_H - 0.01)
        bad += [] if ok else [f"stack {xy}: {d}"]
    for xy in P.POSTS:
        ok, d = bore(uni, xy, 2.0, 0.01, P.Z_RIM - 0.01)
        bad += [] if ok else [f"post {xy} in unibody: {d}"]
        ok, d = bore(can, xy, 1.6, P.Z_RIM + 0.01, P.Z_RIM + 8.0)
        bad += [] if ok else [f"post {xy} in canopy: {d}"]
    rows.append(("every screw has its hole, walled round", not bad, "; ".join(bad) or "motors, stack, canopy posts"))

    gaps = [hypot(a[0] - b[0], a[1] - b[1]) - P.PROP_D for a, b in combinations(P.MOTORS.values(), 2)]
    rows.append(("props clear each other", min(gaps) >= P.TIP_GAP_MIN, f"{min(gaps):.1f} mm between tips"))
    channel = min(abs(m[0]) for m in P.MOTORS.values()) - P.PROP_KEEPOUT
    rows.append(
        ("nose channel clear of every prop disc", channel >= P.NOSE_HALF - 1e-6, f"|x| < {channel:.1f} mm at any y")
    )
    for q, xy in P.MOTORS.items():
        k = G.keepout(xy)
        inside = {n: round(v, 2) for n, p in parts.items() if (v := overlap(p, k)) > EPS}
        rows.append((f"prop {q}: frame stays {P.PROP_MARGIN} mm outside its disc", not inside, str(inside or "clear")))
        hit = overlap(uni, G.bell(xy))
        rows.append((f"motor {q}: the bell spins free of the collar", hit < EPS, f"{hit:.3f} mm3"))

    gear = G.build()
    probes = {
        "4-in-1 ESC": gear["esc"][0],
        "flight controller": gear["fc"][0],
        "VTX on top of the stack": gear["vtx"][0],
        "receiver in the tail": gear["rx"][0],
        f"camera {G.TILT[0]:g}-{G.TILT[1]:g} deg": G.camera_sweep(),
        "battery under the floor": gear["battery"][0],
    }
    for label, probe in probes.items():
        inside = {n: round(v, 2) for n, p in parts.items() if (v := overlap(p, probe)) > EPS}
        rows.append((f"{label} fits", not inside, str(inside or "clear")))

    for name, part in parts.items():
        rule = PRINT[name]
        bedded = part.translate((0, 0, -rule["bed"]))
        bb = bedded.bounding_box()
        rows.append(
            (
                f"{name}: fits a {BED:g} mm bed",
                max(bb.size.X, bb.size.Y) <= BED,
                f"{bb.size.X:.0f} x {bb.size.Y:.0f} x {bb.size.Z:.0f} mm",
            )
        )
        br, ov = PC.down_faces(bedded)
        rows.append(
            (
                f"{name}: prints without support",
                br <= rule["bridges"] and ov <= rule["overhang"],
                f"{br:.0f} mm2 bridged (allowed {rule['bridges']:g}), {ov:.0f} mm2 overhanging"
                f" (allowed {rule['overhang']:g}): {rule['why']}",
            )
        )
        share = PC.thinnest(part, WALL[name])
        rows.append(
            (
                f"{name}: no walls under {WALL[name]} mm",
                share <= THIN_SHARE[name],
                f"{share:.1%} of the surface (allowed {THIN_SHARE[name]:.0%})",
            )
        )
    wall = wall_slices()
    rows.append(
        (f"canopy: side walls at least {P.T_CANOPY - 0.2:.1f} mm", wall >= P.T_CANOPY - 0.2, f"thinnest {wall:.2f} mm")
    )
    w = bridge_width()
    rows.append(("canopy: widest bridge under 25 mm", w <= 25.0, f"{w:.1f} mm"))

    m = mass()
    rows.append(
        (
            f"frame mass under {MASS_LIMIT:g} g",
            sum(m.values()) < MASS_LIMIT,
            ", ".join(f"{k} {v:.1f} g" for k, v in m.items()) + f" (printed solid, {DENSITY * 1000:g} g/cm3)",
        )
    )
    return rows


def report(rows: list[Row]) -> bool:
    for name, ok, detail in rows:
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    failed = sum(1 for r in rows if not r[1])
    print(f"{len(rows) - failed}/{len(rows)} checks passed")
    return failed == 0
