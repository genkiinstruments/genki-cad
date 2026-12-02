import build123d as bd
import motor_wheel_jig_v2 as v2
from ocp_vscode import Camera, show

import motor_jig as mj

# Haptic finger jig, wheel variant, third take: no brass standoffs and no
# encoder connectors, motors 27.4 mm apart instead of 32, axis 2.5 mm lower.
#
# Each motor sits on its own printed carrier. The carrier's stand takes the
# place of the brass standoffs: the stator plate bears on one face, and the
# encoder board sits on 1.5 mm pads on the other, 0.2 mm closer to the magnet
# than the standoffs held it. Four M2.5 screws go through the board, pads
# and stand straight into the stator's threads. M2.5x10 bites only 1.6 mm
# of the stator's 3 mm thread that way; M2.5x12 with two washers under the
# head would bite 2.6.
#
# The board's outer face now faces the previous motor's rotor. The two GH
# connectors on that face would stand 4.25 mm tall, so they are desoldered
# and the encoder wires soldered straight to their pads. Low button-head
# screws (ISO 7380, 1.5 mm heads) with 0.5 mm to the previous rotor would
# allow 25.4 mm, but the hex screws on hand have ~2 mm heads, so the pitch
# grows by 2 mm: 0.5 for the taller heads and 1.5 more clearance in case
# they run tall. (Keeping the connectors would mean 28.35.)
#
# Carriers are separate parts because the screw heads face the previous
# rotor and can't be reached once that motor is in, and because the magnet
# boss has to slide into the stand. Assemble each motor on its carrier at the
# bench, drop the carriers into the base, and fix each with one M2x6 from
# underneath.
#
# x runs along the row with 0 at the first stator's face, y from the
# fingers (-) back to the cables (+).

# --- Motor, encoder board and screws ---
MOTOR_BODY_H = v2.MOTOR_BODY_H  # stator plate + rotor bell, 15
MAGNET_BOSS_D = v2.MAGNET_BOSS_D
MAGNET_BOSS_H = v2.MAGNET_BOSS_H  # magnet face, from the stator, as measured
# Stator to board. The standoffs gave 7.0, which leaves 0.75 mm from the
# 4.5 mm magnet boss to a 1.75 mm AS5600. 6.8 brings that to 0.55, near the
# AS5600's 0.5 mm minimum, and keeps the pad tops on a 0.2 mm layer.
BOARD_GAP = 6.8
CHIP_H = 1.75  # AS5600 SOIC-8, at most
MAGNET_GAP = BOARD_GAP - CHIP_H - v2.MAGNET_BOSS_H
assert MAGNET_GAP >= 0.5, f"chip {MAGNET_GAP:.2f} mm from the magnet"
# The wires solder to the old connector pads, one set either side
WIRE_PAD_W = v2.CONNECTOR_W
WIRE_PAD_R = v2.CONNECTOR_R
WIRE_PAD_DEPTH = 5.0  # radially, from WIRE_PAD_R
WIRE_H = 1.5  # solder joints and wire insulation off the board
CHIP = (5.0, CHIP_H)  # AS5600 SOIC-8, square-ish and height off the board
STATOR_THREAD = 3.0  # as measured
SCREW_L = 10.0
WASHER_T = 0.5  # DIN 125 M2.5
WASHER_D = 6.0
WASHERS = 0  # 2 with M2.5x12
SCREW_BITE = SCREW_L - (WASHERS * WASHER_T + mj.PCB_T + BOARD_GAP)
assert 1.2 <= SCREW_BITE <= STATOR_THREAD - 0.5, f"screw bites {SCREW_BITE} mm"
# Hex screws on hand, heads ~2 mm tall (ISO 7380 buttons would be 1.5 x 4.7)
HEAD_H = 2.0
HEAD_D = 5.0
HEAD_TOP = WASHERS * WASHER_T + HEAD_H  # off the board's outer face
assert WIRE_H <= HEAD_TOP, "soldered wires stand taller than the screw heads"

# --- Layout ---
N_MOTORS = mj.N_MOTORS
ROTOR_GAP = 2.0  # rotor end to the next board's screw heads and wires
# Stator face back to the tops of its own board's screw heads
FRONT_STACK = BOARD_GAP + mj.PCB_T + HEAD_TOP
PITCH = ROTOR_GAP + MOTOR_BODY_H + FRONT_STACK  # 27.4
RIM_CLEARANCE = 1.5
BASE_H = 4.0
AXIS_Z = BASE_H + RIM_CLEARANCE + mj.MOTOR_D / 2

