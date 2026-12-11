"""Every file a builder needs: print files for every part (laid on the bed), assemblies, a manifest."""

import json
import os
import subprocess
import tempfile
from pathlib import Path

from build123d import Compound, Mesher, Part, Unit, export_step, export_stl

from koral import accessories as ACC
from koral import analysis as AN
from koral import checks as CH
from koral import gear as G
from koral import geometry as GEO
from koral import params as P

OUT = Path(__file__).resolve().parents[2] / "exports"
FREECAD = os.environ.get("FREECAD_APPRUN", "")


def _solid_files(part: Part, stem: Path, three_mf: Path | None = None):
    stem.parent.mkdir(parents=True, exist_ok=True)
    export_step(part, str(stem.with_suffix(".step")))
    export_stl(part, str(stem.with_suffix(".stl")), tolerance=0.02, angular_tolerance=0.2)
    if three_mf is not None:
        three_mf.parent.mkdir(parents=True, exist_ok=True)
        m = Mesher(unit=Unit.MM)
        m.add_shape(part, linear_deflection=0.02, angular_deflection=0.2)
        m.write(str(three_mf))


def frame_files() -> list[dict]:
    """The two structural prints, in PA-CF, each lying as it prints: the unibody upside down."""
    rows = []
    for name, part in GEO.parts().items():
        bedded = GEO.bedded(name, part)
        _solid_files(bedded, OUT / "print" / "step" / name, OUT / "print" / "3mf" / f"{name}.3mf")
        (OUT / "print" / "stl").mkdir(parents=True, exist_ok=True)
        os.replace(OUT / "print" / "step" / f"{name}.stl", OUT / "print" / "stl" / f"{name}.stl")
        bb = bedded.bounding_box()
        rows.append(
            {
                "part": name,
                "material": "PA-CF (PETG-CF works, ~30 % softer; see README)",
                "volume_cm3": round(part.volume / 1000, 2),
                "mass_g_solid": round(part.volume * CH.DENSITY, 1),
                "size_mm": [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)],
                "orientation": "as exported: "
                + ("upside down, on the flat top (deck, arms, motor pads)" if name == "unibody" else "flat"),
            }
        )
    return rows


def print_files() -> list[dict]:
    rows = []
    for acc in ACC.build_all():
        bedded = ACC.base.lay_on_bed(acc.part, acc.bed)
        _solid_files(bedded, OUT / "print" / "step" / acc.name, OUT / "print" / "3mf" / f"{acc.name}.3mf")
        (OUT / "print" / "stl").mkdir(parents=True, exist_ok=True)
        os.replace(OUT / "print" / "step" / f"{acc.name}.stl", OUT / "print" / "stl" / f"{acc.name}.stl")
        bb = bedded.bounding_box()
        rows.append(
            {
                "part": acc.name,
                "title": acc.title,
                "qty": acc.qty,
                "material": acc.material,
                "volume_cm3": round(acc.part.volume / 1000, 2),
                "size_mm": [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)],
                "hardware": acc.hardware,
                "notes": acc.notes,
                "in_assembly": acc.in_assembly,
            }
        )
    return rows


def assemblies() -> dict[str, Path]:
    frame = GEO.parts()
    acc = {}
    for a in ACC.assembly():
        for i, p in enumerate((a.part, *a.instances)):
            acc[a.name if i == 0 else f"{a.name}_{i + 1}"] = p
    gear = {n: p for n, (p, _c, _o) in G.build().items()}
    out = OUT / "assembly"
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, parts in (("koral_frame", frame), ("koral_complete", {**frame, **acc, **gear})):
        comp = Compound(children=[p.moved(p.location) for p in parts.values()])
        _solid_files(comp, out / name)
        files[name] = out / f"{name}.step"
    # one STEP per part for the FreeCAD document
    tmp = Path(tempfile.mkdtemp(prefix="koral_parts_"))
    groups = {"frame": frame, "accessories": acc, "gear": gear}
    index = []
    for g, parts in groups.items():
        for n, p in parts.items():
            f = tmp / f"{g}__{n}.step"
            export_step(p, str(f))
            index.append({"group": g, "name": n, "file": str(f), "color": _color(g, n)})
    (tmp / "index.json").write_text(json.dumps(index))
    files["index"] = tmp / "index.json"
    return files


