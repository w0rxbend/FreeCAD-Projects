"""The soft parts: the belly's pad (the quad stands on it and on the four motor feet) and the battery's grip."""

from build123d import Kind, offset

from galka import gear as G
from galka import geometry as GEO
from galka import params as P
from galka.accessories.base import Accessory, disc, prism
from galka.shell import belly_window

HEAD_M3, HEAD_M2 = 6.4, 4.4
POCKET = 2.2  # deep, from the top, for the screw heads under the plate


def build() -> list[Accessory]:
    face = offset(belly_window(), -0.25, kind=Kind.ARC)
    pad = prism(face, P.Z_FOOT, 0.0)
    for xy in GEO.stack_holes() + list(P.STANDOFFS):
        pad = pad - prism(disc(xy, HEAD_M3), -POCKET, 1)
    for xy in GEO.vtx_holes() + list(P.CRADLE_HOLES):
        pad = pad - prism(disc(xy, HEAD_M2), -POCKET, 1)
    bw, bl, _bh = G.BATTERY
    deck = GEO.rect(
        -(P.STRAP_X - P.STRAP[1] / 2 - 0.6),
        G.BATTERY_Y - bl / 2 + 2,
        P.STRAP_X - P.STRAP[1] / 2 - 0.6,
        G.BATTERY_Y + bl / 2 - 2,
    )
    grip = prism(deck & GEO.deck_outline(), P.Z_FLAT, P.Z_FLAT + G.PAD_T)
    return [
        Accessory(
            "belly_pad",
            "Подушка черева",
            pad,
            material="TPU 95A",
            color="soft",
            notes="вклеїти у вікно черева; кишені під головки гвинтів",
        ),
        Accessory(
            "battery_pad",
            "Мат батареї",
            grip,
            material="TPU 95A",
            color="soft",
        ),
    ]
