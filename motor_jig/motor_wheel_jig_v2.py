import build123d as bd
from ocp_vscode import Camera, show

import motor_jig as mj

# Haptic finger jig, wheel variant, second take: sturdier, shorter and with
# a much smaller footprint than motor_wheel_jig.py.
#
# As before, the five FIT1034 motors stand on edge with their shafts along
# the row, each bolted to an upright fin. What changed:
#
# - The fin no longer adds standoffs of its own. The encoder board sits on
#   1.5 mm pads on the fin, and the screws go from the fin through the
#   board's slots into the brass standoffs between board and stator. Both
#   encoder connectors stay on the board and sit in pockets in the fin.
#   That lets the motors stand 32 mm apart instead of 36 mm, closer to how
#   fingers rest.
# - The fins are 5.4 mm thick instead of 3 mm, with the screw heads sunk
#   flush into their far side. A finger pressing on a rotor bends its fin
#   the weak way, and the thicker fin is about six times stiffer there.
# - A low wall along the back ties all the fins together, and each fin has
#   a gusset at its root.
# - The drivers stand upright on the back of that wall instead of lying
#   flat behind the motors, which takes 24 mm off the depth. They screw
#   into full-height ribs, not into free-standing posts.
#
# The encoder plug and the phase wires leave straight back, over the wall and
# between each driver's two ribs.
#
# Mount the motors from the last one towards the first, as each motor covers
# the screw heads of the one after it.
#
# x runs along the row, y from the fingers (-) back to the cables (+).

# --- Motor (FIT1034 dimension drawing V1.0) ---
MOTOR_BODY_H = 15.0  # 4 mm stator plate + 11 mm rotor bell
STATOR_PLATE_H = 4.0
MAGNET_BOSS_D = 12.0  # on the stator side, facing the encoder
MAGNET_BOSS_H = 4.5
# Brass hex standoffs between the stator and the encoder board, as measured
# (about). Their female ends face the board, and so the fin.
BOARD_GAP = 7.0
# Pads on the fin that the encoder board sits on, clear of its small parts
PAD_H = 1.5
PAD_D = 5.5
# Fin face to the rotor's far end
MOTOR_STACK = PAD_H + mj.PCB_T + BOARD_GAP + MOTOR_BODY_H
# The screw runs from its head through the fin, pad and board into the
# standoff. M2.5x10 wants 3.9 mm of thread there; if it bottoms out, M2.5x8
# still bites 1.9 mm.
SCREW_L = 10.0
SCREW_BITE = SCREW_L - (mj.CLAMP_T + PAD_H + mj.PCB_T)
assert 1.5 <= SCREW_BITE < BOARD_GAP - 1.0, f"screw bites {SCREW_BITE} mm"

# --- Encoder connectors (JST GH side entry, SM04B-GHS-TB) ---
# One on either side of the board, on the face towards the fin. Each sits
# in a pocket in the fin that is open to the fin's edge, so the plug goes
# in from there.
CONNECTOR_W = mj.ENC_CONNECTOR_W  # 8.25, along z here
CONNECTOR_H = 4.25  # off the board
CONNECTOR_R = mj.ENC_CONNECTOR_R  # inner edge, from the motor axis
POCKET_W = CONNECTOR_W + 1.25
POCKET_DEPTH = CONNECTOR_H + 0.55 - PAD_H  # into the fin's motor face
POCKET_Y0 = CONNECTOR_R - 0.6

# --- Layout ---
N_MOTORS = mj.N_MOTORS
PITCH = 32.0  # fin + motor stack + 1.5 mm
RIM_CLEARANCE = 3.0  # rotor rim above the base
BASE_H = 4.0
AXIS_Z = BASE_H + RIM_CLEARANCE + mj.MOTOR_D / 2

# --- Fin ---
FIN_T = mj.CLAMP_T + mj.M25_HEAD_H  # screw heads flush with the far side
FIN_R = 14.0  # around the axis, covers the standoffs and screw heads
GUSSET_MOTOR = 4.0  # root gusset on the motor side, under the encoder board
GUSSET_BACK = 1.5  # and on the far side, under the previous rotor's end
SIDE_GAP = 1.5  # rotor to the back wall
EDGE = 2.0  # base past the rotors at the front, and past the first fin

