"""The soft parts: the belly's pad (the quad stands on its four TPU legs, the belly 12 mm up) and the battery grip."""

from build123d import Kind, offset

from strizh import gear as G
from strizh import geometry as GEO
from strizh import params as P
from strizh.accessories.base import Accessory, disc, prism
from strizh.shell import belly_window

HEAD_M3, HEAD_M2 = 6.4, 4.4
POCKET = 2.2  # deep, from the top, for the screw heads under the plate


def build() -> list[Accessory]:
    face = offset(belly_window(), -0.25, kind=Kind.ARC)
    pad = prism(face, P.Z_FOOT, 0.0)
    for xy in GEO.stack_holes() + list(P.STANDOFFS):
        pad = pad - prism(disc(xy, HEAD_M3), -POCKET, 1)
    for xy in GEO.vtx_holes() + list(P.CRADLE_HOLES) + list(P.CAP_HOLES):
        pad = pad - prism(disc(xy, HEAD_M2), -POCKET, 1)
    bw, bl, _bh = G.BATTERY
    # the mat: the battery's footprint on the deck, less the strap's slots; it covers the deck's screws
    region = GEO.rect(-bw / 2 - 1, G.BATTERY_Y - bl / 2 + 2, bw / 2 + 1, G.BATTERY_Y + bl / 2 - 2) & GEO.deck_outline()
    length, w = P.STRAP
    for sx in (1, -1):
        region = region - GEO.rect(sx * P.STRAP_X - w / 2 - 0.6, P.STRAP_Y - length / 2 - 0.6,
                                   sx * P.STRAP_X + w / 2 + 0.6, P.STRAP_Y + length / 2 + 0.6)  # fmt: skip
    grip = prism(region, P.Z_FLAT, P.Z_FLAT + G.PAD_T)
    for xy in P.STANDOFFS:  # pockets underneath for the deck screws' heads
        grip = grip - prism(disc(xy, HEAD_M3), P.Z_FLAT - 1, P.Z_FLAT + 1.7)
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
            bed=(0, 0, 1),
            material="TPU 95A",
            color="soft",
        ),
    ]
