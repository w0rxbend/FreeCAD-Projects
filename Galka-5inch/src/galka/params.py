"""Every number that shapes Galka. Millimetres; origin at the centre of the stack, +X right, +Y forward,
+Z up, Z = 0 the underside of the carbon plate.

The skeleton is carbon: one 5 mm plate (body, four arms, motor pads) and a 2 mm deck on four standoffs.
Everything you see is printed: the plate's mid-plane Z_MID is the parting line, and every shell sits on
it, the upper ones from above, the lower ones from below, each printed standing on that rim.
"""

from math import sqrt

# --- props and motors ----------------------------------------------------------------------------
PROP_D = 129.5  # 5.1 inch
PROP_MARGIN = 2.5
TIP_GAP_MIN = 20.0
WHEELBASE = 225.0  # analysis.wheelbase_study(): the smallest round size the pebble clears
MOTOR_D = 28.0  # 2207 / 2306 bell
MOTOR_H = 17.0
MOTOR_HOLES = 16.0  # 16x16 M3
MOTOR_BORE = 7.0

QUADS = ("front_right", "front_left", "rear_right", "rear_left")
_SIGN = {"front_right": (1, 1), "front_left": (-1, 1), "rear_right": (1, -1), "rear_left": (-1, -1)}


def sign(quad: str) -> tuple[int, int]:
    return _SIGN[quad]


def arm_dir(quad: str) -> tuple[float, float]:
    sx, sy = _SIGN[quad]
    return sx / sqrt(2), sy / sqrt(2)


def on_arm(quad: str, u: float, v: float = 0.0) -> tuple[float, float]:
    """A point u along the arm from the centre and v to its left."""
    dx, dy = arm_dir(quad)
    return (u * dx - v * dy, u * dy + v * dx)


U_MOTOR = WHEELBASE / 2
MOTORS = {q: on_arm(q, U_MOTOR) for q in QUADS}
PROP_KEEPOUT = PROP_D / 2 + PROP_MARGIN

# --- heights -------------------------------------------------------------------------------------
T_PLATE = 5.0
Z_MID = T_PLATE / 2  # the parting line of every shell
T_DECK = 2.0
Z_DECK = 30.0  # underside of the deck; standoffs from the plate's top to here
Z_FLAT = Z_DECK + T_DECK  # the top shell is flush with the deck
PROP_Z = (T_PLATE + MOTOR_H + 0.5, T_PLATE + MOTOR_H + 8.5)

# --- carbon plate --------------------------------------------------------------------------------
# the body, right half, nose to tail (a spline is drawn through these)
BODY = [
    (0.0, 64.0),
    (8.5, 61.5),
    (13.5, 55.0),
    (18.0, 43.0),
    (22.5, 25.0),
    (24.0, 8.0),
    (24.0, -8.0),
    (22.5, -25.0),
    (19.0, -42.0),
    (14.5, -54.0),
    (8.5, -62.0),
    (0.0, -65.0),
]
U_CLAMP = 34.0  # where the arm leaves the body
W_CLAMP = 20.0
W_MIN = 12.0
PAD_D = 32.0
BLEND = 2.0  # small: the shells' skirts must cover the plate's inside corners
STRENGTH = 600.0  # MPa, woven carbon
E_CARBON = 60_000.0


def arm_width(u: float) -> float:
    """Fully stressed taper: width follows the bending moment F (U_MOTOR - u) down to W_MIN."""
    if u <= U_CLAMP:
        return W_CLAMP
    return max(W_MIN, W_CLAMP * (U_MOTOR - u) / (U_MOTOR - U_CLAMP))


STACK = 30.5  # M3
STANDOFFS = [(13.0, 25.0), (-13.0, 25.0), (13.0, -27.0), (-13.0, -27.0)]
STANDOFF_D = 5.0
D_M3 = 3.2
D_M2 = 2.2
VTX_Y = -43.0
VTX_HOLES = 20.0  # M2, a 'lite' digital air unit (25 x 25) on nylon spacers on the plate's tail
CRADLE_HOLES = [(6.0, 42.0), (-6.0, 42.0)]  # the camera cradle, M2

# --- deck ----------------------------------------------------------------------------------------
DECK_INSET = 1.8  # the deck is the top shell's flat, this far in (GAP + the rebate's wall)
DECK_MIN = 8.0  # half width below which the deck stops: the shell closes over nose and tail
DECK_Y1 = 37.0  # and it stops short of the camera's sweep
STRAP_X = 14.0
STRAP = (24.0, 2.6)  # slot length, width
STRAP_Y = -5.0

# --- shells --------------------------------------------------------------------------------------
GAP = 0.3  # shell to carbon
T_SHELL = 1.3
FULLNESS = 2.8  # superellipse exponent of the body shells' cross-sections
SKIRT = 3.0  # the shells rise straight this far from the parting line: over the plate's edge
# crest of the top shell along its length before it is cut flat at Z_FLAT: high, so the flat is wide
CREST = [(-66.6, 7.0), (-62.0, 18.0), (-54.0, 28.0), (-42.0, 36.0), (-24.0, 40.5), (22.0, 40.5), (40.0, 35.5),
         (52.0, 28.0), (60.0, 19.0), (65.6, 7.0)]  # fmt: skip
BELLY_DEPTH = 7.0  # the belly's crest below the parting line (mirrored), before its pad window
BELLY_WINDOW = 8.0  # the TPU pad's window: the body outline this far in
Z_FOOT = -4.4  # the belly pad's and the motor feet's underside: the quad stands on five points
SLEEVE = {"wire": 2.6, "crest_root": 11.5, "crest_tip": 10.5, "fullness": 3.4}  # top sleeves: wires inside
SLEEVE_LOW = {"wire": 0.0, "crest_root": 7.6, "crest_tip": 7.0, "fullness": 3.4}  # bottom sleeves, unmirrored
U_SLEEVE = 26.0  # sleeves start inside the body: each is trimmed back to the body shell's inside
POD = {"r_in": 15.2, "z_top": 10.5, "round": 1.6}  # the cup round each motor's base
