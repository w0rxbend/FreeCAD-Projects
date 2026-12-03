"""The skin: two body shells, eight arm sleeves, eight motor pods, the light bar's pipe and four landing legs.
PETG or ASA in graphite; the top sleeves in orange; the light pipe in clear PETG; the legs in TPU."""

from strizh import params as P
from strizh import shell as S
from strizh.accessories.base import Accessory

FIRST = P.QUADS[0]
REST = P.QUADS[1:]


def build() -> list[Accessory]:
    return [
        Accessory(
            "shell_top",
            "Верхня оболонка",
            S.shell_top(),
            bridges=2000.0,
            overhang=230.0,
            thin_share=0.06,
            notes="стоїть на обідку; мости — пласкі тераси стелі; вікно камери, отвори вентиляції",
        ),
        Accessory(
            "shell_belly",
            "Черево",
            S.shell_belly(),
            overhang=20.0,
            thin_share=0.06,
            notes="друкується підошвою вниз: плоска підошва, фаска 45 градусів, пряма спідниця",
        ),
        Accessory(
            "sleeve_top",
            "Рукав променя, верх",
            S.sleeve(FIRST, False),
            qty=4,
            instances=tuple(S.sleeve(q, False) for q in REST),
            color="accent",
            bridges=1600.0,  # the wire channel's ceiling: spans the arm + 0.6 mm (14.6-24.6 mm), ~80 mm long
            overhang=40.0,
            notes="усередині — канал для дротів мотора; стеля каналу — міст 14.6–24.6 мм",
        ),
        Accessory(
            "sleeve_bottom",
            "Рукав променя, низ",
            S.sleeve(FIRST, True),
            bed=(0, 0, 1),
            qty=4,
            instances=tuple(S.sleeve(q, True) for q in REST),
            bridges=1780.0,  # its face on the arm's underside: the same 14.6-24.6 mm span
            overhang=40.0,
        ),
        Accessory(
            "pod_top",
            "Чашка мотора",
            S.pod_top(FIRST),
            qty=4,
            instances=tuple(S.pod_top(q) for q in REST),
            bridges=155.0,  # the 1.1 mm ring over the motor's pad and the wire channel's end
            overhang=20.0,
        ),
        Accessory(
            "pod_foot",
            "Ніжка під мотором",
            S.pod_foot(FIRST),
            qty=4,
            instances=tuple(S.pod_foot(q) for q in REST),
            overhang=20.0,
            hardware="4x M2x6 з низькою головкою згори крізь кільце в ногу",
            notes="друкується ніжкою вниз: фаска 45 градусів",
        ),
        Accessory(
            "leg",
            "Опора під мотором",
            S.leg(FIRST),
            bed=(0, 0, 1),
            qty=4,
            instances=tuple(S.leg(q) for q in REST),
            material="TPU 95A",
            color="soft",
            bridges=12.0,  # the four blind pilot holes' ends
            notes="друкується фланцем на столі; конус звужується вгору на 23 градуси",
        ),
        Accessory(
            "light_pipe",
            "Світловод світлової смуги",
            S.light_pipe(),
            bed=(0, -1, 0),
            material="PETG прозорий",
            color="clear",
            notes="друкується задньою гранню фланця на столі; вставити зсередини до встановлення оболонки, "
            "приклеїти по фланцю; позаду — коротка LED-стрічка на скотчі",
        ),
    ]
