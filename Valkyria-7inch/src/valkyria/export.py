"""Exporters for Valkyria 7": CNC DXF/STEP/STL, print STL/3MF/STEP, assemblies, analysis, manifest."""

import json
import os
import subprocess
import tempfile
from pathlib import Path

from build123d import Compound, ExportDXF, Mesher, Part, Unit, export_step, export_stl

from valkyria import accessories as ACC
from valkyria import analysis as AN
from valkyria import gear as G
from valkyria import geometry as GEO
from valkyria import params as P
from valkyria.checks import CARBON, PETG, TPU

OUT = Path(__file__).resolve().parents[2] / "exports"
FREECAD = os.environ.get("FREECAD_APPRUN", "")


def _solid_files(part: Part, stem: Path, three_mf: Path | None = None):
    stem.parent.mkdir(parents=True, exist_ok=True)
    export_step(part, str(stem.with_suffix(".step")))
    export_stl(part, str(stem.with_suffix(".stl")), tolerance=0.04, angular_tolerance=0.25)
    if three_mf is not None:
        three_mf.parent.mkdir(parents=True, exist_ok=True)
        for lin, ang in ((0.04, 0.25), (0.02, 0.15), (0.08, 0.35)):
            m = Mesher(unit=Unit.MM)
            try:
                m.add_shape(part, linear_deflection=lin, angular_deflection=ang)
            except RuntimeError:
                continue
            m.write(str(three_mf))
            break
        else:
            raise RuntimeError(f"no valid 3mf mesh for {three_mf.name}")


def cut_files() -> list[dict]:
    rows = []
    for key, make in GEO.PLATES.items():
        plate = make()
        qty = 2 if (key in ("arm_front", "arm_rear") and P.LAYOUT == "deadcat") else plate.count
        stem = OUT / "cnc" / f"{key}_{plate.thickness:g}mm_x{qty}"
        stem.parent.mkdir(parents=True, exist_ok=True)
        dxf = ExportDXF(unit=Unit.MM)
        dxf.add_shape(plate.face)
        dxf.write(str(stem.with_suffix(".dxf")))
        _solid_files(plate.solid(), stem)
        area = plate.face.area
        rows.append(
            {
                "part": key,
                "file": stem.name,
                "thickness": plate.thickness,
                "qty": qty,
                "area_mm2": round(area, 1),
                "mass_g": round(area * plate.thickness * CARBON, 1),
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
                "mass_g_solid": round(acc.part.volume * (TPU if acc.material.startswith("TPU") else PETG), 1),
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
    out = OUT / "assembly"
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, parts in (("valkyria_frame", frame), ("valkyria_complete", {**frame, **acc})):
        comp = Compound(children=[p.moved(p.location) for p in parts.values()])
        _solid_files(comp, out / name)
        files[name] = out / f"{name}.step"
    if FREECAD and Path(FREECAD).exists():
        gear = {n: p for n, (p, _c, _o) in G.build().items()}
        tmp = Path(tempfile.mkdtemp(prefix="valkyria_parts_"))
        index = []
        for g, parts in (("frame", frame), ("accessories", acc), ("gear", gear)):
            for n, p in parts.items():
                f = tmp / f"{g}__{n}.step"
                export_step(p, str(f))
                index.append({"group": g, "name": n, "file": str(f)})
        (tmp / "index.json").write_text(json.dumps(index), encoding="utf-8")
        files["index"] = tmp / "index.json"
    return files


def freecad_document(index: Path | None) -> dict:
    if not index or not FREECAD or not Path(FREECAD).exists():
        return {"skipped": "set FREECAD_APPRUN to a FreeCAD AppRun to build the .FCStd"}
    script = index.parent / "make_fcstd.py"
    script.write_text(
        "import json, os, sys\nimport FreeCAD as App, Part\nidx, target, result = sys.argv[-3:]\n"
        'doc = App.newDocument("valkyria")\ngroups = {}\n'
        "for row in json.load(open(idx)):\n"
        '    g = groups.get(row["group"]) or doc.addObject("App::DocumentObjectGroup", row["group"].capitalize())\n'
        '    groups[row["group"]] = g\n    obj = doc.addObject("Part::Feature", row["name"])\n'
        '    obj.Shape = Part.read(row["file"])\n    g.addObject(obj)\n'
        "doc.recompute()\ndoc.saveAs(target)\n"
        'json.dump({"objects": len(doc.Objects)}, open(result, "w"))\nos._exit(0)\n',
        encoding="utf-8",
    )
    target = OUT / "assembly" / "Valkyria-7inch.FCStd"
    result = index.parent / "result.json"
    subprocess.run(
        ["xvfb-run", "-a", FREECAD, "freecad", str(script), str(index), str(target), str(result)],
        timeout=900,
        capture_output=True,
    )
    return json.loads(result.read_text(encoding="utf-8")) if result.exists() else {"error": "FreeCAD wrote no result"}


def analysis() -> dict:
    data = {
        "model": "Euler-Bernoulli cantilever from clamp exit to motor",
        "E_MPa": AN.E,
        "strength_MPa": AN.STRENGTH,
        "tip_mass_g": AN.TIP_MASS,
        "arms": [r.__dict__ for r in AN.arm_study()],
        "chosen_arm": AN.chosen().__dict__,
        "min_tip_gap_mm": round(AN.min_tip_gap(), 1),
    }
    (OUT / "analysis").mkdir(parents=True, exist_ok=True)
    (OUT / "analysis" / "studies.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    (OUT / "analysis" / "studies.txt").write_text(AN.tables() + "\n", encoding="utf-8")
    return data


def manifest(cut: list, prints: list) -> dict:
    arm = AN.chosen()
    return {
        "name": 'Valkyria 7"',
        "style": "Sci-Fi Winged Interceptor",
        "layout": P.LAYOUT,
        "units": "mm",
        "wheelbase": P.WHEELBASE,
        "prop": {"diameter": P.PROP_D, "margin": P.PROP_MARGIN, "min_tip_gap": round(AN.min_tip_gap(), 1)},
        "motors": {q: [round(v, 3) for v in xy] for q, xy in P.MOTORS.items()},
        "arm": {k: round(v, 1) if isinstance(v, float) else v for k, v in arm.__dict__.items()},
        "carbon": cut,
        "carbon_mass_g": round(sum(r["mass_g"] * r["qty"] for r in cut), 1),
        "printed": prints,
        "skin_mass_g": round(sum(r["mass_g_solid"] * r["qty"] for r in prints), 1),
        "printed_clashes": ACC.clashes(),
    }


def export_all() -> dict:
    cut = cut_files()
    prints = print_files()
    files = assemblies()
    analysis()
    m = manifest(cut, prints)
    m["freecad"] = freecad_document(files.get("index"))
    (OUT / "manifest.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    return m
