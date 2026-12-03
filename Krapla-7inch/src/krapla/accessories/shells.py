"""The skin: two body shells, eight arm sleeves, eight motor pods. PETG or ASA, one colour."""

from krapla import params as P
from krapla import shell as S
from krapla.accessories.base import Accessory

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
            notes="друкується ніжкою вниз: фаска 45 градусів",
        ),
    ]
