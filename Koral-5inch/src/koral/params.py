"""Every number that shapes Koral. Millimetres. Origin at the centre of the stack, +X right, +Y forward,
+Z up; Z = 0 is the flat top of the unibody: the deck the battery sits on and the faces the motors sit on.

The unibody prints upside down on that flat top. Everything structural hangs below it and grows up
from the bed in the printer:
  deck + arm flanges + motor pads   one flat plate, Z -3..0 (pads -5..0)
  keel                              the stack bay's walls, down to Z_KEEL, closed by the belly plate
  web + bead + shin                 under each arm: a perforated web, a round chord that arches from the
                                    keel to the leg, and a tapered shin that ends in a foot under the motor
"""

from math import hypot, sqrt

# --- props and motors ----------------------------------------------------------------------------
PROP_D = 129.5  # 5.1 inch
PROP_MARGIN = 2.5
PROP_KEEPOUT = PROP_D / 2 + PROP_MARGIN
TIP_GAP = 27.5  # prop tip to prop tip, both ways (true X)
MOTOR_D = 29.0  # 2207 / 2306 bell, with a little room
MOTOR_H = 19.0  # mount face to the top of the bell
MOTOR_HOLES = 16.0  # 16x16 M3
MOTOR_BORE = 9.0  # the shaft's circlip sits in it
D_M3 = 3.2
D_M2 = 2.3
D_PILOT_M2 = 1.8  # M2 self-taps into PA-CF

# true X: every arm is the same arm, mirrored (analysis.layout_study)
X_M = Y_M = (PROP_D + TIP_GAP) / 2  # 78.5
R_M = hypot(X_M, Y_M)  # 111.0 from the centre to each motor
QUADS = ("front_right", "front_left", "rear_right", "rear_left")
_SIGN = {"front_right": (1, 1), "front_left": (-1, 1), "rear_right": (1, -1), "rear_left": (-1, -1)}


def sign(quad: str) -> tuple[int, int]:
    return _SIGN[quad]


MOTORS = {q: (sign(q)[0] * X_M, sign(q)[1] * Y_M) for q in QUADS}
DIAGONAL = 2 * R_M
PROP_Z = (MOTOR_H + 1.5, MOTOR_H + 10.0)  # the band the blades sweep

# --- heights -------------------------------------------------------------------------------------
T_DECK = 2.6  # deck and arm flanges
T_DECK_BAY = 2.0  # the deck over the stack bay, pocketed from below
T_PAD = 5.0  # motor pads
Z_KEEL = -31.0  # bottom of the keel walls = top of the belly plate
T_BELLY = 2.0
Z_FOOT = -36.0  # the printed foot; the TPU tip adds T_TIP under it
T_TIP = 2.5
Z_GROUND = Z_FOOT - T_TIP

# --- the keel (stack bay) outline: right half, nose to tail; a spline is drawn through it --------
KEEL = [
    (0.0, 61.0),
    (8.5, 60.6),
    (12.6, 58.0),
    (13.7, 52.0),
    (13.7, 43.0),
    (15.0, 36.0),
    (19.5, 31.0),
    (25.0, 26.5),
    (26.8, 18.0),
    (27.0, 0.0),
    (26.8, -18.0),
    (25.0, -27.0),
    (21.5, -36.0),
    (19.3, -46.0),
    (17.6, -55.0),
    (14.0, -61.0),
    (7.0, -63.6),
    (0.0, -64.0),
]
T_WALL = 2.0  # 5 lines of a 0.4 nozzle
NOSE_OPEN = 11.2  # the nose is open between the cheeks: |x| < this, ahead of NOSE_Y
NOSE_Y = 34.0

# --- deck --------------------------------------------------------------------------------------
BLEND = 12.0  # radius of the fillets where arms meet the deck and the pads
WAIST = (41.0, 12.5)  # half width and half length of the deck's hips, round the strap slots
STRAP_X = (30.0, 37.0)  # a pair of strap slots each side of the keel; the strap runs under the bridge
STRAP = (21.0, 3.0)  # slot length (along y) and width: a 20 mm strap
STRAP_Y = 0.0

