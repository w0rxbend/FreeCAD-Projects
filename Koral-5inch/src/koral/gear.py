"""What the frame carries, as envelopes for the clearance checks and the pictures: published outer sizes
of common 5" parts, rounded up; not any one product."""

from functools import lru_cache
from math import cos, radians, sin

from build123d import Axis, Cylinder, Part, Plane, Pos, RectangleRounded, extrude

from koral import params as P
from koral.geometry import MIN_Z, box, cyl

FC = (42.0, 40.0, 8.0)  # 30.5 FC class F405 V4 (41.6 x 39.4 x 7.8)
FC_Z = P.Z_BOSS - 0.5  # top of the FC: it hangs under the bosses on its grommets
ESC = (46.0, 44.5, 8.5)  # 30.5 4-in-1 class BLS 55A (45.6 x 44 x 8.1)
ESC_Z = FC_Z - FC[2] - 2.0  # top of the ESC
VTX = (29.0, 29.0, 10.0)  # a 20x20 VTX: analog, or a digital "lite" board with its heat sink
VTX_Z = P.Z_VTX_BOSS - 0.5
RX = (18.0, 13.0, 4.0)  # ELRS receiver, on the belly under the VTX
RX_Y = P.VTX_Y - 2.0
BATTERY = (35.0, 75.0, 35.0)  # 6S 1100-1300 mAh
BATTERY_Y = P.STRAP_Y
PAD_T = 2.0
CAMERA = (19.0, 5.0, 8.0, 14.0, 12.0)  # 19 mm micro: width, body ahead of / behind the screws, lens d, length
TILT = P.TILT
CAM_PIVOT = P.CAM_PIVOT
EYE = (10.6, 13.5, 4.5, -3.0, 40.0)  # the nose's window: half width, half height, corner radius, from / to
SMA_BODY = (8.0, 15.0)  # the bulkhead under the deck: diameter, length
XT60_PLUG = 9.0  # the mating plug, behind the pocket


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
    return cyl(*xy, 0.0, P.MOTOR_H, P.MOTOR_D) + cyl(*xy, P.MOTOR_H, P.MOTOR_H + 12, 5.0)


def bell(xy) -> Part:
    return cyl(*xy, 0.8, P.MOTOR_H, P.MOTOR_D + 0.6)


def prop(xy) -> Part:
    return cyl(*xy, P.PROP_Z[0] + 0.5, P.PROP_Z[1] - 0.5, P.PROP_D)


def keepout(xy) -> Part:
    return cyl(*xy, P.PROP_Z[0], P.PROP_Z[1], 2 * P.PROP_KEEPOUT)


def battery() -> Part:
    w, length, h = BATTERY
    return box(-w / 2, BATTERY_Y - length / 2, PAD_T, w / 2, BATTERY_Y + length / 2, PAD_T + h)


def _board(size, z_top, y=0.0) -> Part:
    return box(-size[0] / 2, y - size[1] / 2, z_top - size[2], size[0] / 2, y + size[1] / 2, z_top)


def xt60() -> Part:
    w, h, length = P.XT60
    y1 = P.XT60_Y
    body = box(-w / 2 + 0.2, y1 - length + 0.2, -P.T_DECK - h + 0.2, w / 2 - 0.2, y1 - 0.2, -P.T_DECK - 0.2)
    return body + box(-w / 2 + 1, y1 - length - XT60_PLUG, -P.T_DECK - h + 1, w / 2 - 1, y1 - length, -P.T_DECK - 1)


def sma() -> Part:
    d, length = SMA_BODY
    x, y = P.SMA
    return cyl(x, y, -P.T_DECK - length, -P.T_DECK - 3.2, d) + cyl(x, y, 0.0, 9.0, 6.4)


def stack_bolts() -> Part:
    """The four M3 bolts: from under the ESC up through it and the FC into the inserts."""
    out = None
    for sx in (1, -1):
        for sy in (1, -1):
            c = cyl(sx * P.STACK / 2, sy * P.STACK / 2, ESC_Z - ESC[2] - 3.0, -P.T_DECK - 0.5, 3.0)
            out = c if out is None else out + c
    return out


@lru_cache(maxsize=1)
def build() -> dict[str, tuple[Part, str, float]]:
    out = {
        "esc": (_board(ESC, ESC_Z), "pcb", 1.0),
        "fc": (_board(FC, FC_Z), "pcb", 1.0),
        "vtx": (_board(VTX, VTX_Z, P.VTX_Y), "pcb", 1.0),
        "rx": (_board(RX, P.Z_KEEL + RX[2], RX_Y), "pcb", 1.0),
        "camera": (camera(), "camera", 1.0),
        "battery": (battery(), "battery", 1.0),
        "xt60": (xt60(), "xt60", 1.0),
        "sma": (sma(), "metal", 1.0),
    }
    for q, xy in P.MOTORS.items():
        out[f"motor_{q}"] = (motor(xy), "motor", 1.0)
        out[f"prop_{q}"] = (prop(xy), "prop", 0.25)
    return out