def _color(group: str, name: str):
    from koral.render import PALETTE

    if group == "frame":
        return PALETTE["pacf"]
    if group == "accessories":
        a = next((x for x in ACC.build_all() if name.startswith(x.name)), None)
        return PALETTE[a.color] if a else PALETTE["tpu"]
    for key in ("motor", "prop", "battery", "camera", "xt60"):
        if name.startswith(key):
            return PALETTE[key]
    return PALETTE["pcb"]


SCRIPT = r"""
import json, os, sys
import FreeCAD as App, Part
idx, target, result = sys.argv[-3:]
doc = App.newDocument("Koral")
groups = {}
for row in json.load(open(idx)):
    g = groups.get(row["group"]) or doc.addObject("App::DocumentObjectGroup", row["group"].capitalize())
    groups[row["group"]] = g
    shape = Part.read(row["file"])
    obj = doc.addObject("Part::Feature", row["name"])
    obj.Shape = shape
    g.addObject(obj)
    if App.GuiUp:
        obj.ViewObject.ShapeColor = tuple(row["color"])
        if row["name"].startswith("prop"):
            obj.ViewObject.Transparency = 70
doc.recompute()
doc.saveAs(target)
json.dump({"objects": len(doc.Objects), "gui": App.GuiUp}, open(result, "w"))
os._exit(0)
"""


def freecad_document(index: Path) -> dict:
    """Build Koral-5inch.FCStd with FreeCAD itself, if FREECAD_APPRUN points at a FreeCAD AppRun."""
    if not FREECAD or not Path(FREECAD).exists():
        return {"skipped": "set FREECAD_APPRUN to a FreeCAD AppRun to build the .FCStd"}
    script = index.parent / "make_fcstd.py"
    script.write_text(SCRIPT)
    target = OUT / "assembly" / "Koral-5inch.FCStd"
    result = index.parent / "result.json"
    # FreeCAD's GUI takes its script arguments from sys.argv; the last three are ours
    cmd = [
        "xvfb-run",
        "-a",
        "-s",
        "-screen 0 1280x1024x24",
        FREECAD,
        "freecad",
        str(script),
        str(index),
        str(target),
        str(result),
    ]
    subprocess.run(cmd, timeout=900, capture_output=True)
    return json.loads(result.read_text()) if result.exists() else {"error": "FreeCAD wrote no result"}


def manifest(frame: list, prints: list) -> dict:
    arm = AN.chosen()
    return {
        "name": "Koral 5-inch",
        "units": "mm",
        "datum": "origin = centre of the stack; +X right, +Y front, +Z up; Z = 0 the flat top of the unibody",
        "layout": "true X",
        "motors": {q: [round(v, 3) for v in xy] for q, xy in P.MOTORS.items()},
        "diagonal": round(P.DIAGONAL, 1),
        "prop": {"diameter": P.PROP_D, "margin": P.PROP_MARGIN, "tip_gap": round(2 * P.Y_M - P.PROP_D, 1)},
        "heights_z": {"deck_top": 0.0, "keel_bottom": P.Z_KEEL, "foot": P.Z_FOOT, "ground": P.Z_GROUND},
        "arm": {k: round(v, 1) if isinstance(v, float) else v for k, v in arm.__dict__.items()},
        "frame": frame,
        "frame_mass_g": round(sum(r["mass_g_solid"] for r in frame), 1),
        "printed": prints,
        "accessory_clashes": ACC.clashes(),
    }


def analysis() -> dict:
    data = {
        "model": "Euler-Bernoulli cantilever from the keel wall to the motor pad; motor layout by prop discs",
        "E_MPa": AN.E,
        "strength_MPa": AN.STRENGTH,
        "strength_across_layers_MPa": P.STRENGTH_Z,
        "layer_shear_MPa": P.SHEAR_Z,
        "density_g_cm3": AN.RHO * 1000,
        "tip_mass_g": AN.TIP_MASS,
        "arms": [r.__dict__ for r in AN.arm_study()],
        "layout": [r.__dict__ for r in AN.layout_study()],
        "chosen_arm": AN.chosen().__dict__,
        "layers": AN.layer_checks().__dict__,
    }
    (OUT / "analysis").mkdir(parents=True, exist_ok=True)
    (OUT / "analysis" / "studies.json").write_text(json.dumps(data, indent=1))
    (OUT / "analysis" / "studies.txt").write_text(AN.tables() + "\n")
    return data


def export_all() -> dict:
    frame = frame_files()
    prints = print_files()
    files = assemblies()
    analysis()
    m = manifest(frame, prints)
    m["freecad"] = freecad_document(files["index"])
    (OUT / "manifest.json").write_text(json.dumps(m, indent=1))
    return m