# --- Carrier ---
PAD_H = 1.5  # board on pads, clear of its chip-side parts
PAD_D = 5.5
STAND_T = BOARD_GAP - PAD_H
STAND_R = 14.0  # around the axis, under the stator plate
BORE_D = MAGNET_BOSS_D + 1.5  # clears the spinning magnet boss and the chip
# The phase wires leave the stator face through a potted notch at its rim,
# midway between two screw holes, and run outwards in the plane of the face.
# With the screws on the diagonals that points them straight back (+y), over
# the wall and between the driver's ribs. A channel in the stand's motor face
# keeps the potting and wires off the stand.
WIRE_CHANNEL_W = 7.0  # along z
WIRE_CHANNEL_DEPTH = 2.0  # into the stand
WIRE_CHANNEL_R = 11.0  # from the axis outwards
WIRE_BUNDLE = (4.0, 1.5)  # width along z, height off the stator face
BOARD_X0 = -BOARD_GAP - mj.PCB_T  # board's outer face
# Below the board the carrier thickens towards the previous rotor
ROOT_X0 = -PITCH + MOTOR_BODY_H + ROTOR_GAP  # previous rotor end + gap
ROOT_TOP = AXIS_Z - mj.ENC_PCB_D / 2 - 0.75  # under the board's lower edge
POCKET = 0.6  # carrier sits this deep in the base
FLOOR = BASE_H - POCKET

# --- Back wall and drivers ---
SIDE_GAP = 1.5
WALL_T = 3.0
WALL_Y0 = mj.MOTOR_D / 2 + SIDE_GAP
WALL_Y1 = WALL_Y0 + WALL_T
WALL_H = AXIS_Z - 6.0
GROOVE = 1.5  # carrier's back edge into the wall
FIT = 0.2
DRIVER_W = v2.DRIVER_W
DRIVER_TALL = v2.DRIVER_TALL
DRIVER_HOLE_X = v2.DRIVER_HOLE_X
DRIVER_HOLE_Z = v2.DRIVER_HOLE_Z
RIB_W = v2.RIB_W
RIB_PROUD = v2.RIB_PROUD
RIB_Y1 = WALL_Y1 + RIB_PROUD
# Ribs straddle the phase wires, and the encoder wires pass between one
# driver's ribs and the next's
DRIVER_X = 3.7  # centre of a driver's two ribs, from its stator face
DRIVER_Z0 = 1.0
DRIVER_Z = DRIVER_Z0 + DRIVER_TALL / 2
RIB_H = DRIVER_Z + DRIVER_HOLE_Z / 2 + RIB_W / 2
M2_PILOT_DEPTH = 5.0

# --- Base and carrier screws ---
EDGE = 2.0
BASE_X0 = ROOT_X0 - EDGE
BASE_Y0 = -mj.MOTOR_D / 2 - EDGE
BASE_Y1 = WALL_Y1
BASE_CORNER_R = 3.0
# One M2x6 per carrier from underneath, into the stand, in the band between
# the rubber strips
M2_HEAD_D = 3.8
M2_HEAD_H = 2.0
CARRIER_SCREW_L = 6.0
CARRIER_CB_DEPTH = M2_HEAD_H + 0.1
CARRIER_SCREW_X = (-STAND_T / 2,)
CARRIER_PILOT_DEPTH = 5.0

FEET_Y = [
    BASE_Y0 + mj.FEET_EDGE + mj.FEET_SIZE[1] / 2,
    BASE_Y1 - mj.FEET_EDGE - mj.FEET_SIZE[1] / 2,
]
CARRIER_SCREW_Y = (FEET_Y[0] + FEET_Y[1]) / 2

