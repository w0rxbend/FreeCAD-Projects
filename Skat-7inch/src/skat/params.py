"""Every number that shapes Skat. Millimetres; origin at the centre of the stack, +X right, +Y forward,
+Z up, Z = 0 the underside of the carbon plate.

A 7" long-range frame sized round a 30.5 stack, an analog VTX (Rush Tank Max Solo class) with one SMA
pigtail and one lollipop, a 19-22 mm analog camera, a receiver and a big capacitor.
The skeleton is carbon: one 5 mm plate (body, four arms, motor pads) and a 2 mm deck on four standoffs.
Everything you see is printed: the plate's mid-plane Z_MID is the parting line, and every shell sits on
it, the upper ones from above, the lower ones from below, each printed standing on that rim.
"""

from math import sqrt

# --- props and motors ----------------------------------------------------------------------------
PROP_D = 177.8  # 7 inch
PROP_MARGIN = 2.5
TIP_GAP_MIN = 25.0
WHEELBASE = 290.0  # analysis.wheelbase_study(): the smallest round size the pebble clears
MOTOR_D = 34.0  # 2806.5 / 2807 bell
MOTOR_H = 20.0
MOTOR_HOLES = (16.0, 19.0)  # 16x16 and 19x19 M3: one slot each corner takes both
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
Z_DECK = 32.0  # underside of the deck; standoffs from the plate's top to here
Z_FLAT = Z_DECK + T_DECK  # the top shell is flush with the deck
PROP_Z = (T_PLATE + MOTOR_H + 0.5, T_PLATE + MOTOR_H + 8.5)

# --- carbon plate --------------------------------------------------------------------------------
# the body, right half, nose to tail (a spline is drawn through these)
BODY = [
    (0.0, 68.0),
    (9.5, 65.5),
    (16.5, 59.0),
    (20.0, 47.0),
    (25.0, 28.0),
    (27.0, 10.0),
    (27.0, -10.0),
    (25.0, -28.0),
    (21.5, -46.0),
    (17.0, -60.0),
    (12.0, -70.0),
    (0.0, -77.0),
]
U_CLAMP = 40.0  # where the arm leaves the body
W_CLAMP = 24.0
W_MIN = 14.0
PAD_D = 38.0
BLEND = 2.0  # small: the shells' skirts must cover the plate's inside corners
STRENGTH = 600.0  # MPa, woven carbon
E_CARBON = 60_000.0


def arm_width(u: float) -> float:
    """Fully stressed taper: width follows the bending moment F (U_MOTOR - u) down to W_MIN."""
    if u <= U_CLAMP:
        return W_CLAMP
    return max(W_MIN, W_CLAMP * (U_MOTOR - u) / (U_MOTOR - U_CLAMP))


STACK = 30.5  # M3
STANDOFFS = [
    (15.25, 15.25),
    (-15.25, 15.25),
    (15.25, -15.25),
    (-15.25, -15.25),
]  # through the stack: the tail is the VTX's
STANDOFF_D = 5.0
D_M3 = 3.2
D_M2 = 2.2
VTX_Y = -46.0  # the Rush Tank Max Solo lies lengthwise in the tail, its MMCX towards the SMA
VTX_TRAY_HOLES = [(11.5, -29.0), (-11.5, -29.0), (8.5, -63.0), (-8.5, -63.0)]  # its printed tray, M2
CRADLE_HOLES = [(6.0, 45.0), (-6.0, 45.0)]  # the camera cradle, M2
CAP_HOLES = [(sx * 5.5, 31.0 + sy * 6.0) for sx in (1, -1) for sy in (1, -1)]  # its cradle, M2, under the walls

# --- deck ----------------------------------------------------------------------------------------
DECK_INSET = 1.8  # the deck is the top shell's flat, this far in (GAP + the rebate's wall)
DECK_MIN = 8.0  # half width below which the deck stops: the shell closes over nose and tail
DECK_Y1 = 40.0  # and it stops short of the camera's sweep
STRAP_X = 15.0
STRAP = (14.0, 2.6)  # slot length, width: a 12 mm strap, clear of the deck's screws
STRAP_Y = -3.0

# --- shells --------------------------------------------------------------------------------------
GAP = 0.3  # shell to carbon
T_SHELL = 1.3
FULLNESS = 2.8  # superellipse exponent of the body shells' cross-sections
SKIRT = 3.0  # the shells rise straight this far from the parting line: over the plate's edge
# the top shell's ridge along its length (the virtual apex of its faceted sections) before it is cut flat
# at Z_FLAT: high in the middle, so the flat is wide enough for the deck; nose and tail keep a sharp ridge
CREST = [(-78.6, 7.0), (-74.0, 24.0), (-64.0, 37.0), (-48.0, 58.0), (-30.0, 70.0), (24.0, 70.0), (40.0, 62.0),
         (54.0, 46.0), (64.0, 31.0), (69.6, 7.0)]  # fmt: skip
CHINE = (0.20, 9.0, 0.45)  # the chine: flares out by this share of the half width, at most this high above
# the skirt and this share of the way up to the ridge; from there the side leans in to the flat or the ridge
BELLY_DEPTH = 7.0  # the belly's crest below the parting line (mirrored), before its pad window
BELLY_WINDOW = 8.0  # the TPU pad's window: the body outline this far in
Z_FOOT = -4.4  # the belly pad's underside
Z_LEG = -30.0  # the end of each printed leg; its TPU boot adds 1.6: the quad stands on four legs alone
# top sleeves: a gable with a sharp crest, swept down from a tall root (the manta's wing) to the pod; the
# motor wires run inside under a flat the printer bridges
SLEEVE = {"wire": 2.6, "crease": True, "crest_root": 22.0, "crest_tip": 13.0, "eave_root": 9.0, "eave_tip": 7.8,
          "sweep": 2.0, "bridge_half": 5.0}  # fmt: skip
SLEEVE_LOW = {"wire": 0.0, "crest_root": 7.6, "crest_tip": 7.0, "fullness": 3.4}  # bottom sleeves, unmirrored
U_SLEEVE = 28.0  # sleeves start inside the body: each is trimmed back to the body shell's inside
POD = {"r_in": 18.2, "z_top": 13.2, "round": 1.8}  # the cup round each motor's base

# --- antennas and air --------------------------------------------------------------------------------
# the VTX's SMA bulkhead in the tail: y, rake up from level (45 deg: the lollipop clears the props), bore,
# boss diameter, boss proud
SMA = (-71.0, 45.0, 6.6, 12.0, 3.0)
RX_TUBES = (
    (8.0, -63.0),
    (0.35, -0.5, 0.79),
    4.2,
)  # where the receiver's two antenna tubes leave the shell (x mirrored)
GRILLE = (-63.0, -48.0, 8.0, 2.2, 4.0)  # over the VTX's fan: y0, y1, half width, hole d, pitch
