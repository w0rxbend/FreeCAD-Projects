"""The tail fin: a soft blade that plugs into the canopy's tail socket and carries the antennas.

The VTX dipole is zip-tied along the fin's raked leading edge (two slots); the receiver's two wires run
out through holes at the fin's top, left and right, 180 deg apart, in a T. Printed lying on its side,
so every hole is vertical on the bed.
"""

from build123d import Axis, Box, Cylinder, Plane, Polygon, Pos, extrude

from lebid import geometry as GEO
from lebid import params as P
from lebid.accessories.base import Accessory

T = 3.2  # the blade's thickness (X)
FIT = 0.15
LEN_OUT = 28.0  # from the socket's mouth up the rake
LEN_IN = 7.0  # into the socket


def build() -> list[Accessory]:
    (_ox, oy, oz), (_dx, dy, dz) = GEO.antenna_axis()
    bore = P.ANTENNA[2]

    def at(s, t):  # s along the outward axis, t across it (forward-up is +)
        return (oy + s * dy + t * dz, oz + s * dz - t * dy)

    w_in = bore - 2 * FIT
    outline = [
        at(-LEN_IN, -w_in / 2),
        at(-LEN_IN, w_in / 2),
        at(3.0, w_in / 2),
        at(7.0, 7.0),  # the fin's leading edge sweeps forward, then rakes back
        at(LEN_OUT, 4.0),
        at(LEN_OUT + 3.0, 0.0),
        at(LEN_OUT, -4.5),
        at(8.0, -6.0),
        at(3.0, -w_in / 2),
    ]
    blade = extrude(
        Plane(origin=(-T / 2, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * Polygon(*outline, align=None), amount=T
    )
    part = blade
    # zip-tie slots for the VTX antenna, and the receiver's T hole, all along X
    for s in (11.0, 21.0):
        y, z = at(s, 1.0)
        part = part - Pos(0, y, z) * Box(T + 2, 3.2, 1.4).rotate(Axis.X, -P.ANTENNA[1])
    y, z = at(LEN_OUT - 1.5, 0.0)
    part = part - Pos(0, y, z) * Cylinder(0.8, T + 2, rotation=(0, 90, 0))
    return [
        Accessory(
            "antenna_boot",
            "Хвостовий плавник з антенами",
            part,
            bed=(1, 0, 0),
            holds=("canopy",),
            notes="TPU 95A; вставити в паз хвоста канопі; антену VTX — стяжками вздовж ребра, проводи RX — в отвір угорі",  # noqa: E501
        )
    ]