# Screw heads of the next motor, in this motor's frame
_heads_x0 = PITCH + BOARD_X0 - HEAD_TOP
assert abs(_heads_x0 - (MOTOR_BODY_H + ROTOR_GAP)) < 1e-9
assert ROOT_X0 < -STAND_T, "root block must reach past the stand"
_rib1 = (
    DRIVER_X - DRIVER_HOLE_X / 2 - RIB_W / 2,
    DRIVER_X - DRIVER_HOLE_X / 2 + RIB_W / 2,
)
_rib2 = (
    DRIVER_X + DRIVER_HOLE_X / 2 - RIB_W / 2,
    DRIVER_X + DRIVER_HOLE_X / 2 + RIB_W / 2,
)
_wires = (BOARD_X0 - HEAD_TOP, BOARD_X0)
assert _rib1[0] >= _wires[1] + 0.5, "rib blocks this motor's encoder wires"
assert _rib2[1] - PITCH <= _wires[0] - 0.5, "previous rib blocks the encoder wires"
assert _rib1[1] + 1.0 <= 0 and v2.STATOR_PLATE_H + 1.0 <= _rib2[0], (
    "a rib blocks the phase wires"
)
assert DRIVER_X + DRIVER_W / 2 < PITCH + DRIVER_X - DRIVER_W / 2, "drivers overlap"
_band = FEET_Y[1] - mj.FEET_SIZE[1] / 2 - (FEET_Y[0] + mj.FEET_SIZE[1] / 2)
assert _band >= M2_HEAD_D + 0.6 + 1.0, "no room for carrier screws between strips"
assert CARRIER_SCREW_L - (FLOOR - CARRIER_CB_DEPTH) <= CARRIER_PILOT_DEPTH - 0.3
assert FLOOR - CARRIER_CB_DEPTH >= 1.2, "too thin under the carrier screw heads"
assert FLOOR + CARRIER_PILOT_DEPTH <= AXIS_Z - BORE_D / 2 - 1.0, "pilot meets the bore"
assert ROOT_TOP - FLOOR >= 3.0, "root block too thin"
# The channel runs along +y, and the nearest screw holes sit at y = 6.7
assert WIRE_CHANNEL_R >= mj.STANDOFF_SQUARE / 2 + mj.M25_CLEARANCE / 2 + 1.0, (
    "wire channel meets a screw hole"
)


def stator_x(i):
    return i * PITCH


def base_x1(n_motors):
    last_rib = DRIVER_X + DRIVER_HOLE_X / 2 + RIB_W / 2
    return stator_x(n_motors - 1) + max(last_rib, MOTOR_BODY_H) + EDGE


def screw_yz():
    """The stator's M2.5 pattern as (y, z) on the carrier."""
    return [(py, AXIS_Z - px) for px, py in mj.standoff_locations(0)]


def driver_holes(i):
    x = stator_x(i) + DRIVER_X
    return [
        (x + dx, DRIVER_Z + dz)
        for dx in (-DRIVER_HOLE_X / 2, DRIVER_HOLE_X / 2)
        for dz in (-DRIVER_HOLE_Z / 2, DRIVER_HOLE_Z / 2)
    ]


box = v2.box
along_x = v2.along_x


def build_carrier():
    """One carrier at x = 0 (the stator face), standing in the base."""
    side = bd.Polygon(
        (-STAND_R, AXIS_Z),
        (-mj.MOTOR_D / 2, FLOOR),
        (WALL_Y0 + GROOVE, FLOOR),
        (WALL_Y0 + GROOVE, WALL_H),
        (WALL_Y0 - 0.5, WALL_H),
        (STAND_R, AXIS_Z),
        align=None,
    ) + bd.Pos(0, AXIS_Z) * bd.Circle(STAND_R)
    carrier = bd.extrude(bd.Plane.YZ * side, amount=-STAND_T)
    carrier += box(ROOT_X0, 0, -mj.MOTOR_D / 2, WALL_Y0 - FIT, FLOOR, ROOT_TOP)
    carrier -= along_x(-STAND_T - 1, 1, 0, AXIS_Z, BORE_D / 2)
    for y, z in screw_yz():
        carrier += along_x(-BOARD_GAP, -STAND_T, y, z, PAD_D / 2)
        carrier -= along_x(-BOARD_GAP - 1, 1, y, z, mj.M25_CLEARANCE / 2)
    for x in CARRIER_SCREW_X:
        carrier -= bd.Pos(x, CARRIER_SCREW_Y, FLOOR) * bd.Cylinder(
            mj.M2_PILOT / 2,
            2 * CARRIER_PILOT_DEPTH,
        )
    carrier -= box(
        -WIRE_CHANNEL_DEPTH,
        1,
        WIRE_CHANNEL_R,
        50,
        AXIS_Z - WIRE_CHANNEL_W / 2,
        AXIS_Z + WIRE_CHANNEL_W / 2,
    )
    return carrier


def place_carriers(n_motors):
    c = build_carrier()
    return [bd.Pos(stator_x(i), 0, 0) * c for i in range(n_motors)]


