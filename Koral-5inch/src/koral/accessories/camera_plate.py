"""A soft washer either side of the camera, between it and the cheek: it damps the camera and holds its
tilt by friction when the M2 side screw is snug."""

from build123d import Circle, Pos

from koral import params as P
from koral.accessories.base import Accessory, mirror_x, prism_x

D = 17.0
X0 = 9.5 + 0.2  # the camera's side, plus a little squeeze room
T = 1.4


def build() -> list[Accessory]:
    _x, y, z = P.CAM_PIVOT
    face = Pos(y, z) * Circle(D / 2) - Pos(y, z) * Circle(P.D_M2 / 2)
    part = prism_x(face, X0, X0 + T)
    return [
        Accessory(
            "camera_plate",
            "М'яка шайба камери",
            part,
            bed=(1, 0, 0),
            qty=2,
            instances=(mirror_x(part),),
            holds=("camera",),
            notes="TPU 95A, 2 шт; між камерою й щокою, на бічний гвинт M2",
        )
    ]