# --- Back wall and drivers ---
WALL_T = 3.0
WALL_Y0 = mj.MOTOR_D / 2 + SIDE_GAP
WALL_Y1 = WALL_Y0 + WALL_T
# Top of the wall, below the encoder plug
WALL_H = AXIS_Z - 6.0
# The driver stands on its short edge: 21.5 mm along the row, 26 mm tall
DRIVER_W = mj.DRIVER_D
DRIVER_TALL = mj.DRIVER_PCB[0]
DRIVER_HOLE_X = mj.DRIVER_HOLE_DY
DRIVER_HOLE_Z = mj.DRIVER_HOLE_DX
RIB_W = 5.0
RIB_PROUD = 2.5  # room behind the board for its solder joints
RIB_Y1 = WALL_Y1 + RIB_PROUD
# The first rib stands just clear of the encoder plug at the fin; the phase
# wires leave the stator plate further along, between the two ribs
RIB_X0 = PAD_H + 1.5  # the plug lies between the pocket floor and the board
DRIVER_X = RIB_X0 + RIB_W / 2 + DRIVER_HOLE_X / 2  # from the fin's motor face
STATOR_X = PAD_H + mj.PCB_T + BOARD_GAP  # stator plate, from the fin's motor face
DRIVER_Z0 = 1.0  # board's lower edge
DRIVER_Z = DRIVER_Z0 + DRIVER_TALL / 2
RIB_H = DRIVER_Z + DRIVER_HOLE_Z / 2 + RIB_W / 2
# M2x6 through the 1.6 mm board; stops short of the wall's inside face
M2_PILOT_DEPTH = 5.0

# --- Base ---
BASE_X0 = -FIN_T - EDGE
BASE_Y0 = -mj.MOTOR_D / 2 - EDGE
BASE_Y1 = WALL_Y1
BASE_CORNER_R = 3.0

assert PITCH - FIN_T >= MOTOR_STACK + 1.5, "rotor end too close to the next fin"
assert (
    DRIVER_X - DRIVER_HOLE_X / 2 + RIB_W / 2 + 1.0
    <= STATOR_X
    < STATOR_X + STATOR_PLATE_H
    <= DRIVER_X + DRIVER_HOLE_X / 2 - RIB_W / 2 - 1.0
), "a rib blocks the phase wires"
assert FIN_T - POCKET_DEPTH >= 2.0, "connector pockets leave too thin a fin"
# A pocket (from the motor face) and a counterbore (from the far side) pass
# each other in depth, so they must stay apart sideways
assert (
    (POCKET_Y0 - mj.STANDOFF_SQUARE / 2) ** 2
    + (mj.STANDOFF_SQUARE / 2 - POCKET_W / 2) ** 2
) ** 0.5 >= mj.M25_HEAD_CLEARANCE / 2 + 0.3, "connector pocket meets a counterbore"
assert DRIVER_X + DRIVER_W / 2 < PITCH, "drivers overlap"
assert M2_PILOT_DEPTH < RIB_PROUD + WALL_T - 0.4, "pilot breaks through the wall"
assert BASE_Y1 - BASE_Y0 >= 2 * (mj.FEET_EDGE + mj.FEET_SIZE[1] + mj.FIT), (
    "no room for both rubber strips"
)


def fin_x(i):
    """Motor face of fin i; the fin itself is FIN_T thick towards -X."""
    return i * PITCH


def base_x1(n_motors):
    last_rib = DRIVER_X + DRIVER_HOLE_X / 2 + RIB_W / 2
    return fin_x(n_motors - 1) + max(last_rib, MOTOR_STACK) + 0.5


def standoff_yz():
    """Screw positions (y, z) on a fin: the stator's M2.5 pattern, which is
    motor_jig's (x, y) standoff pattern."""
    return [(py, AXIS_Z - px) for px, py in mj.standoff_locations(0)]


def driver_holes(i):
    """Driver screw positions (x, z) on the back of the ribs."""
    x = fin_x(i) + DRIVER_X
    return [
        (x + dx, DRIVER_Z + dz)
        for dx in (-DRIVER_HOLE_X / 2, DRIVER_HOLE_X / 2)
        for dz in (-DRIVER_HOLE_Z / 2, DRIVER_HOLE_Z / 2)
    ]


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos(x0, y0, z0) * bd.Box(x1 - x0, y1 - y0, z1 - z0, align=bd.Align.MIN)


def along_x(x0, x1, y, z, r):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def plan(n_motors):
    x1 = base_x1(n_motors)
    return bd.Pos((BASE_X0 + x1) / 2, (BASE_Y0 + BASE_Y1) / 2) * bd.RectangleRounded(
        x1 - BASE_X0, BASE_Y1 - BASE_Y0, radius=BASE_CORNER_R
    )


