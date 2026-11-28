"""A saddle for the ESC's big capacitor: it lies across the frame in front of the stack, held by a zip tie."""

from build123d import Cylinder, Pos

from perlyna import gear as G
from perlyna import params as P
from perlyna.accessories.base import Accessory, box, cyl

LENGTH = 16.0
W = 17.0  # along y: it holds the capacitor's lower half, 2 mm of wall each side
D_PILOT = 1.8


def build() -> list[Accessory]:
    d, _length, y = G.CAP
    z0, zc = P.T_PLATE, G.CAP_Z + d / 2
    part = box(-LENGTH / 2, y - W / 2, z0, LENGTH / 2, y + W / 2, zc)
    part = part - Pos(0, y, zc) * Cylinder(d / 2 + 0.2, LENGTH + 2, rotation=(0, 90, 0))
    part = part - box(-1.6, y - W / 2 - 1, z0 + 1.0, 1.6, y + W / 2 + 1, z0 + 2.4)  # the zip tie's tunnel
    for xy in P.CAP_HOLES:  # under the saddle's walls, where there is material to bite
        part = part - cyl(*xy, z0 - 1, z0 + 2.2, D_PILOT)
    return [
        Accessory(
            "cap_cradle",
            "Ложемент конденсатора",
            part,
            holds=("capacitor",),
            bridges=50.0,
            overhang=60.0,
            hardware="4x M2x6 знизу крізь плиту; стяжка 2.5 мм",
        )
    ]
