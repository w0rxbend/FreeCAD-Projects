"""Parameters for Komet 7" (Teardrop Speedster Monocoque).

Millimetres; origin at stack centre, +X right, +Y forward, +Z up."""

from math import cos, hypot, radians, sin

LAYOUT = "stretched_x"
PROP_D = 177.8
PROP_MARGIN = 2.5
TIP_GAP_MIN = 25.0
WHEELBASE = 306.9
MOTOR_D = 34.0
MOTOR_H = 20.0
MOTOR_HOLES = (16.0, 19.0)
MOTOR_BORE = 7.0

QUADS = ("front_right", "front_left", "rear_right", "rear_left")
_SIGN = {"front_right": (1, 1), "front_left": (-1, 1), "rear_right": (1, -1), "rear_left": (-1, -1)}
MOTORS = {
    "front_right": (107.0, 110.0),
    "front_left": (-107.0, 110.0),
    "rear_right": (107.0, -110.0),
    "rear_left": (-107.0, -110.0),
}
PROP_KEEPOUT = PROP_D / 2 + PROP_MARGIN


def sign(quad: str) -> tuple[int, int]:
    return _SIGN[quad]


def arm_len(quad: str) -> float:
    mx, my = MOTORS[quad]
    return hypot(mx, my)


U_MOTOR = max(arm_len(q) for q in QUADS)


def arm_dir(quad: str) -> tuple[float, float]:
    mx, my = MOTORS[quad]
    L = hypot(mx, my)
    return mx / L, my / L


def on_arm(quad: str, u: float, v: float = 0.0) -> tuple[float, float]:
    dx, dy = arm_dir(quad)
    return (u * dx - v * dy, u * dy + v * dx)


ARCH = "unibody"
T_PLATE = 6.0
T_ARM = T_PLATE
T_DECK = 2.0

Z_BOTTOM = 0.0
Z_ARM = 0.0
Z_CLAMP = T_PLATE
Z_FLOOR = T_PLATE
BAY_H = 28.0
Z_DECK = Z_FLOOR + BAY_H
Z_TOP = Z_DECK + T_DECK
Z_SPLIT = T_PLATE / 2
PROP_Z = (T_PLATE + MOTOR_H + 0.5, T_PLATE + MOTOR_H + 8.5)

BODY_HALF = [
    (0.0, 76.0),
    (18.0, 72.0),
    (25.5, 56.0),
    (34.0, 35.0),
    (34.0, -35.0),
    (24.5, -54.0),
    (21.5, -78.0),
    (14.0, -84.0),
    (0.0, -86.0),
]
CLAMP_HALF = [
    (0.0, 38.5),
    (26.0, 38.0),
    (34.0, 34.0),
    (34.0, -34.0),
    (26.0, -35.5),
    (0.0, -35.5),
]
DECK_HALF = [
    (0.0, 34.0),
    (20.0, 32.0),
    (23.5, 18.0),
    (23.5, -24.0),
    (19.6, -58.0),
    (15.0, -63.0),
    (0.0, -64.0),
]

BODY_ROUND = 3.0
U_CLAMP = 46.0
W_CLAMP = 25.0
W_MIN = 14.0
PAD_D = 38.0
STRENGTH = 600.0
E_CARBON = 60_000.0


def arm_width(u: float) -> float:
    if u <= U_CLAMP:
        return W_CLAMP
    return max(W_MIN, W_CLAMP * (U_MOTOR - u) / (U_MOTOR - U_CLAMP))


STACK = 30.5
D_M3 = 3.2
D_M2 = 2.2
STANDOFF_D = 5.0
STACK_STANDOFFS = [
    (15.25, 15.25),
    (-15.25, 15.25),
    (15.25, -15.25),
    (-15.25, -15.25),
]
REAR_STANDOFFS = [
    (15.8, -56.0),
    (-15.8, -56.0),
]
STANDOFFS = STACK_STANDOFFS + REAR_STANDOFFS

VTX_Y = -58.5
VTX_TRAY_HOLES = [(8.0, -42.0), (-8.0, -42.0), (8.0, -75.0), (-8.0, -75.0)]
CRADLE_HOLES = [(7.0, 50.0), (-7.0, 50.0)]
CAP_HOLES = [(sx * 6.0, 30.5 + sy * 3.8) for sx in (1, -1) for sy in (1, -1)]
TAIL_HOLES = [(7.5, -80.5), (-7.5, -80.5)]

STRAP_X = 16.5
STRAP = (18.0, 3.0)
STRAP_Y = -6.0

GAP = 0.35
WALL = 1.8
Z_BELLY = -3.8
Z_GROUND = -16.0
MASS_LIMIT = 215.0
HAS_GPS = False
HAS_GOPRO = False
SMA_POS = (0.0, -82.0, Z_TOP + 16.0)
SMA_RAKE_DEG = 35.0


def sma_dir() -> tuple[float, float, float]:
    r = radians(SMA_RAKE_DEG)
    return (0.0, -cos(r), sin(r))
