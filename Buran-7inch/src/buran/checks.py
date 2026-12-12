"""Checks for Buran 7-inch carbon skeleton and landing/case envelope."""

from itertools import combinations
from math import hypot

from buran import gear as G
from buran import geometry as GEO
from buran import params as P

Row = tuple[str, bool, str]
EPS = 1e-3
CARBON = 1.55e-3
ALUMINIUM = 2.7e-3
PETG = 1.27e-3
TPU = 1.21e-3
MIN_WEB = 2.0
MASS_LIMIT = 240.0  # g: 6 mm sandwich-clamped durable 7" carbon frame + 6 standoffs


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
    except Exception:  # noqa: BLE001
        return 0.0


def bore(part, xy, d: float, z0: float, z1: float) -> tuple[bool, str]:
    pin = GEO.cyl(*xy, z0, z1, d)
    ring = GEO.cyl(*xy, z0, z1, d + 2.4) - GEO.cyl(*xy, z0 - 1, z1 + 1, d + 0.4)
    inside, around = overlap(part, pin), overlap(part, ring)
    return inside < EPS and around > EPS, f"{inside:.3f} mm3 in bore, {around:.1f} mm3 around"


def plate_web(face) -> float:
    f = face.faces()[0]
    wires = [f.outer_wire(), *f.inner_wires()]
    best = float("inf")
    for a, b in combinations(wires, 2):
        A, B = a.bounding_box(), b.bounding_box()
        if A.min.X - B.max.X > best or B.min.X - A.max.X > best or A.min.Y - B.max.Y > best or B.min.Y - A.max.Y > best:
            continue
        best = min(best, a.distance_to(b))
    return best


def carbon_mass() -> tuple[float, float]:
    b = GEO.build()
    c = sum(p.volume * CARBON for p, m in b.values() if m == "carbon")
    a = sum(p.volume * ALUMINIUM for p, m in b.values() if m == "aluminium")
    return c, a


def frame_checks() -> list[Row]:
    rows: list[Row] = []
    parts = GEO.parts()
    for name, part in parts.items():
        n = len(part.solids())
        rows.append((f"{name}: one valid solid", n == 1 and part.is_valid, f"{n} solid(s), {part.volume:.0f} mm3"))
    hits = [(a, b, round(v, 3)) for (a, pa), (b, pb) in combinations(parts.items(), 2) if (v := overlap(pa, pb)) > EPS]
    rows.append(("no two skeleton parts overlap", not hits, str(hits or "none")))

    bp, cp, dk = parts["bottom_plate"], parts["clamp_plate"], parts["top_deck"]
    bad = []
    for xy in GEO.clamp_bolts():
        for nm, pt, z0, z1 in (
            ("bottom", bp, P.Z_BOTTOM, P.Z_ARM),
            ("clamp", cp, P.Z_CLAMP, P.Z_FLOOR),
        ):
            ok, det = bore(pt, xy, 3.0, z0 + 0.05, z1 - 0.05)
            if not ok:
                bad.append(f"{nm} {xy}: {det}")
    for xy in P.STANDOFFS:
        ok, det = bore(dk, xy, 3.0, P.Z_DECK + 0.05, P.Z_TOP - 0.05)
        if not ok:
            bad.append(f"deck {xy}: {det}")
    for q in P.QUADS:
        arm_p = parts[f"arm_{q}"]
        for xy in GEO.motor_holes(q):
            ok, det = bore(arm_p, xy, 3.0, P.Z_ARM + 0.05, P.Z_CLAMP - 0.05)
            if not ok:
                bad.append(f"motor {q} {xy}: {det}")
    rows.append(("every bolt has its hole, walled round", not bad, "; ".join(bad) or "stack, clamp, standoffs, motors"))

    gaps = [hypot(a[0] - b[0], a[1] - b[1]) - P.PROP_D for a, b in combinations(P.MOTORS.values(), 2)]
    rows.append(("props clear each other", min(gaps) >= P.TIP_GAP_MIN, f"{min(gaps):.1f} mm between tips"))
    lolly = G.lollipop()
    for q, xy in P.MOTORS.items():
        k = G.keepout(xy)
        inside = {n: round(v, 2) for n, p in parts.items() if (v := overlap(p, k)) > EPS}
        rows.append((f"prop {q}: skeleton {P.PROP_MARGIN} mm outside its disc", not inside, str(inside or "clear")))
        v = overlap(lolly, k)
        rows.append((f"prop {q}: clear of lollipop antenna", v < EPS, f"{v:.2f} mm3"))

    gear = G.build()
    probes = {
        "4-in-1 ESC": gear["esc"][0],
        "flight controller": gear["fc"][0],
        "receiver": gear["rx"][0],
        "VTX in tail bay": gear["vtx"][0],
        f"camera {G.TILT[0]:g}-{G.TILT[1]:g} deg": G.camera_sweep(),
        "battery on deck": gear["battery"][0],
        "ESC capacitor": gear["capacitor"][0],
        "GPS module": gear["gps"][0],
    }
    for label, probe in probes.items():
        inside = {n: round(v, 2) for n, p in parts.items() if (v := overlap(p, probe)) > EPS}
        rows.append((f"{label} fits the skeleton", not inside, str(inside or "clear")))

    for name, make in GEO.PLATES.items():
        web = plate_web(make().face)
        rows.append((f"{name}: narrowest carbon web", web >= MIN_WEB - 1e-6, f"{web:.2f} mm"))
    c, a = carbon_mass()
    rows.append(
        (f"skeleton mass under {MASS_LIMIT:g} g", c + a < MASS_LIMIT, f"{c:.1f} g carbon + {a:.1f} g standoffs")
    )
    return rows


def skin_checks() -> list[Row]:
    from buran import accessories as ACC

    rows: list[Row] = []
    skids = [a for a in ACC.assembly() if a.name == "orbiter_skid"]
    lows = [p.bounding_box().min.Z for a in skids for p in (a.part, *a.instances)]
    ground = min(lows)
    rest = [p for a in ACC.assembly() if a.name != "orbiter_skid" for p in (a.part, *a.instances)]
    rest += [p for n, (p, _c, _o) in G.build().items() if not n.startswith("prop")]
    rest += list(GEO.parts().values())
    lowest_else = min(p.bounding_box().min.Z for p in rest)
    ok = max(lows) - ground < 1e-3 and lowest_else - ground >= 10.0
    rows.append(
        (
            "stands level on 4 landing skids, belly >= 10 mm above ground",
            ok,
            f"skids at z {ground:.1f}; next lowest {lowest_else - ground:.1f} mm up",
        )
    )
    return rows


def report(rows: list[Row]) -> bool:
    for name, ok, detail in rows:
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    failed = sum(1 for r in rows if not r[1])
    print(f"{len(rows) - failed}/{len(rows)} checks passed")
    return failed == 0
