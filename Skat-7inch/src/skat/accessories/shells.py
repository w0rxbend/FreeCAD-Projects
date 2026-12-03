"""The skin: two body shells, eight arm sleeves, four motor cups, four feet with legs, four TPU boots.

PETG or ASA in one colour; the motor cups in the accent colour, the boots in teal TPU."""

from skat import params as P
from skat import shell as S
from skat.accessories.base import Accessory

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
            bridges=1100.0,
            overhang=40.0,
            notes="гребінь гострий; усередині — канал для дротів мотора під пласкою стелею-мостом",
        ),
        Accessory(
            "sleeve_bottom",
            "Рукав променя, низ",
            S.sleeve(FIRST, True),
            bed=(0, 0, 1),
            qty=4,
            instances=tuple(S.sleeve(q, True) for q in REST),
            bridges=1800.0,
            overhang=40.0,
        ),
        Accessory(
            "pod_top",
            "Чашка мотора",
            S.pod_top(FIRST),
            qty=4,
            instances=tuple(S.pod_top(q) for q in REST),
            bridges=160.0,
            overhang=20.0,
            color="accent_hard",
            notes="акцентний колір: той самий PETG/ASA, інша котушка; міст — кільцева полиця 1.1 мм над краєм "
            "майданчика мотора та стеля каналу дротів",
        ),
        Accessory(
            "pod_foot",
            "Ніжка мотора з опорою",
            S.pod_foot(FIRST),
            bed=(0, 0, 1),
            qty=4,
            instances=tuple(S.pod_foot(q) for q in REST),
            bridges=1000.0,
            overhang=20.0,
            notes="друкується на обідку, ногою вгору; міст — кільцева стеля кишені під головки гвинтів (проліт 10 мм)",
        ),
        Accessory(
            "leg_boot",
            "Наконечник ноги",
            S.leg_boot(FIRST),
            qty=4,
            instances=tuple(S.leg_boot(q) for q in REST),
            material="TPU 95A",
            color="accent",
            notes="друкується підошвою вниз; натягнути на шип ноги, за потреби крапля клею",
        ),
    ]
