import build123d as bd
from ocp_vscode import Camera, show

import motor_jig as mj

# Haptic finger jig, wheel variant: the same five FIT1034 motors, but with
# their shafts horizontal along the row, so each rotor stands on edge like a
# scroll wheel and the finger rolls its rim from the front.
#
# Each motor bolts to its own upright fin with the same M2.5x6 screws into
# its encoder standoffs; the screw heads sit on the fin's far side, in the
# bay of the previous motor. Mount the motors from the last one towards the
# first, as each motor covers the screw heads of the one after it.
#
# The motor (+X from its fin) and the encoder connector (+Y, towards the
# driver) keep the same layout as motor_jig.py, only rotated so the motor's
# axis points along +X.

# --- Layout ---
N_MOTORS = mj.N_MOTORS
PITCH = mj.PITCH
FIN_T = mj.CLAMP_T  # M2.5x6 leaves 3 mm in the standoff
RIM_CLEARANCE = 3.0  # rotor rim above the base
FIN_R = 14.0  # around the axis, covers the standoffs and screw heads
FIN_ROOT_HALF_W = 18.0  # wider at the base for stiffness, clear of the drivers

# --- Base ---
BASE_H = 4.0  # no counterbores in the base any more
AXIS_Z = BASE_H + RIM_CLEARANCE + mj.MOTOR_D / 2
# Fin, standoffs, encoder board and motor, measured from the fin's motor face
MOTOR_STACK = mj.STANDOFF_H + mj.PCB_T + mj.STATOR_GAP + mj.MOTOR_H + mj.SHAFT_H
DRIVER_X = MOTOR_STACK / 2  # driver centred behind its motor
DRIVER_PILOT_DEPTH = BASE_H + mj.DRIVER_POST_H - 1.0
BASE_X0 = -FIN_T - mj.M25_HEAD_H - mj.MARGIN
BASE_Y0 = -mj.MOTOR_D / 2 - mj.MARGIN
BASE_Y1 = mj.BASE_Y1
BASE_CORNER_R = mj.BASE_CORNER_R

# A finger needs the rim; the next fin's screw heads must clear the shaft end.
assert PITCH - FIN_T - mj.M25_HEAD_H > MOTOR_STACK, "motors collide with fins"
# The drivers overlap the fins along X, so they have to stay behind them.
assert FIN_ROOT_HALF_W < mj.DRIVER_Y - mj.DRIVER_HOLE_DY / 2 - mj.DRIVER_POST_D / 2, (
    "driver posts hit the fins"
)


def fin_x(i):
    """Motor face of fin i; the fin itself is FIN_T thick towards -X."""
    return i * PITCH


def base_x1(n_motors):
    return fin_x(n_motors - 1) + MOTOR_STACK + mj.MARGIN


def standoff_yz():
    """Standoff positions (y, z) on a fin, from motor_jig's (x, y) pattern."""
    return [(py, AXIS_Z - px) for px, py in mj.standoff_locations(0)]


def driver_holes(i):
    x = fin_x(i) + DRIVER_X
    return [
        (x + dx, mj.DRIVER_Y + dy)
        for dx in (-mj.DRIVER_HOLE_DX / 2, mj.DRIVER_HOLE_DX / 2)
        for dy in (-mj.DRIVER_HOLE_DY / 2, mj.DRIVER_HOLE_DY / 2)
    ]


def build_fin():
    """One fin at x = 0, standing on the base, motor face at +X."""
    with bd.BuildPart() as fin:
        with bd.BuildSketch(bd.Plane.YZ.offset(-FIN_T)):
            with bd.BuildLine():
                bd.Polyline(
                    (-FIN_R, AXIS_Z),
                    (-FIN_ROOT_HALF_W, BASE_H - 0.1),
                    (FIN_ROOT_HALF_W, BASE_H - 0.1),
                    (FIN_R, AXIS_Z),
                    close=True,
                )
            bd.make_face()
            with bd.Locations((0, AXIS_Z)):
                bd.Circle(FIN_R)
        bd.extrude(amount=FIN_T)
        with (
            bd.BuildSketch(bd.Plane.YZ.offset(-FIN_T)),
            bd.Locations(*standoff_yz()),
        ):
            bd.Circle(mj.M25_CLEARANCE / 2)
        bd.extrude(amount=FIN_T, mode=bd.Mode.SUBTRACT)
    return fin.part


