"""The grip mat between the floor and the battery: grooved underneath, holes over the canopy screws' heads."""

from lebid import gear as G
from lebid import params as P
from lebid.accessories.base import Accessory, disc, prism
from lebid.geometry import rect

W = 2 * (P.STRAP_X - P.STRAP[1] / 2) - 1.0  # stops short of the strap slots
L = G.BATTERY[1] - 2.0
T = G.PAD_T
HEAD = 4.6  # an M2 button head


def build() -> list[Accessory]:
    y = G.BATTERY_Y
    face = rect(-W / 2, y - L / 2, W / 2, y + L / 2)
    for xy in P.POSTS:
        face = face - disc(xy, HEAD)
    part = prism(face, -T, 0.0)
    for k in range(-6, 7):  # grooves across the battery side, 0.6 deep
        part = part - prism(rect(-W / 2 - 1, y + 4.5 * k - 0.6, W / 2 + 1, y + 4.5 * k + 0.6), -T - 1, -T + 0.6)
    return [
        Accessory(
            "battery_pad",
            "Антиковзний мат батареї",
            part,
            bed=(0, 0, 1),
            notes="TPU 95A; приклеїти під підлогу, канавки до батареї",
        )
    ]
