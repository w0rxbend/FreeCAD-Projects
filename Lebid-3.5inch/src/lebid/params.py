"""Every number that shapes Lebid. Millimetres; origin at the centre of the stack, +X right, +Y forward,
+Z up, Z = 0 the bed: the underside of the unibody.

Two printed structural parts, nothing cut from sheet:
  unibody  floor 2.5 | tub wall to Z_RIM | four swept truss arms | motor pads with collars
  canopy   a pod lofted on the tub rim, printed standing on that rim
The battery hangs under the floor, so nothing breaks the canopy's line.
"""

from math import hypot

# --- props and motors ----------------------------------------------------------------------------
PROP_D = 88.9  # 3.5 inch
PROP_MARGIN = 2.5
TIP_GAP_MIN = 13.5  # prop tip to prop tip; Bolid's 20 mm on 5.1" scaled to 3.5"
NOSE_HALF = 15.0  # everything within |x| < NOSE_HALF stays clear of every prop disc, at any y
MOTOR_D = 24.6  # 2004 bell; a 1804 is smaller
MOTOR_H = 16.0  # mount face to the top of the bell
MOTOR_HOLES = 12.0  # 12x12 M2
MOTOR_BORE = 7.0

# wide X: the smallest motor spacing that keeps the nose channel and the tip gap (analysis.layout_study)
PROP_KEEPOUT = PROP_D / 2 + PROP_MARGIN
X_M = NOSE_HALF + PROP_KEEPOUT  # 62.0
Y_M = 52.0  # (PROP_D + TIP_GAP_MIN) / 2 = 51.2, rounded up
QUADS = ("front_right", "front_left", "rear_right", "rear_left")
_SIGN = {"front_right": (1, 1), "front_left": (-1, 1), "rear_right": (1, -1), "rear_left": (-1, -1)}


def sign(quad: str) -> tuple[int, int]:
    return _SIGN[quad]


MOTORS = {q: (sign(q)[0] * X_M, sign(q)[1] * Y_M) for q in QUADS}
DIAGONAL = 2 * hypot(X_M, Y_M)

# --- heights -------------------------------------------------------------------------------------
T_FLOOR = 2.0
Z_PAD = 3.5  # motor mount face
Z_COLLAR = 7.0  # the cup round the motor's base
Z_RIM = 9.0  # top of the tub wall = bottom of the canopy
Z_ROOT = 13.0  # the arms' top where they leave the tub: they stand above the rim, beside the canopy
PROP_Z = (Z_PAD + MOTOR_H + 0.5, Z_PAD + MOTOR_H + 8.5)  # the band the blades sweep

# --- body (tub) outline: right half, nose to tail, through which a spline is drawn ---------------
BODY = [
    (0.0, 51.0),
    (10.0, 48.2),
    (14.2, 43.0),
    (14.9, 36.0),
    (16.8, 24.0),
    (19.2, 12.0),
    (19.6, 0.0),
    (19.2, -12.0),
    (17.2, -24.0),
    (14.2, -34.0),
    (11.0, -44.0),
    (6.0, -51.5),
    (0.0, -53.0),
]
T_WALL = 2.0
# the canopy's crest along its length (y, z): egg-shaped, nearly flat over the stack and steep at the
# ends, so that the ceiling inside is either a bridge or a 45 deg-plus slope, rarely in between
CREST = [(-52.6, 11.0), (-50.5, 18.0), (-47.0, 24.5), (-42.0, 29.5), (-34.0, 32.6), (-22.0, 33.8), (20.0, 34.0),
         (31.0, 33.0), (38.0, 31.0), (44.0, 27.5), (48.5, 21.0), (50.6, 12.0)]  # fmt: skip
SKIRT = 1.5  # the canopy rises straight this far above the rim before it curves in
T_CANOPY = 1.6
FULLNESS = 2.6  # superellipse exponent of the canopy's cross-section: 2 is an ellipse

# --- arms ----------------------------------------------------------------------------------------
ARM_START = (12.0, 10.0)  # where each arm's centre line starts, inside the tub (|x|, |y|)
W_ROOT = 11.0  # half width where the arm leaves the tub
W_TIP = 6.0  # half width where it meets the motor pad
U_ROOT = 10.0  # distance along the arm at which it leaves the tub
BOW = 3.5  # the arms bow outward like wings: front ones forward, rear ones back
CHORD_MIN = 2.4  # the two edge chords of the truss: never thinner than this (6 lines of a 0.4 nozzle)
F_DESIGN = 220.0  # N on the motor axis, upward, at which every chord section reaches STRENGTH
STRENGTH = 60.0  # MPa, printed PA-CF along its lines (data-sheet class value, not measured)
RIB = 2.0  # the diagonal ribs between them
BLEND = 6.0  # radius of the fillets where arm meets tub and pad
PAD_R = 15.0  # motor pad and collar outside
COLLAR_R = 13.3  # collar inside: 1.0 mm round the bell
WIRE_SLOT = 7.0

# --- stack, canopy fixing, camera ----------------------------------------------------------------
STACK = 20.0  # 20x20 M2
D_M2 = 2.3
D_PILOT = 1.8  # M2 self-taps into PA-CF
BOSS_D = 6.0
BOSS_H = 3.0
POSTS = [(13.0, 20.0), (-13.0, 20.0), (13.0, -20.0), (-13.0, -20.0)]  # canopy fixing, M2 from below
POST_D = 6.0
STRAP_X = 15.5  # the battery strap's slots through the floor, between the stack bosses
STRAP = (13.0, 2.6)  # slot length (along y) and width: a 12 mm strap
STRAP_Y = 0.0
ANTENNA = (
    -47.0,
    30.0,
    6.2,
)  # the antenna boot's socket: y of its mouth on the crest, rake back from vertical, slot length (the slot is 3.5 wide)