# --- arms --------------------------------------------------------------------------------------
# Each arm is a T-beam on its side: the flat flange on top (on the bed when printed), a vertical web
# hanging from it, and a round bead along the web's lower edge. The bead's centre line (the chord)
# springs from the keel's bottom corner, arches up towards mid-arm where the moment is small, and dives
# into the shin under the motor.
W_ROOT = 24.0  # flange half width where the arm leaves the keel
W_TIP = 10.5  # flange half width where it meets the pad
PAD_R = 16.0
T_WEB = 2.4  # 6 lines
R_BEAD = 2.7  # the chord: a teardrop, its point up into the web (printed inverted: 55 deg flanks)
BEAD_DROP = 35.0
STRIP = 3.4  # half width of the flange strip kept solid over the web
F_SIDE = 600.0  # N, sideways at the motor: the flange's edge strips are sized for this at STRENGTH
STRENGTH = 60.0  # MPa, PA-CF along its printed lines (data-sheet class value, not measured)
STRENGTH_Z = 25.0  # MPa, across the layers (bond between layers): the weak direction
SHEAR_Z = 18.0  # MPa, shear along a layer bond
E_XY = 4200.0  # MPa, along the lines
CHORD = [  # (r along the arm, z of the bead's centre); r_start is set by the keel wall
    (0.0, -27.4),
    (12.0, -22.0),
    (28.0, -16.6),
    (44.0, -14.6),
    (58.0, -16.0),
    (70.0, -20.4),
    (80.0, -25.6),
]  # r offsets from the keel wall; the last point lands in the shin
R_SHIN = R_M + 12.0  # the shin hangs from the pad's outer rim, clear of the motor screws
SPLAY = 10.0  # deg: the shins lean out, so the feet stand wider than the pads
SHIN_TOP = (15.0, 9.0)  # along, across the arm, at Z = 0
SHIN_FOOT = (10.0, 7.0)  # at Z_FOOT
STRUT = 3.6  # narrowest strut between web windows (9 lines)
TIP_DROP = 40.0  # deg: half angle of each window's pointed lower end; sides 50 deg from horizontal

# --- stack, video, receiver, power ---------------------------------------------------------------
STACK = 30.5  # 30.5x30.5 M3, on soft grommets
D_INSERT = 4.0  # hole for an M3 heat-set insert (OD 4.6-5, 4-5.7 long)
BOSS_D = 8.0
Z_BOSS = -8.5  # the bosses hang from the deck to here
VTX_HOLES = 20.0  # 20x20 M2
VTX_Y = -35.0
VTX_BOSS_D = 5.6
Z_VTX_BOSS = -7.0
PILASTERS = [(19.8, 27.6), (20.5, -27.5), (15.5, -42.0)]  # belly screws, mirrored in x
PILASTER_D = 6.0
PILASTER_H = 9.0  # up from the keel's bottom, then a 45 deg cone into the wall
# the keel's lower edge in side view: flat over the belly, sweeping up to the nose and the tail
KEEL_FLAT = (-46.0, 42.0)
Z_NOSE_TIP = -21.0
Z_TAIL_TIP = -19.0
SHIN_WALL = 1.8  # the shins are hollow from the foot up to Z_SHIN_CORE
Z_SHIN_CORE = -9.0
WIRE_SLOT = (26.4, 31.4, 4.0)  # motor wires drop into the bay at each arm's root: from r, to r, width

CAM_PIVOT = (0.0, 40.0, -17.5)
TILT = (20.0, 45.0)
CAM_PLATE = 1.5  # TPU plate between camera and cheek

SMA = (5.0, -57.0)  # vertical bulkhead through the deck's tail
D_SMA = 6.6
SMA_BOSS = 12.0
TUBE = (-7.0, -54.0, 20.0)  # the receiver antenna tube: x, y, rake back from vertical (deg)
D_TUBE = 5.0
XT60 = (16.4, 8.6, 16.5)  # the pocket for the XT60: width, height, length
XT60_Y = -64.5  # front of the pocket, just behind the keel's tail
T_XT60_WALL = 2.0


def keel_r() -> float:
    """Distance from the centre to the keel's outer wall along an arm (45 deg), by bisection."""
    from koral.geometry import inside_keel

    lo, hi = 0.0, 60.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if inside_keel(mid / sqrt(2), mid / sqrt(2)) else (lo, mid)
    return lo
