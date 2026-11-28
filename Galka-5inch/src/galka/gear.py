"""What the frame carries, as envelopes for the clearance checks and the pictures: common published
outer sizes of 5" class parts, rounded up, not any one product."""

from functools import lru_cache
from math import cos, radians, sin

from build123d import Axis, Cylinder, Part, Plane, Pos, RectangleRounded, extrude

from galka import params as P
from galka.geometry import MIN_Z, box, cyl

ESC = (38.0, 38.0, 6.0)  # 4-in-1, 30.5 holes, on gummies
ESC_Z = P.T_PLATE + 2.0
FC = (36.0, 36.0, 6.0)
FC_Z = ESC_Z + ESC[2] + 2.0
RX = (11.0, 16.0, 3.0)  # a small ELRS receiver, on top of the FC
RX_Y = -8.0
RX_Z = FC_Z + FC[2] + 1.0
VTX = (25.0, 25.0, 8.0)  # a "lite" digital air unit with its heat sink, on 2 mm nylon spacers in the tail
VTX_Z = P.T_PLATE + 2.0
BATTERY = (35.0, 75.0, 35.0)  # 6S 1100-1300 mAh
BATTERY_Y = P.STRAP_Y
PAD_T = 1.6
CAMERA = (19.0, 5.0, 7.0, 14.0, 11.0)  # width, body ahead of / behind the side screws, lens diameter, length
CAM_PIVOT = (0.0, 47.0, 19.5)
TILT = (20.0, 45.0)
EYE = (11.0, 15.5, 5.0, -3.0, 30.0)  # the nose's window: half width, half height, corner radius, from / to


def camera(tilt: float = 30.0, grow: float = 0.0, lens_extra: float = 0.0) -> Part:
    w, ahead, behind, lens_d, lens_l = CAMERA
    h = w / 2 + grow
    body = box(-h, -behind - grow, -h, h, ahead + grow, h)
    lens = Pos(0, ahead, 0) * Cylinder(lens_d / 2 + grow, lens_l + grow + lens_extra, rotation=(-90, 0, 0), align=MIN_Z)
    return (body + lens).rotate(Axis.X, tilt).translate(CAM_PIVOT)


def camera_sweep(grow: float = 0.3) -> Part:
    out = camera(TILT[0], grow)
    for a in range(int(TILT[0]) + 5, int(TILT[1]) + 1, 5):
        out += camera(a, grow)
    return out


def eye() -> Part:
    """The nose's window: a rounded-rectangle tunnel along the camera's middle tilt."""
    a = radians((TILT[0] + TILT[1]) / 2)
    ax = (0.0, cos(a), sin(a))
    rx, rz, r, d0, d1 = EYE
    o = tuple(CAM_PIVOT[i] + d0 * ax[i] for i in range(3))
    return extrude(Plane(origin=o, x_dir=(1, 0, 0), z_dir=ax) * RectangleRounded(2 * rx, 2 * rz, r), amount=d1 - d0)


def motor(xy) -> Part:
    top = P.T_PLATE + P.MOTOR_H
    return cyl(*xy, P.T_PLATE, top, P.MOTOR_D) + cyl(*xy, top, top + 12, 5.0)


def bell(xy) -> Part:
    return cyl(*xy, P.T_PLATE + 0.8, P.T_PLATE + P.MOTOR_H, P.MOTOR_D + 0.6)


def prop(xy) -> Part:
    return cyl(*xy, P.PROP_Z[0] + 0.5, P.PROP_Z[1] - 0.5, P.PROP_D)


def keepout(xy) -> Part:
    return cyl(*xy, P.PROP_Z[0], P.PROP_Z[1], 2 * P.PROP_KEEPOUT)


def battery() -> Part:
    w, length, h = BATTERY
    z = P.Z_FLAT + PAD_T
    return box(-w / 2, BATTERY_Y - length / 2, z, w / 2, BATTERY_Y + length / 2, z + h)


def _board(size, z, y=0.0) -> Part:
    return box(-size[0] / 2, y - size[1] / 2, z, size[0] / 2, y + size[1] / 2, z + size[2])


@lru_cache(maxsize=1)
def build() -> dict[str, tuple[Part, str, float]]:
    out = {
        "esc": (_board(ESC, ESC_Z), "pcb", 1.0),
        "fc": (_board(FC, FC_Z), "pcb", 1.0),
        "rx": (_board(RX, RX_Z, RX_Y), "pcb", 1.0),
        "vtx": (_board(VTX, VTX_Z, P.VTX_Y), "pcb", 1.0),
        "camera": (camera(), "camera", 1.0),
        "battery": (battery(), "battery", 1.0),
    }
    for q, xy in P.MOTORS.items():
        out[f"motor_{q}"] = (motor(xy), "motor", 1.0)
        out[f"prop_{q}"] = (prop(xy), "prop", 0.25)
    return out
