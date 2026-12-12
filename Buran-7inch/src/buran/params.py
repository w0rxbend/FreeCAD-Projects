"""Every dimension that shapes Buran 7-inch (Aerospace Orbiter).

Millimetres; origin at the centre of the 30.5 stack, +X right, +Y forward, +Z up,
Z = 0 the underside of the bottom carbon plate.
"""

from math import atan2, cos, hypot, radians, sin, sqrt

# --- props, layout and motors -------------------------------------------------------------------
PROP_D = 177.8  # 7 inch
PROP_MARGIN = 2.5
TIP_GAP_MIN = 25.0
WHEELBASE = 300.0
MOTOR_D = 34.0  # 2806.5 / 2807
MOTOR_H = 20.0
MOTOR_HOLES = (16.0, 19.0)  # 16x16 and 19x19 M3 slots
MOTOR_BORE = 7.0

QUADS = ("front_right", "front_left", "rear_right", "rear_left")
_SIGN = {"front_right": (1, 1), "front_left": (-1, 1), "rear_right": (1, -1), "rear_left": (-1, -1)}

U_MOTOR = WHEELBASE / 2
_A = U_MOTOR / sqrt(2)
MOTORS = {q: (_SIGN[q][0] * _A, _SIGN[q][1] * _A) for q in QUADS}
PROP_KEEPOUT = PROP_D / 2 + PROP_MARGIN


def sign(quad: str) -> tuple[int, int]:
    return _SIGN[quad]


def arm_dir(quad: str) -> tuple[float, float]:
    mx, my = MOTORS[quad]
    d = hypot(mx, my)
    return mx / d, my / d


def arm_angle(quad: str) -> float:
    dx, dy = arm_dir(quad)
    return atan2(dy, dx)


def arm_len(quad: str) -> float:
    mx, my = MOTORS[quad]
    return hypot(mx, my)


def on_arm(quad: str, u: float, v: float = 0.0) -> tuple[float, float]:
    dx, dy = arm_dir(quad)
    return (u * dx - v * dy, u * dy + v * dx)


# --- vertical stackup (sandwich-clamped 6 mm replaceable arms) ----------------------------------
T_BOTTOM = 2.5
T_ARM = 6.0
T_CLAMP = 2.0
T_DECK = 2.0

Z_BOTTOM = 0.0
Z_ARM = Z_BOTTOM + T_BOTTOM  # 2.5
Z_CLAMP = Z_ARM + T_ARM  # 8.5
Z_FLOOR = Z_CLAMP + T_CLAMP  # 10.5 (electronics bay floor over clamped roots)
BAY_H = 28.0
Z_DECK = Z_FLOOR + BAY_H  # 38.5
Z_TOP = Z_DECK + T_DECK  # 40.5
PROP_Z = (Z_CLAMP + MOTOR_H + 0.5, Z_CLAMP + MOTOR_H + 8.5)

# --- carbon skeleton outlines -------------------------------------------------------------------
BODY_HALF = [
    (0.0, 76.0),
    (18.0, 72.0),
    (26.0, 56.0),
    (34.0, 35.0),
    (34.0, -35.0),
    (25.0, -54.0),
    (22.0, -78.0),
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
    (19.8, -58.0),
    (15.0, -63.0),
    (0.0, -64.0),
]

BODY_ROUND = 3.0
ROOT_GAP = 1.0  # interlocking clearance between adjacent arm roots
U_CLAMP = 48.0  # outer edge of the double-shear sandwich clamp
U_BOLT = 36.0  # dedicated outer M3 clamp bolt along each arm
W_CLAMP = 25.0  # arm width at clamp exit
W_MIN = 15.0  # arm width at motor pad
PAD_D = 38.0
STRENGTH = 600.0  # MPa woven carbon
E_CARBON = 60_000.0  # MPa


def arm_width(u: float) -> float:
    """Stress-matched linear taper from clamp exit to motor pad."""
    if u <= U_CLAMP:
        return W_CLAMP
    return max(W_MIN, W_CLAMP * (U_MOTOR - u) / (U_MOTOR - U_CLAMP))


# --- fasteners and hardware holes ---------------------------------------------------------------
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

VTX_Y = -58.5  # behind clamp plate: sits directly on bottom plate with 36 mm bay headroom
VTX_TRAY_HOLES = [(8.0, -42.0), (-8.0, -42.0), (8.0, -75.0), (-8.0, -75.0)]
CRADLE_HOLES = [(7.0, 50.0), (-7.0, 50.0)]
CAP_HOLES = [(sx * 6.0, 30.5 + sy * 3.8) for sx in (1, -1) for sy in (1, -1)]
FIN_HOLES = [(7.5, -80.5), (-7.5, -80.5)]

STRAP_X = 16.5
STRAP = (18.0, 3.0)
STRAP_Y = -6.0

# --- orbiter case & landing gear ----------------------------------------------------------------
GAP = 0.35
WALL = 1.8
Z_SPLIT = Z_ARM + 2.5  # 5.0 mm waist seam
Z_BELLY = -4.0
Z_GROUND = -18.0  # underside of the four aerospace ski-feet (14 mm belly clearance)
SMA_POS = (0.0, -82.0, 56.0)
SMA_RAKE_DEG = 35.0


def sma_dir() -> tuple[float, float, float]:
    r = radians(SMA_RAKE_DEG)
    return (0.0, -cos(r), sin(r))