def plan(n_motors):
    x1 = base_x1(n_motors)
    return bd.Pos((BASE_X0 + x1) / 2, (BASE_Y0 + BASE_Y1) / 2) * bd.RectangleRounded(
        x1 - BASE_X0, BASE_Y1 - BASE_Y0, radius=BASE_CORNER_R
    )


def build_base(n_motors=N_MOTORS):
    x1 = base_x1(n_motors)
    outline = plan(n_motors)
    part = bd.extrude(outline, BASE_H) + (
        box(BASE_X0, x1, WALL_Y0, WALL_Y1, 0, WALL_H) & bd.extrude(outline, 100)
    )
    for i in range(n_motors):
        holes = driver_holes(i)
        for x in sorted({hx for hx, _ in holes}):
            part += box(x - RIB_W / 2, x + RIB_W / 2, WALL_Y0, RIB_Y1, 0, RIB_H)

    for i in range(n_motors):
        s = stator_x(i)
        # Pocket for the carrier's foot and a groove in the wall for its edge
        part -= box(
            s + ROOT_X0 - FIT,
            s + FIT,
            -mj.MOTOR_D / 2 - FIT,
            WALL_Y0,
            FLOOR,
            BASE_H + 1,
        )
        part -= box(
            s - STAND_T - FIT,
            s + FIT,
            WALL_Y0 - 1,
            WALL_Y0 + GROOVE + FIT,
            FLOOR,
            WALL_H + FIT,
        )
        for x in CARRIER_SCREW_X:
            part -= bd.Pos(s + x, CARRIER_SCREW_Y, 0) * bd.Cylinder(
                mj.M25_CLEARANCE / 2 - 0.3, 2 * BASE_H
            )
            part -= bd.Pos(s + x, CARRIER_SCREW_Y, 0) * bd.Cylinder(
                (M2_HEAD_D + 0.6) / 2, 2 * CARRIER_CB_DEPTH
            )
        for hx, hz in driver_holes(i):
            part -= (
                bd.Pos(hx, RIB_Y1 - M2_PILOT_DEPTH / 2 + 0.5, hz)
                * bd.Rot(90, 0, 0)
                * bd.Cylinder(mj.M2_PILOT / 2, M2_PILOT_DEPTH + 1)
            )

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
    return FEET_Y


