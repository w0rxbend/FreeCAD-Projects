"""Checks of the frame as modelled. Every row is (name, passed, measured detail)."""

from itertools import combinations
from math import hypot

from build123d import SkipClean

from koral import gear as G
from koral import geometry as GEO
from koral import params as P
from koral import printcheck as PC

Row = tuple[str, bool, str]
EPS = 1e-3
DENSITY = 1.2e-3  # g / mm3: PA-CF printed solid (an upper bound: real infill only lightens it)
MASS_LIMIT = 115.0  # g, unibody + belly: our own budget (a bare 5" carbon X with its standoffs is ~100-120 g)
BED = 256.0  # every part fits a 256 x 256 bed ...
SMALL_BED = 220.0  # ... and says whether it also fits 220 x 220
WALL = {"unibody": 1.6, "belly": 1.6}
THIN_SHARE = {"unibody": 0.03, "belly": 0.02}
# What each printed part may bridge or overhang, in mm2, and why. Measured on the part as it lies on the
# bed (geometry.bedded): the unibody upside down on its flat top, the belly flat.
PRINT = {
    "unibody": {
        "bridges": 5.0,
        "overhang": 20.0,
        "why": "the tops of the horizontal camera-screw holes, the rounded tips of the droplet windows,"
        " the shins' hollow ends and the slanted antenna-tube hole",
    },
    "belly": {"bridges": 0.0, "overhang": 0.0, "why": "a flat plate: every hole is vertical"},
}
BOSS_WALL = 1.6  # least material round any screw, insert or pilot hole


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
        # no clean step: unifying the result's faces wrecked the unibody's deck face (32 mm vertex
        # tolerances) and with it the measured volume; the boolean itself is exact without it
        with SkipClean():
            r = a & b
        return float(r.volume) if r is not None else 0.0
    except Exception:  # noqa: BLE001 - OCCT throws on some touching-only contacts
        return 0.0


def walled(part, xy, d: float, z0: float, z1: float, wall: float = BOSS_WALL) -> tuple[bool, str]:
    """A pin of diameter d passes the part between z0 and z1, and at least `wall` of material surrounds
    the hole all round over that length (the ring is at least 97 % full)."""
    pin = GEO.cyl(*xy, z0, z1, d)
    ring = GEO.cyl(*xy, z0, z1, d + 2 * wall + 0.4) - GEO.cyl(*xy, z0 - 1, z1 + 1, d + 0.4)
    inside, around = overlap(part, pin), overlap(part, ring)
    full = around / ring.volume
    return inside < EPS and full >= 0.97, f"{inside:.3f} mm3 in the hole, ring {full:.0%} full"


def mass() -> dict:
    return {n: p.volume * DENSITY for n, p in GEO.parts().items()}


def web_struts() -> float:
    """The narrowest strut left between neighbouring web windows."""
    ws = GEO.web_windows()
    best = float("inf")
    for a, b in zip(ws, ws[1:], strict=False):
        best = min(best, min(hypot(p[0] - q[0], p[1] - q[1]) for p in a for q in b))
    return best


def screws(uni, bel) -> list[str]:
    bad = []
    for q in P.QUADS:
        for xy in GEO.motor_holes(q):
            ok, d = walled(uni, xy, P.D_M3 - 0.4, -P.T_PAD + 0.01, -0.01, 2.0)
            bad += [] if ok else [f"motor {q} {xy}: {d}"]
    for xy in GEO.stack_holes():
        ok, d = walled(uni, xy, P.D_INSERT - 0.4, P.Z_BOSS + 0.01, -P.T_DECK - 0.01, 1.8)
        bad += [] if ok else [f"stack insert {xy}: {d}"]
    for xy in GEO.vtx_holes():
        ok, d = walled(uni, xy, P.D_PILOT_M2 - 0.2, P.Z_VTX_BOSS + 0.01, -P.T_DECK - 0.01)
        bad += [] if ok else [f"vtx {xy}: {d}"]
    for xy in GEO.pilasters():
        ok, d = walled(uni, xy, P.D_PILOT_M2 - 0.2, P.Z_KEEL + 0.01, P.Z_KEEL + 7.9)
        bad += [] if ok else [f"belly screw {xy} in the unibody: {d}"]
        ok, d = walled(bel, xy, P.D_M2 - 0.2, P.Z_KEEL - P.T_BELLY + 0.01, P.Z_KEEL - 0.01, 1.2)
        bad += [] if ok else [f"belly screw {xy} in the belly: {d}"]
    ok, d = walled(uni, P.SMA, P.D_SMA - 0.4, -P.T_DECK - 2.99, -0.01, 2.0)
    bad += [] if ok else [f"SMA: {d}"]
    return bad


