"""The receiver's antenna tube: TPU, pushed up from inside the keel through the deck's tail; its collar
stops it under the deck. The antenna's coax runs up its bore; the tube rakes back and bends on a hit."""

from build123d import Circle, Plane, extrude

from koral import geometry as GEO
from koral import params as P
from koral.accessories.base import Accessory, cyl

LENGTH = 52.0
COLLAR = (9.0, 2.0)
BORE = 2.2


def build() -> list[Accessory]:
    (x, y, _z), d = GEO.tube_axis()
    start = (x - d[0] * P.T_DECK / d[2], y - d[1] * P.T_DECK / d[2], -P.T_DECK - 0.5)
    stem = extrude(Plane(origin=start, z_dir=d) * Circle(P.D_TUBE / 2), amount=LENGTH)
    collar = cyl(start[0], start[1], -P.T_DECK - COLLAR[1], -P.T_DECK, COLLAR[0])
    low = (start[0] - d[0] * 3, start[1] - d[1] * 3, start[2] - d[2] * 3)
    bore = extrude(Plane(origin=low, z_dir=d) * Circle(BORE / 2), amount=LENGTH + 6)
    part = stem + collar - bore
    return [
        Accessory(
            "antenna_tube",
            "Трубка антени приймача",
            part,
            bed=(0, 0, -1),
            notes="TPU 95A; знизу крізь деку хвоста, комірець під декою; коаксіал антени ELRS усередині",
        )
    ]
