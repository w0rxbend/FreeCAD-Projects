"""Printed parts of Buran 7-inch: orbiter case, dorsal fin, arm fairings, motor pods, skids, and internal mounts."""

from functools import lru_cache

from build123d import Cylinder, Kind, Pos, offset

from buran import gear as G
from buran import geometry as GEO
from buran import params as P
from buran import shell as S
from buran.accessories.base import Accessory, box, check, cyl, disc, prism  # noqa: F401
from buran.checks import overlap

FIRST = P.QUADS[0]
REST = P.QUADS[1:]


def _camera_cradle() -> list[Accessory]:
    in_w = G.CAMERA[0] / 2 + 0.35
    t = 2.2
    z0 = P.Z_ARM
    part = box(-(in_w + t), 46.0, z0, in_w + t, 54.0, z0 + 2.2)
    top = G.CAM_PIVOT[2] + 3.2
    for sx in (1, -1):
        lo, hi = sorted((sx * in_w, sx * (in_w + t)))
        part = part + box(lo, 48.0, z0, hi, 58.0, top)
    part = part - Pos(0, G.CAM_PIVOT[1], G.CAM_PIVOT[2]) * Cylinder(P.D_M2 / 2, 2 * (in_w + t + 2), rotation=(0, 90, 0))
    for xy in P.CRADLE_HOLES:
        part = part - cyl(*xy, z0 - 1, z0 + 4, 1.8)
    shim_t = (G.CAMERA[0] - 19.0) / 2
    shim = box(in_w - shim_t, 49.0, z0 + 3.0, in_w, 57.0, top)
    shim = shim - Pos(0, G.CAM_PIVOT[1], G.CAM_PIVOT[2]) * Cylinder(P.D_M2 / 2 + 0.2, 40, rotation=(0, 90, 0))
    return [
        Accessory(
            "camera_cradle", "Ложемент камери", part, holds=("camera",), bridges=10.0, overhang=10.0, color="soft"
        ),
        Accessory(
            "camera_shim",
            "Прокладка під 19-мм камеру",
            shim,
            bed=(1, 0, 0),
            qty=2,
            material="TPU 95A",
            color="soft",
            in_assembly=False,
            holds=("camera",),
        ),
    ]


def _vtx_tray() -> Accessory:
    vx, vy, _vh = G.VTX
    wall, base, h = 1.6, 1.5, 6.0
    x0, x1 = -vx / 2 - 0.3 - wall, vx / 2 + 0.3 + wall
    y0, y1 = P.VTX_Y - vy / 2 - 0.3 - wall, P.VTX_Y + vy / 2 + 0.3 + wall
    z0 = P.Z_ARM
    out = box(x0, y0, z0, x1, y1, z0 + base + h) - box(
        x0 + wall, y0 + wall, z0 + base, x1 - wall, y1 - wall, z0 + base + h + 1
    )
    for xy in P.VTX_TRAY_HOLES:
        out = out + cyl(*xy, z0, z0 + base, 5.4) - cyl(*xy, z0 - 1, z0 + base + 1, 1.8)
    out = out - box(-6.0, P.VTX_Y - 12.0, z0 - 1, 6.0, P.VTX_Y + 12.0, z0 + base + 1)
    out = out - box(-6.0, y0 - 1, z0 + base, 6.0, y0 + wall + 1, z0 + base + h + 1)
    out = out - S.carbon_room()
    return Accessory("vtx_tray", "Лоток VTX", out, holds=("vtx",), color="soft", bridges=20.0, overhang=10.0)


def _cap_cradle() -> Accessory:
    d, _length, y = G.CAP
    z0, zc = P.Z_FLOOR, G.CAP_Z + d / 2
    part = box(-8.0, y - 7.8, z0, 8.0, y + 7.8, zc - 1.6)
    part = part - Pos(0, y, zc) * Cylinder(d / 2 + 0.2, 20.0, rotation=(0, 90, 0))
    part = part - box(-1.8, y - 9.0, z0 + 1.0, 1.8, y + 9.0, z0 + 2.5)
    for xy in P.CAP_HOLES:
        part = part - cyl(*xy, z0 - 1, z0 + 3.0, 1.8)
    return Accessory(
        "cap_cradle", "Ложемент конденсатора", part, holds=("capacitor",), color="soft", bridges=60.0, overhang=60.0
    )


