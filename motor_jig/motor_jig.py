import build123d as bd
from ocp_vscode import Camera, show

# Haptic finger jig: five DFRobot FIT1034 2804 BLDC motors (AS5600 encoder)
# in a row, rotor up, with a DFRobot DRI0058 SimpleFOCmini driver behind each.
#
# The motor ships with its encoder PCB already mounted on four brass M2.5 hex
# standoffs whose female ends face away from the motor. The motor therefore
# stands on those standoffs, and 4x M2.5 screws come up through counterbored
# holes in the base into them. Screw heads sit underneath, so the anti-slip
# rubber strips are placed clear of them.

# --- Motor (FIT1034 drawing + photos) ---
MOTOR_D = 34.5
STANDOFF_SQUARE = 13.4  # standoffs sit on the stator's 4x M2.5 pattern
ENC_CONNECTOR_W = 8.25  # GH1.25 4-pin, side entry, on the standoff side
ENC_CONNECTOR_R = 9.6  # inner edge of the connector from the motor axis
# The encoder connector and the motor phase wires both leave on the side
# facing the driver (+Y), so cables only run backwards.

# --- SimpleFOCmini driver (DRI0058 drawing) ---
DRIVER_D = 21.5
DRIVER_HOLE_DX = 22.0
DRIVER_HOLE_DY = 17.5

# --- Layout ---
N_MOTORS = 5
PITCH = 36.0  # 1.5 mm between rotors

# --- Screws ---
# Loose fits: small printed holes come out undersized, and the slack lets the
# screws find the standoffs even if their pattern is a little off.
M25_CLEARANCE = 3.1
M25_HEAD_D = 4.5  # DIN 912 socket head, as in the 3dverk M2-M5 kit
M25_HEAD_H = 2.4
M25_HEAD_CLEARANCE = M25_HEAD_D + 0.9
CLAMP_T = 3.0  # plate under the screw head: M2.5x6 leaves 3 mm in the standoff
# Ruthex M2x4 heat-set insert (3.6 mm OD) for the driver screws; the extra
# depth takes the plastic the insert pushes ahead of it and the M2x6 screw
# tip (6 - 1.6 mm board = 4.4 mm).
M2_INSERT_HOLE = 3.2
M2_INSERT_L = 4.0
M2_INSERT_HOLE_DEPTH = M2_INSERT_L + 1.0

# --- Base ---
FIT = 0.2
# Just deep enough to recess the screw heads below the plate
HEAD_RECESS = 0.6
BASE_H = CLAMP_T + M25_HEAD_H + HEAD_RECESS
COUNTERBORE_DEPTH = BASE_H - CLAMP_T
# The counterbore roof prints as a bridge. Bridging it in one go strings
# across the screw hole, so the roof steps in one layer at a time: a slot,
# then a square, then the round hole, each bridged onto the layer below.
LAYER_H = 0.2
# Extra room under the encoder connectors in case the standoffs are shorter
# than the connectors are tall, and a route for the plugs and cables.
CHANNEL_W = ENC_CONNECTOR_W + 2.5
CHANNEL_DEPTH = 2.5
CHANNEL_START = ENC_CONNECTOR_R - 0.1
MARGIN = 4.0
DRIVER_Y = MOTOR_D / 2 + 3.0 + DRIVER_D / 2
DRIVER_POST_D = 6.0  # ~1.4 mm wall around the insert
DRIVER_POST_H = 4.0
# The 115 x 31 mm strips are cut in half lengthwise, so the front ledge only
# has to take a half strip. The cut edge leaves two square corners, so the
# recess corners are nearly square too.
FEET_SIZE = (115.0, 31.0 / 2)
FEET_RECESS_CORNER_R = 0.5
FEET_RECESS = 1.0
FEET_EDGE = 2.0
# The front strip has to clear the screw heads, which sets the front ledge.
FEET_SCREW_CLEARANCE = 1.0
BASE_Y0 = -(
    STANDOFF_SQUARE / 2
    + M25_HEAD_CLEARANCE / 2
    + FEET_SCREW_CLEARANCE
    + FEET_SIZE[1]
    + FEET_EDGE
)
BASE_Y1 = DRIVER_Y + DRIVER_D / 2 + MARGIN
BASE_X0 = -MOTOR_D / 2 - FIT - MARGIN
BASE_CORNER_R = 6.0

# The channel (from the top) may pass over a counterbore (from below) as long
# as some plastic is left between them.
assert (
    CHANNEL_START > STANDOFF_SQUARE / 2 + M25_HEAD_CLEARANCE / 2
    or BASE_H - CHANNEL_DEPTH - COUNTERBORE_DEPTH >= 0.4
), "channel would cut into the counterbores"


def motor_x(i):
    return i * PITCH