def build_fin():
    """One fin at x = 0, from the table up, motor face at +X."""
    # Seen along the row: a disc around the axis on a root that reaches from
    # the rotor's front edge back into the wall
    side = bd.Polygon(
        (-FIN_R, AXIS_Z),
        (-mj.MOTOR_D / 2, 0),
        (WALL_Y1, 0),
        (WALL_Y1, WALL_H),
        (FIN_R, AXIS_Z),
        align=None,
    ) + bd.Pos(0, AXIS_Z) * bd.Circle(FIN_R)
    # Seen from the front: the slab with a gusset either side of its root
    top = AXIS_Z + FIN_R
    front = bd.Polygon(
        (-FIN_T - GUSSET_BACK, 0),
        (-FIN_T - GUSSET_BACK, BASE_H),
        (-FIN_T, BASE_H + GUSSET_BACK),
        (-FIN_T, top),
        (0, top),
        (0, BASE_H + GUSSET_MOTOR),
        (GUSSET_MOTOR, BASE_H),
        (GUSSET_MOTOR, 0),
        align=None,
    )
    fin = bd.extrude(bd.Plane.YZ * side, amount=50, both=True) & bd.extrude(
        bd.Plane.XZ * front, amount=100, both=True
    )
    # Pockets for the two encoder connectors, open to the fin's edges
    for y0, y1 in ((POCKET_Y0, 50), (-50, -POCKET_Y0)):
        fin -= box(
            -POCKET_DEPTH, 1, y0, y1, AXIS_Z - POCKET_W / 2, AXIS_Z + POCKET_W / 2
        )
    for y, z in standoff_yz():
        fin += along_x(0, PAD_H, y, z, PAD_D / 2)
        fin -= along_x(-FIN_T - 1, PAD_H + 1, y, z, mj.M25_CLEARANCE / 2)
        fin -= along_x(
            -FIN_T - 1, -FIN_T + mj.M25_HEAD_H, y, z, mj.M25_HEAD_CLEARANCE / 2
        )
    return fin


def build_base(n_motors=N_MOTORS):
    x1 = base_x1(n_motors)
    outline = plan(n_motors)
    fin = build_fin()
    upper = box(BASE_X0, x1, WALL_Y0, WALL_Y1, 0, WALL_H)
    for i in range(n_motors):
        upper += bd.Pos(fin_x(i), 0, 0) * fin
    # Keep the wall ends and the first fin inside the base's rounded corners
    part = bd.extrude(outline, BASE_H) + (upper & bd.extrude(outline, 100))

    for i in range(n_motors):
        holes = driver_holes(i)
        for x in sorted({hx for hx, _ in holes}):
            part += box(x - RIB_W / 2, x + RIB_W / 2, WALL_Y0, RIB_Y1, 0, RIB_H)
        for hx, hz in holes:
            part -= (
                bd.Pos(hx, RIB_Y1 - M2_PILOT_DEPTH / 2 + 0.5, hz)
                * bd.Rot(90, 0, 0)
                * bd.Cylinder(mj.M2_PILOT / 2, M2_PILOT_DEPTH + 1)
            )

    # Recesses for the half rubber strips along the front and back edges,
    # when the base is long enough to take them (a single-motor base is not)
    for y in feet_y(n_motors):
        part -= bd.extrude(
            bd.Pos((BASE_X0 + x1) / 2, y)
            * bd.RectangleRounded(
                mj.FEET_SIZE[0] + 2 * mj.FIT,
                mj.FEET_SIZE[1] + 2 * mj.FIT,
                radius=mj.FEET_RECESS_CORNER_R,
            ),
            mj.FEET_RECESS,
        )
    return part


def feet_y(n_motors):
    if base_x1(n_motors) - BASE_X0 < mj.FEET_SIZE[0] + 2 * mj.FIT + 2 * EDGE:
        return []
    return [
        BASE_Y0 + mj.FEET_EDGE + mj.FEET_SIZE[1] / 2,
        BASE_Y1 - mj.FEET_EDGE - mj.FEET_SIZE[1] / 2,
    ]


