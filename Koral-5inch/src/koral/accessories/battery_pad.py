"""The grip mat between the deck and the battery: grooves on the battery's side, flat on the deck's."""

from koral import gear as G
from koral.accessories.base import Accessory, prism
from koral.geometry import rect

W = G.BATTERY[0] - 2.0
L = G.BATTERY[1] - 3.0
T = G.PAD_T


def build() -> list[Accessory]:
    y = G.BATTERY_Y
    part = prism(rect(-W / 2, y - L / 2, W / 2, y + L / 2), 0.0, T)
    for k in range(-7, 8):  # grooves across, 0.6 deep, on top
        part = part - prism(rect(-W / 2 - 1, y + 4.5 * k - 0.6, W / 2 + 1, y + 4.5 * k + 0.6), T - 0.6, T + 1)
    return [
        Accessory(
            "battery_pad",
            "Антиковзний мат батареї",
            part,
            bed=(0, 0, -1),
            notes="TPU 95A; приклеїти на деку, канавки до батареї",
        )
    ]