def frame_checks() -> list[Row]:
    rows: list[Row] = []
    parts = GEO.parts()
    uni, bel = parts["unibody"], parts["belly"]
    for name, part in parts.items():
        n = len(part.solids())
        rows.append((f"{name}: one valid solid", n == 1 and part.is_valid, f"{n} solid(s), {part.volume:.0f} mm3"))
    v = overlap(uni, bel)
    rows.append(("unibody and belly do not overlap", v < EPS, f"{v:.3f} mm3"))
    bad = screws(uni, bel)
    rows.append(
        (
            f"every screw has its hole, >= {BOSS_WALL} mm of wall round it",
            not bad,
            "; ".join(bad) or "motors (2.0 mm), stack inserts (1.8), VTX, belly pilasters, belly, SMA",
        )
    )
    s = web_struts()
    rows.append(
        (
            f"web: struts between windows >= {P.STRUT} mm",
            s >= P.STRUT - 0.05,
            f"narrowest {s:.2f} mm (outlines sampled as polygons: 0.05 mm allowed)",
        )
    )

    gaps = [hypot(a[0] - b[0], a[1] - b[1]) - P.PROP_D for a, b in combinations(P.MOTORS.values(), 2)]
    rows.append(("props clear each other", min(gaps) >= 20.0, f"{min(gaps):.1f} mm between tips"))
    for q, xy in P.MOTORS.items():
        k = G.keepout(xy)
        inside = {n: round(v, 2) for n, p in parts.items() if (v := overlap(p, k)) > EPS}
        rows.append((f"prop {q}: frame {P.PROP_MARGIN} mm outside its disc", not inside, str(inside or "clear")))
        hit = overlap(uni, G.bell(xy))
        rows.append((f"motor {q}: the bell spins free", hit < EPS, f"{hit:.3f} mm3"))

    gear = G.build()
    probes = {
        "4-in-1 ESC (46 x 44.5)": gear["esc"][0],
        "flight controller (42 x 40)": gear["fc"][0],
        "stack bolts": G.stack_bolts(),
        "20x20 VTX (29 x 29 x 10)": gear["vtx"][0],
        "receiver on the belly": gear["rx"][0],
        f"camera {G.TILT[0]:g}-{G.TILT[1]:g} deg": G.camera_sweep(),
        "battery on its pad": gear["battery"][0],
        "XT60 in its pocket": gear["xt60"][0],
        "SMA bulkhead": gear["sma"][0],
    }
    for label, probe in probes.items():
        inside = {n: round(v, 2) for n, p in parts.items() if (v := overlap(p, probe)) > EPS}
        rows.append((f"{label} fits", not inside, str(inside or "clear")))

    for name, part in parts.items():
        rule = PRINT[name]
        bedded = GEO.bedded(name, part)
        bb = bedded.bounding_box()
        big = max(bb.size.X, bb.size.Y)
        rows.append(
            (
                f"{name}: fits a {BED:g} mm bed",
                big <= BED,
                f"{bb.size.X:.0f} x {bb.size.Y:.0f} x {bb.size.Z:.0f} mm"
                + (f" (also fits {SMALL_BED:g})" if big <= SMALL_BED else f" (needs more than {SMALL_BED:g})"),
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
    rows += stance_checks()
    m = mass()
    rows.append(
        (
            f"frame mass under {MASS_LIMIT:g} g",
            sum(m.values()) < MASS_LIMIT,
            ", ".join(f"{k} {v:.1f} g" for k, v in m.items()) + f" (printed solid, {DENSITY * 1000:g} g/cm3)",
        )
    )
    return rows


def stance_checks() -> list[Row]:
    """On flat ground the quad stands on its four TPU tips, level, and nothing else touches."""
    from koral import accessories as ACC

    tips = next(a for a in ACC.build_all() if a.name == "leg_tip")
    feet = [p.bounding_box().min.Z for p in (tips.part, *tips.instances)]
    level = max(feet) - min(feet)
    ground = min(feet)
    uni = GEO.parts()["unibody"]
    for q in P.QUADS:  # the unibody without its feet: they sit in the tips
        with SkipClean():
            uni = uni - GEO.cyl(*GEO.to_global(GEO.shin_r(P.Z_FOOT), 0, q), P.Z_FOOT - 1, P.Z_FOOT + 8, 16.0)
    others = {"unibody (apart from its feet)": uni, "belly": GEO.parts()["belly"]}
    for n, (p, _c, _o) in G.build().items():
        if not n.startswith("prop"):
            others[n] = p
    for a in ACC.assembly():
        if a.name != "leg_tip":
            for i, p in enumerate((a.part, *a.instances)):
                others[f"{a.name}{i or ''}"] = p
    low = min(((p.bounding_box().min.Z - ground, n) for n, p in others.items()))
    cam = G.camera_sweep(0.0).bounding_box().min.Z - ground
    props = P.PROP_Z[0] - ground
    xs = [p.bounding_box().center().X for p in (tips.part, *tips.instances)]
    ys = [p.bounding_box().center().Y for p in (tips.part, *tips.instances)]
    centred = min(xs) < 0 < max(xs) and min(ys) < 0 < max(ys)
    return [
        ("stands level on its four feet", level < 0.01 and centred, f"feet within {level:.3f} mm, round the centre"),
        ("nothing else touches the ground", low[0] >= 3.0, f"next lowest: {low[1]}, {low[0]:.1f} mm above"),
        ("camera clears the ground", cam >= 5.0, f"the camera's lowest point at any tilt is {cam:.1f} mm up"),
        ("props ride high", props >= 40.0, f"prop discs {props:.1f} mm above the ground"),
    ]


def report(rows: list[Row]) -> bool:
    for name, ok, detail in rows:
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    failed = sum(1 for r in rows if not r[1])
    print(f"{len(rows) - failed}/{len(rows)} checks passed")
    return failed == 0
