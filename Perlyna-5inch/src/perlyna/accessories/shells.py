"""The skin: two body shells, eight arm sleeves, eight motor pods. PETG or ASA, one colour."""

from perlyna import params as P
from perlyna import shell as S
from perlyna.accessories.base import Accessory

FIRST = P.QUADS[0]
REST = P.QUADS[1:]


def build() -> list[Accessory]:
    return [
        Accessory(
            "shell_top",
            "Верхня оболонка",
            S.shell_top(),
            bridges=1500.0,
            overhang=150.0,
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
            bridges=1000.0,
            overhang=40.0,
            notes="усередині — канал для дротів мотора",
        ),
        Accessory(
            "sleeve_bottom",
            "Рукав променя, низ",
            S.sleeve(FIRST, True),
            bed=(0, 0, 1),
            qty=4,
            instances=tuple(S.sleeve(q, True) for q in REST),
            bridges=1100.0,
            overhang=40.0,
        ),
        Accessory(
            "pod_top",
            "Чашка мотора",
            S.pod_top(FIRST),
            qty=4,
            instances=tuple(S.pod_top(q) for q in REST),
            bridges=140.0,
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