def build_hardware(n_motors=N_MOTORS):
    """Stand-ins for the purchased parts, to check the fit; not exported."""
    screws, washers, boards, wires, chips = [], [], [], [], []
    stators, rotors, drivers, carrier_screws = [], [], [], []
    for i in range(n_motors):
        s = stator_x(i)
        b0 = s + BOARD_X0
        for y, z in screw_yz():
            w0 = b0 - WASHERS * WASHER_T
            washers.append(
                along_x(w0, b0, y, z, WASHER_D / 2)
                - along_x(w0 - 1, b0 + 1, y, z, 1.35)
            )
            screws.append(
                along_x(w0 - HEAD_H, w0, y, z, HEAD_D / 2)
                + along_x(w0, w0 + SCREW_L, y, z, 1.25)
            )
        board = along_x(b0, b0 + mj.PCB_T, 0, AXIS_Z, mj.ENC_PCB_D / 2)
        for y, z in screw_yz():
            board -= along_x(b0 - 1, b0 + mj.PCB_T + 1, y, z, 1.35)
        boards.append(board)
        for sign in (1, -1):
            y0, y1 = sorted((sign * WIRE_PAD_R, sign * (WIRE_PAD_R + WIRE_PAD_DEPTH)))
            wires.append(
                box(
                    b0 - WIRE_H,
                    b0,
                    y0,
                    y1,
                    AXIS_Z - WIRE_PAD_W / 2,
                    AXIS_Z + WIRE_PAD_W / 2,
                )
            )
        cw, ch = CHIP
        chips.append(
            box(
                b0 + mj.PCB_T,
                b0 + mj.PCB_T + ch,
                -cw / 2,
                cw / 2,
                AXIS_Z - cw / 2,
                AXIS_Z + cw / 2,
            )
        )
        bw, bh = WIRE_BUNDLE
        stators.append(
            box(
                s - bh,
                s + 1.0,
                mj.MOTOR_D / 2 - 3.0,
                WALL_Y0 + 3.0,
                AXIS_Z - bw / 2,
                AXIS_Z + bw / 2,
            )
        )
        stators.append(
            along_x(s - MAGNET_BOSS_H, s, 0, AXIS_Z, MAGNET_BOSS_D / 2)
            + along_x(s, s + v2.STATOR_PLATE_H, 0, AXIS_Z, mj.MOTOR_D / 2)
        )
        rotors.append(
            along_x(s + v2.STATOR_PLATE_H, s + MOTOR_BODY_H, 0, AXIS_Z, mj.MOTOR_D / 2)
        )
        dx = s + DRIVER_X
        drivers.append(
            box(
                dx - DRIVER_W / 2,
                dx + DRIVER_W / 2,
                RIB_Y1,
                RIB_Y1 + mj.PCB_T,
                DRIVER_Z0,
                DRIVER_Z0 + DRIVER_TALL,
            )
        )
        for x in CARRIER_SCREW_X:
            z_head = CARRIER_CB_DEPTH - M2_HEAD_H
            carrier_screws.append(
                bd.Pos(s + x, CARRIER_SCREW_Y, z_head)
                * bd.Cylinder(
                    M2_HEAD_D / 2,
                    M2_HEAD_H,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
                + bd.Pos(s + x, CARRIER_SCREW_Y, CARRIER_CB_DEPTH)
                * bd.Cylinder(
                    0.8,
                    CARRIER_SCREW_L,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
            )
    x1 = base_x1(n_motors)
    feet = [
        bd.Pos((BASE_X0 + x1) / 2, y, mj.FEET_RECESS)
        * bd.extrude(bd.Rectangle(*mj.FEET_SIZE), -mj.FEET_T)
        for y in feet_y(n_motors)
    ]
    groups = [
        ("screws", "gray20", screws),
        ("washers", "silver", washers),
        ("carrier screws", "gray20", carrier_screws),
        ("boards", "darkgreen", boards),
        ("wires", "black", wires),
        ("chips", "black", chips),
        ("stators", "gray30", stators),
        ("rotors", "dimgray", rotors),
        ("drivers", "navy", drivers),
        ("feet", "black", feet),
    ]
    out = []
    for label, color, children in groups:
        if not children:
            continue
        c = bd.Compound(children=children, label=label)
        c.color = bd.Color(color)
        out.append(c)
    return out


def check(base, carriers, n_motors):
    """Base and carriers are sound, and nothing cuts into anything."""
    for name, p in [("base", base)] + [
        (f"carrier {i}", c) for i, c in enumerate(carriers)
    ]:
        assert p.is_valid, f"{name} is not a valid solid"
        assert len(p.solids()) == 1, f"{name} fell apart into several solids"
    printed = [("base", base)] + [(f"carrier {i}", c) for i, c in enumerate(carriers)]
    for i, (na, a) in enumerate(printed):
        for nb, b in printed[i + 1 :]:
            clash = (a & b).volume
            assert clash < 0.01, f"{na} and {nb} overlap by {clash:.2f} mm3"
    for group in build_hardware(n_motors):
        for child in group.children:
            for name, p in printed:
                clash = (p & child).volume
                assert clash < 0.01, f"{group.label} cut {clash:.2f} mm3 into {name}"


def run():
    """Preview the jig with the motors, boards and screws in place."""
    base = build_base()
    base.label, base.color = "base", bd.Color("orange")
    carriers = bd.Compound(children=place_carriers(N_MOTORS), label="carriers")
    carriers.color = bd.Color("darkorange")
    show(base, carriers, *build_hardware(), reset_camera=Camera.RESET)


def export():
    carrier = build_carrier()
    # Print it lying on its stator face
    flat = bd.Rot(0, 90, 0) * carrier
    name = f"motor_wheel_jig_v3_carrier_p{PITCH:g}"
    bd.export_step(flat, f"{name}.step")
    bd.export_stl(flat, f"{name}.stl")
    bb = flat.bounding_box()
    print(
        f"Exported: {name}.step, {name}.stl  ({bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm)"
    )
    for n in (1, N_MOTORS):
        base = build_base(n)
        check(base, place_carriers(n), n)
        name = f"motor_wheel_jig_v3_base_{n}x_p{PITCH:g}"
        bd.export_step(base, f"{name}.step")
        bd.export_stl(base, f"{name}.stl")
        bb = base.bounding_box()
        print(
            f"Exported: {name}.step, {name}.stl  ({bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm)"
        )


if __name__ == "__main__":
    export()