def base_x1(n_motors):
    return (n_motors - 1) * PITCH + MOTOR_D / 2 + FIT + MARGIN


def standoff_locations(x):
    h = STANDOFF_SQUARE / 2
    return [(x + dx, dy) for dx in (-h, h) for dy in (-h, h)]


def build_base(n_motors=N_MOTORS):
    x1 = base_x1(n_motors)
    with bd.BuildPart() as part:
        with (
            bd.BuildSketch(),
            bd.Locations(((BASE_X0 + x1) / 2, (BASE_Y0 + BASE_Y1) / 2)),
        ):
            bd.RectangleRounded(x1 - BASE_X0, BASE_Y1 - BASE_Y0, radius=BASE_CORNER_R)
        bd.extrude(amount=BASE_H)

        for i in range(n_motors):
            x = motor_x(i)
            # Screws up into the standoffs, heads recessed from below
            with bd.Locations(*[(px, py, BASE_H) for px, py in standoff_locations(x)]):
                bd.Hole(M25_CLEARANCE / 2)
            with bd.BuildSketch(), bd.Locations(*standoff_locations(x)):
                bd.Circle(M25_HEAD_CLEARANCE / 2)
            bd.extrude(amount=COUNTERBORE_DEPTH, mode=bd.Mode.SUBTRACT)
            for layer, size in enumerate(
                ((M25_HEAD_CLEARANCE, M25_CLEARANCE), (M25_CLEARANCE, M25_CLEARANCE))
            ):
                with (
                    bd.BuildSketch(
                        bd.Plane.XY.offset(COUNTERBORE_DEPTH + layer * LAYER_H)
                    ),
                    bd.Locations(*standoff_locations(x)),
                ):
                    bd.Rectangle(*size)
                bd.extrude(amount=LAYER_H, mode=bd.Mode.SUBTRACT)

            # Connector relief + cable run back under the driver to the edge
            y0, y1 = CHANNEL_START, BASE_Y1 + 1
            with bd.Locations((x, (y0 + y1) / 2, BASE_H)):
                bd.Box(
                    CHANNEL_W,
                    y1 - y0,
                    CHANNEL_DEPTH,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                    mode=bd.Mode.SUBTRACT,
                )

            # Driver posts with M2 heat-set insert holes
            driver_holes = [
                (x + dx, DRIVER_Y + dy)
                for dx in (-DRIVER_HOLE_DX / 2, DRIVER_HOLE_DX / 2)
                for dy in (-DRIVER_HOLE_DY / 2, DRIVER_HOLE_DY / 2)
            ]
            with (
                bd.BuildSketch(bd.Plane.XY.offset(BASE_H)),
                bd.Locations(*driver_holes),
            ):
                bd.Circle(DRIVER_POST_D / 2)
            bd.extrude(amount=DRIVER_POST_H)
            with bd.Locations(
                *[(hx, hy, BASE_H + DRIVER_POST_H) for hx, hy in driver_holes]
            ):
                bd.Hole(M2_INSERT_HOLE / 2, depth=M2_INSERT_HOLE_DEPTH)

        # Recesses for the anti-slip rubber strips, when the base is long
        # enough to take them (a single-motor test base is not).
        if x1 - BASE_X0 < FEET_SIZE[0] + 2 * FIT + 2 * MARGIN:
            return part
        cx = (BASE_X0 + x1) / 2
        feet_y = [
            BASE_Y0 + FEET_EDGE + FEET_SIZE[1] / 2,
            BASE_Y1 - FEET_EDGE - FEET_SIZE[1] / 2,
        ]
        with bd.BuildSketch(), bd.Locations(*[(cx, y) for y in feet_y]):
            bd.RectangleRounded(
                FEET_SIZE[0] + 2 * FIT,
                FEET_SIZE[1] + 2 * FIT,
                radius=FEET_RECESS_CORNER_R,
            )
        bd.extrude(amount=FEET_RECESS, mode=bd.Mode.SUBTRACT)
    return part


# --- Preview-only stand-ins for the purchased parts ---
# Rough sizes, only used to check the stack-up visually; they are not exported.
M25_SCREW_L = 6.0
STANDOFF_H = 6.0
STANDOFF_AF = 5.0
ENC_PCB_D = 30.0
PCB_T = 1.6
ENC_CONNECTOR_H = 4.0  # hangs below the encoder PCB
ENC_CONNECTOR_DEPTH = 5.0
STATOR_GAP = 1.0
MOTOR_H = 12.0
SHAFT_D = 4.0
SHAFT_H = 3.0
DRIVER_PCB = (26.0, DRIVER_D)
DRIVER_COMPONENT_H = 2.0
FEET_T = 1.5


