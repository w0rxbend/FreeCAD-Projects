"""Every number that shapes Strizh. Millimetres; origin at the centre of the stack, +X right, +Y forward,
+Z up, Z = 0 the underside of the carbon plate.

Strizh is the Krapla 7" engine in a modern camera-drone suit: a lower, wider, faceted top shell (a
drafted side facet, a crisp bevel, a flat top), a light bar across the nose, short landing legs.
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
    (26.5, 28.0),  # wider amidships than Krapla (25 / 27): the faceted shell reads wide and low
    (29.0, 10.0),
    (29.0, -10.0),
    (26.5, -28.0),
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
VTX_Y = -45.5  # the Rush Tank Max Solo lies lengthwise in the tail, its MMCX towards the SMA (0.5 mm
# ahead of Krapla: the low faceted tail, walled to its true thickness, leaves its top back corners 12.6 mm)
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
# the top shell's cross-section is faceted, not a superellipse: a straight skirt, a side facet drafted
# FACET_DRAFT deg in up to FACET_SHOULDER of the height, a bevel, and a flat top FACET_FLAT of the half width
FACET_DRAFT = 8.0
FACET_SHOULDER = 0.62
FACET_FLAT = 0.72
SKIRT = 3.0  # the shells rise straight this far from the parting line: over the plate's edge
# crest of the top shell along its length: just above Z_FLAT amidships (a flat top, not a dome cut flat),
# then straight bevelled slopes down to the nose and the tail
CREST = [(-78.6, 7.0), (-75.0, 15.0), (-68.0, 24.0), (-58.0, 30.5), (-47.0, 34.8), (44.0, 34.8),
         (54.0, 30.0), (62.0, 22.0), (66.5, 14.0), (69.6, 7.0)]  # fmt: skip
BELLY_DEPTH = 7.0  # the belly's crest below the parting line (mirrored), before its pad window
BELLY_WINDOW = 8.0  # the TPU pad's window: the body outline this far in
Z_FOOT = -4.4  # the belly pad's and the motor feet's underside
LEG = {"h": 12.0, "r_top": 17.6, "r_bot": 13.0, "wall": 2.2, "flange": 5.0, "screw_r": 15.0}  # TPU legs under the feet
Z_LEG = Z_FOOT - LEG["h"]  # the ground: the quad stands on its four legs, the belly 12 mm up
SLEEVE = {"wire": 2.6, "crest_root": 11.5, "crest_tip": 10.5, "fullness": 3.4}  # top sleeves: wires inside
SLEEVE_LOW = {"wire": 0.0, "crest_root": 7.6, "crest_tip": 7.0, "fullness": 3.4}  # bottom sleeves, unmirrored
U_SLEEVE = 28.0  # sleeves start inside the body: each is trimmed back to the body shell's inside
POD = {"r_in": 18.2, "z_top": 11.0, "round": 1.8}  # the cup round each motor's base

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

# --- the light bar --------------------------------------------------------------------------------
# a horizontal slot across the nose under the camera's window, with a clear PETG light pipe in it and a
# short LED strip behind: half width, z of its middle, height (a stadium), the light pipe's flange
LIGHT_BAR = (12.0, 9.0, 3.2)
PIPE_FLANGE = (1.6, 1.6, 59.6)  # flange's margin round the slot, its thickness, y of its back face
