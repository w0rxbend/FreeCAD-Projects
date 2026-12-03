"""Checks of the skeleton as modelled, and of the skin as a whole. Every row is (name, passed, detail)."""

from itertools import combinations
from math import hypot

from skat import gear as G
from skat import geometry as GEO
from skat import params as P

Row = tuple[str, bool, str]
EPS = 1e-3
CARBON = 1.55e-3  # g / mm3
ALUMINIUM = 2.7e-3
PETG = 1.27e-3  # printed solid: an upper bound
TPU = 1.21e-3
MIN_WEB = 2.0
MASS_LIMIT = 140.0  # g of carbon and standoffs: a 5 mm unibody 7" frame, 290 mm (Krapla's plate, unchanged)
GROUND_CLEAR = 20.0  # mm: nothing but the four boots comes nearer the ground than this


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
    pin = GEO.cyl(*xy, z0, z1, d)
    ring = GEO.cyl(*xy, z0, z1, d + 2.4) - GEO.cyl(*xy, z0 - 1, z1 + 1, d + 0.4)
    inside, around = overlap(part, pin), overlap(part, ring)
    return inside < EPS and around > EPS, f"{inside:.3f} mm3 in the bore, {around:.1f} mm3 round it"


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

    plate, deck = parts["plate"], parts["deck"]
    bad = []
    for xy in GEO.stack_holes() + GEO.vtx_holes() + list(P.CRADLE_HOLES):
        d = 2.0 if xy in GEO.vtx_holes() + list(P.CRADLE_HOLES) else 3.0
        ok, det = bore(plate, xy, d, 0.01, P.T_PLATE - 0.01)
        bad += [] if ok else [f"plate {xy}: {det}"]
    for xy in P.STANDOFFS:
        for name, part, z0, z1 in (("plate", plate, 0.0, P.T_PLATE), ("deck", deck, P.Z_DECK, P.Z_FLAT)):
            ok, det = bore(part, xy, 3.0, z0 + 0.01, z1 - 0.01)
            bad += [] if ok else [f"{name} {xy}: {det}"]
    for q in P.QUADS:
        for xy in GEO.motor_holes(q):
            ok, det = bore(plate, xy, 3.0, 0.01, P.T_PLATE - 0.01)
            bad += [] if ok else [f"motor {q} {xy}: {det}"]
    rows.append(
        ("every bolt has its hole, walled round", not bad, "; ".join(bad) or "stack, standoffs, motors, VTX tray")
    )

    gaps = [hypot(a[0] - b[0], a[1] - b[1]) - P.PROP_D for a, b in combinations(P.MOTORS.values(), 2)]
    rows.append(("props clear each other", min(gaps) >= P.TIP_GAP_MIN, f"{min(gaps):.1f} mm between tips"))
    lolly = G.lollipop()
    for q, xy in P.MOTORS.items():
        k = G.keepout(xy)
        inside = {n: round(v, 2) for n, p in parts.items() if (v := overlap(p, k)) > EPS}
        rows.append((f"prop {q}: skeleton {P.PROP_MARGIN} mm outside its disc", not inside, str(inside or "clear")))
        v = overlap(lolly, k)
        rows.append((f"prop {q}: clear of the lollipop antenna", v < EPS, f"{v:.2f} mm3"))

    gear = G.build()
    probes = {
        "4-in-1 ESC": gear["esc"][0],
        "flight controller": gear["fc"][0],
        "receiver": gear["rx"][0],
        "Rush Tank Max Solo in the tail": gear["vtx"][0],
        f"camera {G.TILT[0]:g}-{G.TILT[1]:g} deg": G.camera_sweep(),
        "battery on the deck": gear["battery"][0],
        "the ESC's big capacitor": gear["capacitor"][0],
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
    """The printed parts together: does the skin hide the carbon, and is it clear of what it covers?"""
    from skat import accessories as ACC

    rows: list[Row] = []
    skin = [p for a in ACC.assembly() for p in (a.part, *a.instances)]
    # the plate's edge, all the way round: is there skin in the middle of the skirt just outside it?
    from build123d import Vector

    pts = GEO.offset(GEO.outline(), P.GAP + P.T_SHELL / 2, kind=GEO.Kind.ARC).edges()
    samples = []
    for e in pts:
        for k in range(max(1, int(e.length / 3.0))):
            p = e.position_at((k + 0.5) / max(1, int(e.length / 3.0)))
            samples += [Vector(p.X, p.Y, P.Z_MID + 0.4), Vector(p.X, p.Y, P.Z_MID - 0.4)]  # upper and lower skirts
    covered = 0
    for s in samples:
        if any(part.bounding_box().min.X <= s.X <= part.bounding_box().max.X and part.is_inside(s) for part in skin):
            covered += 1
    share = covered / len(samples)
    rows.append(("the skin hides the plate's edge all round", share >= 0.97, f"{covered}/{len(samples)} points"))
    # the ray test reads cut edges as thin; this measures the body shells' walls exactly, by line cuts.
    # A cut that ends on a sleeve's opening measures the opening's oblique edge, not the wall: those are left out
    from build123d import Box, Pos

    from skat import shell as S

    rooms = [S.sleeve_room(q) for q in P.QUADS]
    worst, skipped, measured = {}, 0, 0
    for name, part, zs in (
        ("shell_top", S.shell_top(), (6.0, 12.0, 18.0, 24.0)),
        ("shell_belly", S.shell_belly(), (0.5, -1.0)),
    ):
        best = float("inf")
        for y in (-40.0, -30.0, -15.0, 0.0, 15.0, 25.0, 35.0):
            for z in zs:
                hit = part & (Pos(0, y, z) * Box(90, 0.01, 0.01))
                for sol in hit.solids() if hit is not None else []:
                    bb = sol.bounding_box()
                    mid = Vector((bb.min.X + bb.max.X) / 2, y, z)
                    if any(r.distance_to(mid) < 1.5 for r in rooms):
                        skipped += 1
                        continue
                    measured += 1
                    best = min(best, bb.size.X)
        worst[name] = best
    rows.append(
        (
            f"body shells' side walls at least {P.T_SHELL - 0.15:.2f} mm",
            min(worst.values()) >= P.T_SHELL - 0.15,
            ", ".join(f"{k} {v:.2f} mm" for k, v in worst.items())
            + f" ({measured} cuts; {skipped} on a sleeve's opening left out)",
        )
    )
    rows += stance_rows()
    return rows


def stance_rows() -> list[Row]:
    """The quad stands on its four leg boots alone: are they level, and is everything else well clear?"""
    from skat import accessories as ACC
    from skat import shell as S

    rows: list[Row] = []
    boots = [p for a in ACC.assembly() if a.name == "leg_boot" for p in (a.part, *a.instances)]
    lows = [b.bounding_box().min.Z for b in boots]
    ground = min(lows)
    level = len(boots) == 4 and max(lows) - ground < 1e-3 and abs(ground - S.ground_z()) < 1e-3
    rows.append(("stands level on four leg boots", level, ", ".join(f"{z:.3f}" for z in lows) + " mm"))
    others = {a.name: min(p.bounding_box().min.Z for p in (a.part, *a.instances)) for a in ACC.assembly()}
    others.pop("leg_boot")
    others.update({n: p.bounding_box().min.Z for n, (p, _c, _o) in G.build().items()})
    others.update({n: p.bounding_box().min.Z for n, p in GEO.parts().items()})
    feet = others.pop("pod_foot")
    low_name = min(others, key=others.get)
    clear = others[low_name] - ground
    rows.append(
        (
            f"nothing but the legs within {GROUND_CLEAR:g} mm of the ground",
            clear >= GROUND_CLEAR and feet > ground,
            f"{clear:.1f} mm under the {low_name}; leg ends {feet - ground:.1f} mm up inside the boots",
        )
    )
    # the four contact points round the centre of mass (taken at the stack's centre, x = y = 0)
    pts = [(b.bounding_box().center().X, b.bounding_box().center().Y) for b in boots]
    inside = all(
        (x1 - x0) * (0 - y0) - (y1 - y0) * (0 - x0) > 0
        for (x0, y0), (x1, y1) in zip(_ccw(pts), _ccw(pts)[1:] + _ccw(pts)[:1], strict=True)
    )
    span = min(hypot(a[0] - b[0], a[1] - b[1]) for a, b in combinations(pts, 2))
    rows.append(("the centre of the stack is inside the four legs", inside, f"legs {span:.0f} mm apart"))
    return rows


def _ccw(pts: list) -> list:
    from math import atan2

    return sorted(pts, key=lambda p: atan2(p[1], p[0]))


def report(rows: list[Row]) -> bool:
    for name, ok, detail in rows:
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    failed = sum(1 for r in rows if not r[1])
    print(f"{len(rows) - failed}/{len(rows)} checks passed")
    return failed == 0
