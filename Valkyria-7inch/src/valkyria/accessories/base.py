"""Shared print rules, bed placement, and 7-point checks for every printed part of Valkyria 7"."""

from dataclasses import dataclass, field

from build123d import Axis, Part, Pos, Vector, extrude

from valkyria import gear as G
from valkyria import geometry as GEO
from valkyria import params as P
from valkyria.checks import overlap

BED = 220.0
THIN = 0.9


@dataclass
class Accessory:
    name: str
    title: str
    part: Part
    bed: tuple = (0, 0, -1)
    qty: int = 1
    instances: tuple = ()
    material: str = "PETG/ASA"
    color: str = "shell"
    holds: tuple = ()
    bridges: float = 0.0
    overhang: float = 0.0
    hardware: str = ""
    notes: str = ""
    in_assembly: bool = True
    thin_share: float = 0.06
    checks: list = field(default_factory=list)


def prism(face, z0: float, z1: float) -> Part:
    return Pos(0, 0, z0) * extrude(face, amount=z1 - z0)


box, cyl, poly, disc = GEO.box, GEO.cyl, GEO.poly, GEO.disc


def lay_on_bed(part: Part, bed) -> Part:
    n, down = Vector(*bed).normalized(), Vector(0, 0, -1)
    axis = n.cross(down)
    if axis.length > 1e-9:
        out = part.rotate(Axis((0, 0, 0), axis), n.get_signed_angle(down, axis))
    elif n.Z > 0:
        out = part.rotate(Axis.X, 180)
    else:
        out = part.moved(Pos(0, 0, 0))
    bb = out.bounding_box()
    return out.translate(Vector(-(bb.min.X + bb.max.X) / 2, -(bb.min.Y + bb.max.Y) / 2, -bb.min.Z))


_OBST = None


def obstacles() -> dict:
    out = {n: p for n, (p, _c, _o) in G.build().items() if not n.startswith(("prop_", "camera"))}
    out["camera"] = G.camera_sweep()
    for q, xy in P.MOTORS.items():
        out[f"prop_{q}"] = G.keepout(xy)
    return out


def check(acc: Accessory) -> list:
    from valkyria import printcheck as PC

    global _OBST
    if _OBST is None:
        _OBST = obstacles()
    rows = []
    part = acc.part
    n = len(part.solids())
    rows.append(("one valid solid", n == 1 and part.is_valid, f"{n} solid(s), {part.volume / 1000:.2f} cm3"))
    placed = (part, *acc.instances)
    hits = {k: round(v, 2) for p in placed for k, f in GEO.parts().items() if (v := overlap(p, f)) > 1e-3}
    rows.append(("does not cut into the frame", not hits, str(hits or "clear")))
    hits = {
        k: round(v, 2)
        for p in placed
        for k, o in _OBST.items()
        if not k.startswith(acc.holds) and (v := overlap(p, o)) > 1e-3
    }
    rows.append(("clear of electronics, motors and prop discs", not hits, str(hits or "clear")))
    bedded = lay_on_bed(part, acc.bed)
    bb = bedded.bounding_box()
    contact = sum(
        f.area
        for f in bedded.faces()
        if f.bounding_box().size.Z < 1e-4 and abs(f.center().Z) < 1e-4 and f.normal_at().Z < -0.999
    )
    rows.append(("lies on a flat face", contact >= 20.0, f"{contact:.0f} mm2 on the bed"))
    rows.append(
        (
            f"fits a {BED:g} mm bed",
            max(bb.size.X, bb.size.Y) <= BED,
            f"{bb.size.X:.0f} x {bb.size.Y:.0f} x {bb.size.Z:.0f} mm",
        )
    )
    bridges, overhang = PC.down_faces(bedded)
    rows.append(
        (
            "prints without supports",
            bridges <= acc.bridges + 5.0 and overhang <= acc.overhang + 5.0,
            f"bridges {bridges:.0f} mm2 (limit {acc.bridges:g}), overhang {overhang:.0f} mm2 (limit {acc.overhang:g})",
        )
    )
    thin = PC.thinnest(bedded, THIN)
    rows.append((f"walls at least {THIN:g} mm", thin <= acc.thin_share, f"{100 * thin:.1f}% under {THIN:g} mm"))
    rows.extend(acc.checks)
    return rows