def build_hardware(n_motors=N_MOTORS):
    """Stand-ins for the purchased parts, to check the fit; not exported."""
    groups = []
    board_x = PAD_H
    stator_x = STATOR_X
    screws, spacers, encoders = [], [], []
    for i in range(n_motors):
        x = fin_x(i)
        for y, z in standoff_yz():
            screws.append(
                along_x(x - FIN_T, x - mj.CLAMP_T, y, z, mj.M25_HEAD_D / 2)
                + along_x(x - mj.CLAMP_T, x - mj.CLAMP_T + SCREW_L, y, z, 1.25)
            )
            # Hollow, as the screw runs into it
            spacers.append(
                along_x(x + board_x + mj.PCB_T, x + stator_x, y, z, 2.25)
                - along_x(x + board_x, x + stator_x + 1, y, z, 1.3)
            )
        board = along_x(
            x + board_x, x + board_x + mj.PCB_T, 0, AXIS_Z, mj.ENC_PCB_D / 2
        )
        for y, z in standoff_yz():
            board -= along_x(x + board_x - 1, x + stator_x, y, z, 1.3)
        encoders.append(board)
        for sign in (1, -1):
            y0, y1 = sorted((sign * CONNECTOR_R, sign * (CONNECTOR_R + 5.0)))
            encoders.append(
                box(
                    x + board_x - CONNECTOR_H,
                    x + board_x,
                    y0,
                    y1,
                    AXIS_Z - CONNECTOR_W / 2,
                    AXIS_Z + CONNECTOR_W / 2,
                )
            )
    groups += [
        ("screws", bd.Color("gray20"), screws),
        ("spacers", bd.Color("goldenrod"), spacers),
        ("encoders", bd.Color("darkgreen"), encoders),
    ]

    # The motor to the drawing, rather than motor_jig's rough cylinder
    stators, rotors, drivers = [], [], []
    for i in range(n_motors):
        x = fin_x(i)
        stators.append(
            along_x(
                x + stator_x - MAGNET_BOSS_H, x + stator_x, 0, AXIS_Z, MAGNET_BOSS_D / 2
            )
            + along_x(
                x + stator_x, x + stator_x + STATOR_PLATE_H, 0, AXIS_Z, mj.MOTOR_D / 2
            )
        )
        rotors.append(
            along_x(
                x + stator_x + STATOR_PLATE_H,
                x + MOTOR_STACK,
                0,
                AXIS_Z,
                mj.MOTOR_D / 2,
            )
        )
        dx = x + DRIVER_X
        drivers.append(
            box(
                dx - DRIVER_W / 2,
                dx + DRIVER_W / 2,
                RIB_Y1,
                RIB_Y1 + mj.PCB_T,
                DRIVER_Z0,
                DRIVER_Z0 + DRIVER_TALL,
            )
            + box(
                dx - DRIVER_W / 2 + 4,
                dx + DRIVER_W / 2 - 4,
                RIB_Y1 + mj.PCB_T,
                RIB_Y1 + mj.PCB_T + mj.DRIVER_COMPONENT_H,
                DRIVER_Z0 + 4,
                DRIVER_Z0 + DRIVER_TALL - 4,
            )
        )
    groups += [
        ("stators", bd.Color("gray30"), stators),
        ("rotors", bd.Color("dimgray"), rotors),
        ("drivers", bd.Color("navy"), drivers),
    ]
    x1 = base_x1(n_motors)
    feet = [
        bd.Pos((BASE_X0 + x1) / 2, y, mj.FEET_RECESS)
        * bd.extrude(bd.Rectangle(*mj.FEET_SIZE), -mj.FEET_T)
        for y in feet_y(n_motors)
    ]
    groups.append(("feet", bd.Color("black"), feet))

    out = []
    for label, color, children in groups:
        if not children:
            continue
        c = bd.Compound(children=children, label=label)
        c.color = color
        out.append(c)
    return out


def check(base, n_motors):
    """The base must be one sound solid that none of the parts cut into."""
    assert base.is_valid, "invalid solid"
    assert len(base.solids()) == 1, "base fell apart into several solids"
    for group in build_hardware(n_motors):
        for child in group.children:
            clash = (base & child).volume
            assert clash < 0.01, f"{group.label} cut {clash:.2f} mm3 into the base"


def run():
    """Preview the jig with the motors, boards and screws in place."""
    base = build_base()
    base.label, base.color = "base", bd.Color("orange")
    show(base, *build_hardware(), reset_camera=Camera.RESET)


def export():
    for n in (1, N_MOTORS):
        base = build_base(n)
        check(base, n)
        name = f"motor_wheel_jig_v2_base_{n}x_p{PITCH:g}"
        bd.export_step(base, f"{name}.step")
        bd.export_stl(base, f"{name}.stl")
        print(f"Exported: {name}.step, {name}.stl")
        bb = base.bounding_box()
        print(f"  {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")


if __name__ == "__main__":
    export()