def build_hardware(n_motors=N_MOTORS):
    """Motors, encoder boards, standoffs, screws, drivers and feet in place."""
    screws, standoffs, encoders, motors, drivers, feet = [], [], [], [], [], []
    pcb_z = BASE_H + STANDOFF_H
    motor_z = pcb_z + PCB_T + STATOR_GAP
    for i in range(n_motors):
        x = motor_x(i)
        for px, py in standoff_locations(x):
            head_z = COUNTERBORE_DEPTH - M25_HEAD_H
            screws.append(
                bd.Pos(px, py, head_z)
                * bd.Cylinder(
                    M25_HEAD_D / 2,
                    M25_HEAD_H,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
                + bd.Pos(px, py, COUNTERBORE_DEPTH)
                * bd.Cylinder(
                    1.25,
                    M25_SCREW_L,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
            )
            standoffs.append(
                bd.Pos(px, py, BASE_H)
                * bd.extrude(
                    bd.RegularPolygon(STANDOFF_AF / 2, 6, major_radius=False),
                    STANDOFF_H,
                )
            )
        encoders.append(
            bd.Pos(x, 0, pcb_z)
            * bd.Cylinder(
                ENC_PCB_D / 2,
                PCB_T,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        )
        encoders.append(
            bd.Pos(x, ENC_CONNECTOR_R + ENC_CONNECTOR_DEPTH / 2, pcb_z)
            * bd.Box(
                ENC_CONNECTOR_W,
                ENC_CONNECTOR_DEPTH,
                ENC_CONNECTOR_H,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
            )
        )
        motors.append(
            bd.Pos(x, 0, motor_z)
            * bd.Cylinder(
                MOTOR_D / 2,
                MOTOR_H,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
            + bd.Pos(x, 0, motor_z + MOTOR_H)
            * bd.Cylinder(
                SHAFT_D / 2,
                SHAFT_H,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        )
        driver_z = BASE_H + DRIVER_POST_H
        drivers.append(
            bd.Pos(x, DRIVER_Y, driver_z)
            * bd.Box(
                *DRIVER_PCB,
                PCB_T,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
            + bd.Pos(x, DRIVER_Y, driver_z + PCB_T)
            * bd.Box(
                DRIVER_PCB[0] - 8,
                DRIVER_PCB[1] - 8,
                DRIVER_COMPONENT_H,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        )
    x1 = base_x1(n_motors)
    if x1 - BASE_X0 >= FEET_SIZE[0] + 2 * FIT + 2 * MARGIN:
        cx = (BASE_X0 + x1) / 2
        for y in (
            BASE_Y0 + FEET_EDGE + FEET_SIZE[1] / 2,
            BASE_Y1 - FEET_EDGE - FEET_SIZE[1] / 2,
        ):
            feet.append(
                bd.Pos(cx, y, FEET_RECESS)
                * bd.extrude(bd.Rectangle(*FEET_SIZE), -FEET_T)
            )

    def group(label, color, parts):
        c = bd.Compound(children=parts, label=label)
        c.color = bd.Color(color)
        return c

    return [
        group("screws", "gray20", screws),
        group("standoffs", "goldenrod", standoffs),
        group("encoders", "darkgreen", encoders),
        group("motors", "dimgray", motors),
        group("drivers", "navy", drivers),
        group("feet", "black", feet),
    ]


def run(section_y=None):
    """Preview the base with the motors, boards and screws in place,
    optionally cut along the XZ plane at section_y, keeping the back half
    (0 cuts through the motor axes, -STANDOFF_SQUARE / 2 through the front
    screws)."""
    base = build_base().part
    base.label, base.color = "base", bd.Color("orange")
    parts = [base, *build_hardware()]
    if section_y is not None:
        keep = bd.Pos(0, section_y, 0) * bd.Box(
            1000, 1000, 1000, align=(bd.Align.CENTER, bd.Align.MIN, bd.Align.CENTER)
        )
        cut_parts = []
        for g in parts:
            children = g.children or [g]
            # Intersecting a part that lies wholly outside gives an empty Part
            kept = [c & keep for c in children if c.bounding_box().max.Y > section_y]
            if not kept:
                continue
            c = bd.Compound(children=kept, label=g.label)
            c.color = g.color
            cut_parts.append(c)
        parts = cut_parts
    show(*parts, reset_camera=Camera.RESET)


def export():
    for n in (1, N_MOTORS):
        base = build_base(n).part
        assert base is not None and base.is_valid
        name = f"motor_jig_base_{n}x_p{PITCH:g}"
        bd.export_step(base, f"{name}.step")
        bd.export_stl(base, f"{name}.stl")
        print(f"Exported: {name}.step, {name}.stl")
        print(f"  {base_x1(n) - BASE_X0:.1f} x {BASE_Y1 - BASE_Y0:.1f} x {BASE_H:g} mm")


if __name__ == "__main__":
    export()