def _battery_pad() -> Accessory:
    bw, bl, _bh = G.BATTERY
    region = GEO.rect(-bw / 2 - 1, G.BATTERY_Y - bl / 2 + 2, bw / 2 + 1, G.BATTERY_Y + bl / 2 - 2) & offset(
        GEO.deck_outline(), -0.5, kind=Kind.ARC
    )
    length, w = P.STRAP
    for sx in (1, -1):
        region = region - GEO.rect(
            sx * P.STRAP_X - w / 2 - 0.8,
            P.STRAP_Y - length / 2 - 0.8,
            sx * P.STRAP_X + w / 2 + 0.8,
            P.STRAP_Y + length / 2 + 0.8,
        )
    grip = prism(region, P.Z_TOP, P.Z_TOP + G.PAD_T)
    for xy in P.STANDOFFS:
        grip = grip - prism(disc(xy, 6.4), P.Z_TOP - 1, P.Z_TOP + 1.6)
    return Accessory("battery_pad", "Мат батареї", grip, bed=(0, 0, 1), material="TPU 95A", color="soft")


@lru_cache(maxsize=1)
def build_all() -> tuple[Accessory, ...]:
    out = [
        Accessory(
            "fuselage_top",
            "Верхній обтічник орбітера",
            S.fuselage_top(),
            color="shell",
            bridges=2300.0,
            overhang=300.0,
            thin_share=0.08,
            notes="друкується на нижній кромці; пласкі грані й 45-градусні внутрішні скоси без підтримок",
        ),
        Accessory(
            "thermal_belly",
            "Нижній теплозахисний піддон",
            S.thermal_belly(),
            bed=(0, 0, -1),
            color="dark",
            bridges=1200.0,
            overhang=120.0,
            thin_share=0.08,
            notes="друкується підошвою вниз; закриває нижню карбонову плиту",
        ),
        Accessory(
            "thermal_stripe",
            "Бокова термо-смуга (акцент)",
            S.thermal_stripe(True),
            qty=2,
            instances=(S.thermal_stripe(False),),
            color="accent",
            notes="друкується плиском у яскравому вермільоні",
        ),
        Accessory(
            "dorsal_fin",
            "Хвостовий кіль (GPS + SMA + RX)",
            S.dorsal_fin(),
            color="shell",
            holds=("gps", "lollipop"),
            bridges=120.0,
            overhang=140.0,
            thin_share=0.06,
            notes="обтічний кіль позаду батареї; несе GPS M10, SMA під 35° і два канали RX",
        ),
        Accessory(
            "arm_fairing",
            "Аеродинамічний обтічник променя",
            S.arm_fairing(FIRST),
            qty=4,
            instances=tuple(S.arm_fairing(q) for q in REST),
            color="shell",
            bridges=1800.0,
            overhang=80.0,
            thin_share=0.06,
            notes="закриває 6 мм промінь і ховає дроти мотора в каналі",
        ),
        Accessory(
            "motor_pod",
            "Захисний бампер-чашка мотора",
            S.motor_pod(FIRST),
            qty=4,
            instances=tuple(S.motor_pod(q) for q in REST),
            material="TPU 95A",
            color="dark",
            bridges=200.0,
            overhang=40.0,
            thin_share=0.05,
        ),
        Accessory(
            "orbiter_skid",
            "Посадкова лижа орбітера",
            S.orbiter_skid(FIRST),
            bed=(1, 0, 0),
            qty=4,
            instances=tuple(S.orbiter_skid(q) for q in REST),
            material="TPU 95A",
            color="soft",
            bridges=160.0,
            overhang=80.0,
            thin_share=0.05,
            notes="друкується на боці без підтримок; підіймає піддон на 14 мм над землею",
        ),
        *_camera_cradle(),
        _vtx_tray(),
        _cap_cradle(),
        _battery_pad(),
    ]
    for acc in out:
        acc.part.label = acc.name
    return tuple(out)


def assembly() -> list[Accessory]:
    return [a for a in build_all() if a.in_assembly]


def clashes() -> list:
    placed = []
    for a in assembly():
        placed += [(a.name if i == 0 else f"{a.name}#{i + 1}", p) for i, p in enumerate((a.part, *a.instances))]
    return [
        [na, nb, round(v, 2)]
        for i, (na, pa) in enumerate(placed)
        for nb, pb in placed[i + 1 :]
        if (v := overlap(pa, pb)) > 1e-3
    ]
