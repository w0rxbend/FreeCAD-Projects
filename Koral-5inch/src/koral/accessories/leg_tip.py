"""A soft sock on each foot: the only thing that touches the ground.

TPU, pulled over the foot's last few millimetres (0.1 mm round the shin: a slip fit, a drop of CA holds
it for good). It also closes the hollow shin's open end. Printed sole down: the sole is flat, its edge a
45 deg chamfer, the inside opens upward.
"""

from build123d import Pos, SlotOverall, loft

from koral import geometry as GEO
from koral import params as P
from koral.accessories.base import Accessory, place

H = 5.5  # up the shin from the foot; stops under the chord where it joins the shin
WALL = 1.6
FIT = 0.1
CHAMFER = 1.0


def _slot(z: float, grow: float, size_z: float | None = None):
    """The shin's section at size_z (default z), grown by `grow`, placed at height z."""
    hl, hw = GEO.shin_half(z if size_z is None else size_z)
    return Pos(GEO.shin_r(z if size_z is None else size_z), 0, z) * SlotOverall(2 * (hl + grow), 2 * (hw + grow))


def build() -> list[Accessory]:
    z0, z1 = P.Z_GROUND, P.Z_FOOT + H
    sole = _slot(z0, WALL - CHAMFER, P.Z_FOOT)
    edge = _slot(z0 + CHAMFER, WALL, P.Z_FOOT)
    outer = loft([sole, edge, _slot(z1, WALL)], ruled=True)
    inner = loft([_slot(P.Z_FOOT, FIT), _slot(z1 + 0.5, FIT)])
    local = outer - inner
    parts = [place(local, q) for q in P.QUADS]
    return [
        Accessory(
            "leg_tip",
            "М'який наконечник ноги",
            parts[0],
            qty=4,
            instances=tuple(parts[1:]),
            notes="TPU 95A, 4 шт; натягнути на ногу, крапля CA; підошва вниз на столі",
        )
    ]
