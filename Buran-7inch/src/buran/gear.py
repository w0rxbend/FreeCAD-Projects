"""Electronics and hardware envelopes for Buran 7-inch clearance checks and renders."""

from functools import lru_cache
from math import radians

from build123d import Axis, Circle, Cylinder, Part, Plane, Pos, RectangleRounded, extrude

from buran import params as P
from buran.geometry import MIN_Z, box, cyl

ESC = (46.0, 44.5, 8.5)
ESC_Z = P.Z_FLOOR + 2.0
FC = (42.0, 40.0, 8.0)
FC_Z = ESC_Z + ESC[2] + 2.0
RX = (18.0, 13.0, 4.0)
RX_Y = -4.0
RX_Z = FC_Z + FC[2] + 0.5
VTX = (25.0, 41.0, 12.0)  # Rush Tank Max Solo class, seated on bottom plate behind clamp
VTX_Z = P.Z_ARM + 1.5
CAP = (13.0, 27.0, 30.5)  # d, length, y (across frame in front of stack, on clamp plate)
CAP_Z = P.Z_FLOOR + 1.5
GPS = (25.0, 25.0, 8.0)  # M10 GPS module mounted on top of rear dorsal fin
GPS_POS = (0.0, -68.0, 48.0)
BATTERY = (45.0, 85.0, 45.0)  # 6S 2600-3300 LiPo or 6S2P 21700
BATTERY_Y = P.STRAP_Y
PAD_T = 2.6

CAMERA = (22.0, 5.0, 9.0, 14.0, 12.0)  # w, ahead, behind, lens_d, lens_l
CAM_PIVOT = (0.0, 56.0, 24.5)
TILT = (20.0, 45.0)
EYE = (13.0, 15.0, 4.5, -4.0, 36.0)

LOLLIPOP = (30.0, 26.0, 12.0)  # stem length, head diameter, head thickness


def along(p0, d, s0: float, s1: float, dia: float) -> Part:
    o = tuple(p0[i] + s0 * d[i] for i in range(3))
    return extrude(Plane(origin=o, z_dir=d) * Circle(dia / 2), amount=s1 - s0)


def capacitor() -> Part:
    d, length, y = CAP
    return Pos(0, y, CAP_Z + d / 2) * Cylinder(d / 2, length, rotation=(0, 90, 0))


def gps() -> Part:
    gx, gy, gz = GPS
    x, y, z = GPS_POS
    return box(x - gx / 2, y - gy / 2, z, x + gx / 2, y + gy / 2, z + gz)


def camera(tilt: float = 30.0, grow: float = 0.0) -> Part:
    w, ahead, behind, lens_d, lens_l = CAMERA
    h = w / 2 + grow
    body = box(-h, -behind - grow, -h, h, ahead + grow, h)
    lens = Pos(0, ahead, 0) * Cylinder(lens_d / 2 + grow, lens_l + grow, rotation=(-90, 0, 0), align=MIN_Z)
    return (body + lens).rotate(Axis.X, tilt).translate(CAM_PIVOT)


def camera_sweep(grow: float = 0.3) -> Part:
    out = camera(TILT[0], grow)
    for a in range(int(TILT[0]) + 5, int(TILT[1]) + 1, 5):
        out += camera(a, grow)
    return out


def eye() -> Part:
    from math import cos, sin

    a = radians((TILT[0] + TILT[1]) / 2)
    ax = (0.0, cos(a), sin(a))
    rx, rz, r, d0, d1 = EYE
    o = tuple(CAM_PIVOT[i] + d0 * ax[i] for i in range(3))
    return extrude(Plane(origin=o, x_dir=(1, 0, 0), z_dir=ax) * RectangleRounded(2 * rx, 2 * rz, r), amount=d1 - d0)


def lollipop() -> Part:
    d = P.sma_dir()
    stem, head_d, head_t = LOLLIPOP
    return along(P.SMA_POS, d, 0.0, stem, 8.0) + along(P.SMA_POS, d, stem, stem + head_t, head_d)


def motor(xy) -> Part:
    top = P.Z_CLAMP + P.MOTOR_H
    return cyl(*xy, P.Z_CLAMP, top, P.MOTOR_D) + cyl(*xy, top, top + 12, 5.0)


def prop(xy) -> Part:
    return cyl(*xy, P.PROP_Z[0] + 0.5, P.PROP_Z[1] - 0.5, P.PROP_D)


def keepout(xy) -> Part:
    return cyl(*xy, P.PROP_Z[0], P.PROP_Z[1], 2 * P.PROP_KEEPOUT)


def battery() -> Part:
    w, length, h = BATTERY
    z = P.Z_TOP + PAD_T
    return box(-w / 2, BATTERY_Y - length / 2, z, w / 2, BATTERY_Y + length / 2, z + h)


def _board(size, z, y=0.0, holes: bool = False) -> Part:
    out = box(-size[0] / 2, y - size[1] / 2, z, size[0] / 2, y + size[1] / 2, z + size[2])
    if holes:
        h = P.STACK / 2
        for sx in (1, -1):
            for sy in (1, -1):
                out = out - cyl(sx * h, sy * h, z - 1, z + size[2] + 1, P.STANDOFF_D + 0.6)
    return out


@lru_cache(maxsize=1)
def build() -> dict[str, tuple[Part, str, float]]:
    out = {
        "esc": (_board(ESC, ESC_Z, holes=True), "pcb", 1.0),
        "fc": (_board(FC, FC_Z, holes=True), "pcb", 1.0),
        "rx": (_board(RX, RX_Z, RX_Y), "pcb", 1.0),
        "vtx": (_board(VTX, VTX_Z, P.VTX_Y), "pcb", 1.0),
        "camera": (camera(), "camera", 1.0),
        "capacitor": (capacitor(), "battery", 1.0),
        "gps": (gps(), "pcb", 1.0),
        "battery": (battery(), "battery", 1.0),
        "lollipop": (lollipop(), "camera", 1.0),
    }
    for q, xy in P.MOTORS.items():
        out[f"motor_{q}"] = (motor(xy), "motor", 1.0)
        out[f"prop_{q}"] = (prop(xy), "prop", 0.25)
    return out
