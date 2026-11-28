"""The camera's cradle: a base on the plate's nose and two cheeks with the pivot holes."""

from build123d import Cylinder, Pos

from perlyna import gear as G
from perlyna import params as P
from perlyna.accessories.base import Accessory, box, cyl

IN = G.CAMERA[0] / 2 + 0.35
T = 2.0
Y = (45.0, 54.0)
BASE = (42.0, 50.0, 2.0)  # y0, y1, thickness
D_PILOT = 1.8


def build() -> list[Accessory]:
    y0, y1, t = BASE
    z0 = P.T_PLATE
    part = box(-(IN + T), y0, z0, IN + T, y1, z0 + t)
    top = G.CAM_PIVOT[2] + 3.0
    for sx in (1, -1):
        lo, hi = sorted((sx * IN, sx * (IN + T)))
        part = part + box(lo, Y[0], z0, hi, Y[1], top)
    part = part - Pos(0, G.CAM_PIVOT[1], G.CAM_PIVOT[2]) * Cylinder(P.D_M2 / 2, 2 * (IN + T + 1), rotation=(0, 90, 0))
    for xy in P.CRADLE_HOLES:
        part = part - cyl(*xy, z0 - 1, z0 + t + 1, D_PILOT)
    return [
        Accessory(
            "camera_cradle",
            "Ложемент камери",
            part,
            holds=("camera",),
            bridges=3.0,
            overhang=5.0,
            hardware="2x M2x8 знизу крізь плиту; 2x M2x5 бокові гвинти камери, до встановлення оболонки",
        )
    ]