def build_base(n_motors=N_MOTORS):
    x1 = base_x1(n_motors)
    with bd.BuildPart() as part:
        with (
            bd.BuildSketch(),
            bd.Locations(((BASE_X0 + x1) / 2, (BASE_Y0 + BASE_Y1) / 2)),
        ):
            bd.RectangleRounded(x1 - BASE_X0, BASE_Y1 - BASE_Y0, radius=BASE_CORNER_R)
        bd.extrude(amount=BASE_H)

        fin = build_fin()
        for i in range(n_motors):
            bd.insert(bd.Pos(fin_x(i), 0, 0) * fin)

            # Driver posts with M2 pilot holes
            holes = driver_holes(i)
            with (
                bd.BuildSketch(bd.Plane.XY.offset(BASE_H)),
                bd.Locations(*holes),
            ):
                bd.Circle(mj.DRIVER_POST_D / 2)
            bd.extrude(amount=mj.DRIVER_POST_H)
            with bd.Locations(
                *[(hx, hy, BASE_H + mj.DRIVER_POST_H) for hx, hy in holes]
            ):
                bd.Hole(mj.M2_PILOT / 2, depth=DRIVER_PILOT_DEPTH)

        # Recesses for the half rubber strips along the front and back edges;
        # nothing pokes out of the bottom here, so they can go anywhere.
        if x1 - BASE_X0 >= mj.FEET_SIZE[0] + 2 * mj.FIT + 2 * mj.MARGIN:
            cx = (BASE_X0 + x1) / 2
            feet_y = [
                BASE_Y0 + mj.FEET_EDGE + mj.FEET_SIZE[1] / 2,
                BASE_Y1 - mj.FEET_EDGE - mj.FEET_SIZE[1] / 2,
            ]
            with bd.BuildSketch(), bd.Locations(*[(cx, y) for y in feet_y]):
                bd.RectangleRounded(
                    mj.FEET_SIZE[0] + 2 * mj.FIT,
                    mj.FEET_SIZE[1] + 2 * mj.FIT,
                    radius=mj.FEET_RECESS_CORNER_R,
                )
            bd.extrude(amount=mj.FEET_RECESS, mode=bd.Mode.SUBTRACT)
    return part


def build_hardware(n_motors=N_MOTORS):
    """motor_jig's stand-ins for one motor, turned onto its side per fin."""
    single = {g.label: g for g in mj.build_hardware(1)}
    # In motor_jig the motor axis is +Z and the base top (= fin motor face)
    # sits at z = mj.BASE_H; turn +Z into +X and move that face onto the fin.
    groups = []
    for label in ("screws", "standoffs", "encoders", "motors"):
        children = []
        for i in range(n_motors):
            place = bd.Pos(fin_x(i) - mj.BASE_H, 0, AXIS_Z) * bd.Rot(0, 90, 0)
            children += [place * c for c in single[label].children]
        groups.append((label, single[label].color, children))

    drivers = []
    for i in range(n_motors):
        x = fin_x(i) + DRIVER_X
        z = BASE_H + mj.DRIVER_POST_H
        drivers.append(
            bd.Pos(x, mj.DRIVER_Y, z)
            * bd.Box(
                *mj.DRIVER_PCB,
                mj.PCB_T,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
            + bd.Pos(x, mj.DRIVER_Y, z + mj.PCB_T)
            * bd.Box(
                mj.DRIVER_PCB[0] - 8,
                mj.DRIVER_PCB[1] - 8,
                mj.DRIVER_COMPONENT_H,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        )
    groups.append(("drivers", bd.Color("navy"), drivers))

    out = []
    for label, color, children in groups:
        c = bd.Compound(children=children, label=label)
        c.color = color
        out.append(c)
    return out


def run(section_y=None):
    """Preview the wheel jig with the motors, boards and screws in place,
    optionally cut along the XZ plane at section_y, keeping the back half."""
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
        name = f"motor_wheel_jig_base_{n}x_p{PITCH:g}"
        bd.export_step(base, f"{name}.step")
        bd.export_stl(base, f"{name}.stl")
        print(f"Exported: {name}.step, {name}.stl")
        bb = base.bounding_box()
        print(f"  {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")


if __name__ == "__main__":
    export()
