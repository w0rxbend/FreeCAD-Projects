"""Pictures of the quad: renders/ and GALLERY.md."""

from pathlib import Path

from lebid import accessories as ACC
from lebid import gear as G
from lebid import geometry as GEO
from lebid.render import Item, render

OUT = Path(__file__).resolve().parents[2] / "exports" / "renders"


def _frame(explode: float = 0.0) -> list[Item]:
    uni, can = GEO.parts()["unibody"], GEO.parts()["canopy"]
    return [Item(uni, "pacf"), Item(can.translate((0, 0, 2.5 * explode)) if explode else can, "pearl")]


LIFT = {"battery_pad": -14.0, "antenna_boot": 2.5 * 14.0 + 12.0, "motor_bumper": 3.0}  # mm, exploded view


def _accessories(explode: float = 0.0, faded: bool = False) -> list[Item]:
    items = []
    for a in ACC.assembly():
        dz = LIFT.get(a.name, 3.0) * explode
        for p in (a.part, *a.instances):
            items.append(Item(p.translate((0, 0, dz)) if explode else p, a.color, 0.35 if faded else 1.0))
    return items


def _gear(props: bool = True) -> list[Item]:
    items = []
    for name, (part, color, opacity) in G.build().items():
        if name.startswith("prop") and not props:
            continue
        items.append(Item(part, color, opacity, edges=not name.startswith("prop")))
    return items


def frame_renders() -> list[Path]:
    full = _frame() + _accessories() + _gear()
    shots = [
        (full, "hero.png", "front_iso", 1.0),
        (full, "complete_rear.png", "rear_iso", 1.0),
        (full, "complete_top.png", "top", 1.0),
        (full, "complete_side.png", "side", 1.0),
        (full, "low.png", "low", 1.0),
        (_frame() + _accessories() + _gear(False), "belly.png", "under", 1.0),
        (_frame(), "frame.png", "front_iso", 1.0),
        (_frame(), "frame_top.png", "top", 1.0),
        ([_frame()[0]], "unibody.png", "iso", 1.0),
        (_frame(14.0) + _accessories(1.0), "frame_exploded.png", "iso", 1.0),
    ]
    out = [render(items, OUT / name, view, zoom=zoom) for items, name, view, zoom in shots]
    # the tail: antennas, close up
    canopy = GEO.parts()["canopy"]
    out.append(render(full, OUT / "tail.png", "tail", zoom=1.0, focus=[canopy]))
    out.append(render(full, OUT / "nose.png", "low", zoom=1.0, focus=[canopy]))
    return out


def print_plate() -> Path:
    """Both structural prints as they go on the bed, side by side."""
    items, x = [], 0.0
    for name, part in GEO.parts().items():
        from lebid.checks import PRINT

        p = part.translate((0, 0, -PRINT[name]["bed"]))
        bb = p.bounding_box()
        items.append(
            Item(p.translate((x - bb.min.X, -(bb.min.Y + bb.max.Y) / 2, 0)), "pacf" if name == "unibody" else "pearl")
        )
        x += bb.size.X + 12
    return render(items, OUT / "print_plate.png", "iso", size=(1600, 900))


def accessory_renders() -> list[Path]:
    out = []
    base = _frame() + _gear(False)
    for a in ACC.build_all():
        out.append(
            render(
                [Item(ACC.base.lay_on_bed(a.part, a.bed), a.color)],
                OUT / "parts" / f"{a.name}.png",
                "iso",
                size=(800, 600),
            )
        )
        if a.in_assembly:
            fade = [Item(i.part, i.color, 0.35, False) for i in base]
            out.append(
                render(
                    fade + [Item(p, a.color) for p in (a.part, *a.instances)],
                    OUT / "installed" / f"{a.name}.png",
                    "front_iso",
                    size=(1000, 750),
                    focus=[a.part, *a.instances] if a.qty == 1 else None,
                )
            )
    return out


def montage() -> Path:
    from PIL import Image

    files = sorted((OUT / "parts").glob("*.png"))
    cols = 4
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 400, rows * 300), "white")
    for i, f in enumerate(files):
        with Image.open(f) as im:
            sheet.paste(im.resize((400, 300), Image.LANCZOS), ((i % cols) * 400, (i // cols) * 300))
    path = OUT / "accessories.png"
    sheet.save(path, optimize=True)
    return path


def gallery_md() -> Path:
    def img(rel, title):
        return f"### {title}\n\n![{title}](renders/{rel})\n"

    parts = [
        '# Lebid 3.5" — галерея\n',
        img("hero.png", "Зібраний, спереду"),
        img("complete_rear.png", "Ззаду"),
        img("tail.png", "Хвіст: плавник з антенами"),
        img("nose.png", "Ніс: вікно камери"),
        img("complete_top.png", "Зверху"),
        img("complete_side.png", "Збоку"),
        img("low.png", "Низький ракурс"),
        img("belly.png", "Знизу: батарея під підлогою"),
        img("frame.png", "Рама без електроніки: юнібоді й канопі"),
        img("frame_top.png", "Рама зверху"),
        img("unibody.png", "Юнібоді: ферми рівної міцності, чашки моторів"),
        img("frame_exploded.png", "Розібрана: юнібоді, канопі, TPU-деталі"),
        img("print_plate.png", "Як лягають на стіл: юнібоді на підлогу, канопі на свій обідок"),
        img("accessories.png", "TPU-деталі"),
        "## Кожна деталь на місці\n",
    ]
    for a in ACC.build_all():
        if a.in_assembly:
            parts.append(img(f"installed/{a.name}.png", a.title))
    path = OUT.parent / "GALLERY.md"
    path.write_text("\n".join(parts))
    return path


def render_all() -> list[Path]:
    out = frame_renders()
    out.append(print_plate())
    out += accessory_renders()
    out.append(montage())
    out.append(gallery_md())
    return out
