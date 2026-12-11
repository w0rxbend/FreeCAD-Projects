"""Pictures of the quad: renders/ and GALLERY.md."""

from pathlib import Path

from koral import accessories as ACC
from koral import gear as G
from koral import geometry as GEO
from koral.render import Item, render

OUT = Path(__file__).resolve().parents[2] / "exports" / "renders"


def _frame(explode: float = 0.0) -> list[Item]:
    uni, bel = GEO.parts()["unibody"], GEO.parts()["belly"]
    return [Item(uni, "pacf"), Item(bel.translate((0, 0, -explode)) if explode else bel, "pacf")]


LIFT = {"battery_pad": 3.0, "antenna_tube": 1.5, "leg_tip": -1.0, "camera_plate": 0.0}  # x explode, mm


def _accessories(explode: float = 0.0, faded: bool = False) -> list[Item]:
    items = []
    for a in ACC.assembly():
        dz = LIFT.get(a.name, 1.0) * explode
        for p in (a.part, *a.instances):
            items.append(Item(p.translate((0, 0, dz)) if explode else p, a.color, 0.35 if faded else 1.0))
    return items


def _gear(props: bool = True, battery: bool = True) -> list[Item]:
    items = []
    for name, (part, color, opacity) in G.build().items():
        if (name.startswith("prop") and not props) or (name == "battery" and not battery):
            continue
        items.append(Item(part, color, opacity, edges=not name.startswith("prop")))
    return items


HERO = ((1.0, 1.35, 0.55), (0, 0, 1), False)  # front, a little above: the arches and feet read
LOW_SIDE = ((1.0, 0.25, 0.12), (0, 0, 1), False)


def frame_renders() -> list[Path]:
    full = _frame() + _accessories() + _gear()
    bare = _frame() + _accessories()
    shots = [
        (full, "hero.png", HERO, 1.2),
        (full, "complete_rear.png", "rear_iso", 1.0),
        (full, "complete_top.png", "top", 1.0),
        (full, "complete_side.png", "side", 1.0),
        (full, "low.png", LOW_SIDE, 1.2),
        (_frame() + _accessories() + _gear(False), "belly.png", "under", 1.0),
        (bare, "frame.png", HERO, 1.2),
        (bare, "frame_low.png", LOW_SIDE, 1.25),
        (bare, "frame_top.png", "top", 1.0),
        ([_frame()[0]], "unibody.png", "iso", 1.0),
        (_frame(14.0) + _accessories(6.0), "frame_exploded.png", "iso", 1.0),
    ]
    out = [render(items, OUT / name, view, zoom=zoom) for items, name, view, zoom in shots]
    uni = GEO.parts()["unibody"]
    tail = [it for it in full if it.part is not None]
    out.append(render(tail, OUT / "tail.png", "tail", zoom=2.2, focus=[uni]))
    out.append(render(full, OUT / "nose.png", ((0.55, 1.0, 0.18), (0, 0, 1), False), zoom=2.4, focus=[uni]))
    out.append(render(bare, OUT / "leg.png", ((1.0, -0.15, 0.05), (0, 0, 1), True), zoom=2.0, focus=[uni]))
    return out


def print_plate() -> Path:
    """Both structural prints as they lie on the bed, side by side."""
    items, x = [], 0.0
    for name, part in GEO.parts().items():
        p = GEO.bedded(name, part)
        bb = p.bounding_box()
        items.append(Item(p.translate((x - bb.min.X, -(bb.min.Y + bb.max.Y) / 2, 0)), "pacf"))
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
                    HERO,
                    size=(1000, 750),
                    focus=[a.part, *a.instances] if a.qty <= 2 else None,
                    zoom=0.5 if a.qty <= 2 else 1.0,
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
        '# Koral 5" — галерея\n',
        img("hero.png", "Зібраний, спереду"),
        img("low.png", "Низький ракурс: арки й ноги"),
        img("complete_rear.png", "Ззаду"),
        img("tail.png", "Хвіст: SMA, трубка антени, XT60"),
        img("nose.png", "Ніс: камера між щоками"),
        img("complete_top.png", "Зверху"),
        img("complete_side.png", "Збоку"),
        img("belly.png", "Знизу: черево й ноги"),
        img("frame.png", "Рама без електроніки"),
        img("frame_low.png", "Рама збоку, низько"),
        img("leg.png", "Промінь збоку: полиця, стінка з краплями, хорда-арка, гомілка"),
        img("frame_top.png", "Рама зверху: листоподібні вікна"),
        img("unibody.png", "Юнібоді"),
        img("frame_exploded.png", "Розібрана: юнібоді, черево, TPU-деталі"),
        img("print_plate.png", "Як лягають на стіл: юнібоді догори дном, черево плиском"),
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
