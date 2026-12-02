import itertools
import math
from pathlib import Path

import build123d as bd
from ocp_vscode import Camera, show

import motor_jig as mj
from motor_jig import DRIVER_D, MOTOR_D, PITCH, STANDOFF_SQUARE

# Hand-shaped haptic finger jig: the five motors of motor_jig.py laid out
# where the fingertips of a relaxed right hand rest, instead of in a row.
#
# The fingers fan out from a point in the palm. Each fingertip sits at its
# finger's length from that point, at an angle that keeps neighbouring
# motors at least PITCH apart, which typical fingers can spread to. The
# thumb sits back and to the left, turned in towards the fingers. Each
# driver goes straight out behind its motor, away from the palm, so the
# cables still run away from the hand.
#
# Plan coordinates: x to the right, y away from the user, origin at the
# middle fingertip. The template is printed 1:1 to rest a hand on before
# the base is printed.

# --- Hand (typical adult, fingertip distance from the palm point, mm) ---
PALM = (0.0, -100.0)
# (name, length from PALM, angle from straight ahead, + to the right)
FINGERS = [
    ("INDEX", 92.0, -22.0),
    ("MIDDLE", 100.0, 0.0),
    ("RING", 95.0, 22.0),
    ("LITTLE", 78.0, 45.0),
]
THUMB = ("THUMB", (-75.0, -70.0), -60.0)  # (name, tip position, pointing angle)

# --- Driver behind each motor (as motor_jig.py) ---
DRIVER_OFFSET = MOTOR_D / 2 + 3.0 + DRIVER_D / 2

# --- Tilt stand ---
# The plate prints flat like motor_jig's base and drops into a separate stand
# whose top slopes up away from the user. The stand is open underneath so
# the screws stay reachable, and its lip is lower than the cable channels so
# the cables still get out over it.
TILT = 10.0  # degrees, back edge up
STAND_FRONT_H = 6.0  # under the plate's front edge
STAND_WALL = 3.0
STAND_LEDGE = 4.0  # how far the plate rests in over the wall
STAND_LIP = 3.0
STAND_FIT = 0.3
# Foot ring on the table, with pockets for square rubber pads cut from the
# same 3 mm strips as motor_jig's feet: one at each corner of the outline
STAND_FOOT_W = 22.0
STAND_FOOT_T = 3.0
PAD = 15.5  # half a 31 mm strip, cut square
PAD_EDGE = 3.0  # pad pocket in from the outside edge
PAD_RECESS = 1.0  # 3 mm rubber stands 2 mm proud, as on motor_jig
PLATE_CORNER_R = 6.0
assert STAND_LIP < mj.BASE_H - mj.CHANNEL_DEPTH, "lip would block the cables"


def motors():
    """(name, centre, pointing angle in degrees) for each motor; the angle is
    the direction away from the palm, where the driver and cables go."""
    out = []
    for name, length, angle in FINGERS:
        a = math.radians(angle)
        out.append(
            (
                name,
                (PALM[0] + length * math.sin(a), PALM[1] + length * math.cos(a)),
                angle,
            )
        )
    name, tip, angle = THUMB
    return [(name, tip, angle), *out]


def driver_centre(centre, angle):
    a = math.radians(angle)
    return (
        centre[0] + DRIVER_OFFSET * math.sin(a),
        centre[1] + DRIVER_OFFSET * math.cos(a),
    )


def check():
    """Neighbouring motors must not touch; print the spacings."""
    ms = motors()
    for (n1, c1, _), (n2, c2, _) in itertools.pairwise(ms):
        d = math.dist(c1, c2)
        print(f"{n1:6s} - {n2:6s} {d:5.1f} mm between centres")
        assert d >= PITCH, (n1, n2, d)
    # No driver may sit over another motor or driver
    parts = [(c, MOTOR_D / 2) for _, c, _ in ms]
    parts += [(driver_centre(c, a), DRIVER_D / 2 * math.sqrt(2)) for _, c, a in ms]
    for i, (c1, r1) in enumerate(parts):
        for c2, r2 in parts[i + 1 :]:
            assert math.dist(c1, c2) > r1 + r2 - 4.0, (c1, c2)


def placement(centre, angle):
    """Moves motor_jig's single-motor station (motor at the origin, driver
    towards +Y) onto a hand position."""
    return bd.Pos(centre[0], centre[1], 0) * bd.Rot(0, 0, -angle)


def station_footprint():
    x0, y0 = mj.BASE_X0, mj.BASE_Y0
    x1, y1 = mj.base_x1(1), mj.BASE_Y1
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def plate_hull():
    """Convex hull of all the stations, counter-clockwise: one plate, with
    the palm area between thumb and fingers to rest on."""
    pts = []
    for _, c, a in motors():
        loc = placement(c, a)
        pts += [(loc * bd.Pos(x, y, 0)).position for x, y in station_footprint()]
    pts = sorted({(round(p.X, 6), round(p.Y, 6)) for p in pts})

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def plate_outline():
    """The plate's outline: the hull with its corners rounded."""
    face = bd.Face(
        bd.Wire.make_polygon([bd.Vector(*p) for p in plate_hull()], close=True)
    )
    return bd.fillet(face.vertices(), PLATE_CORNER_R)


def station_features():
    """motor_jig's single-motor base split into what it cuts from a plain
    plate (screw seats, cable channel) and what it adds (driver posts)."""
    x0, y0 = mj.BASE_X0, mj.BASE_Y0
    x1, y1 = mj.base_x1(1), mj.BASE_Y1
    # The same rounded outline as motor_jig's base, so the difference holds
    # only its features and not slivers from the rounded corners
    block = bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, 0) * bd.extrude(
        bd.RectangleRounded(x1 - x0, y1 - y0, radius=mj.BASE_CORNER_R), mj.BASE_H
    )
    base = mj.build_base(1).part
    # The channel runs out through the station's back edge; carry it a
    # little further so it also opens through the plate's edge
    channel_out = bd.Pos(0, y1 + 5, mj.BASE_H) * bd.Box(
        mj.CHANNEL_W,
        12,
        mj.CHANNEL_DEPTH,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
    )
    return (block - base) + channel_out, base - block


def build_plate():
    """The hand-shaped base, flat as printed: z = 0 its underside."""
    cuts, posts = station_features()
    plate = bd.extrude(plate_outline(), mj.BASE_H)
    for _, c, a in motors():
        loc = placement(c, a)
        plate = plate - loc * cuts + loc * posts
    return plate


def tilt():
    """Plate frame to world: back edge raised by TILT, pivoting on the front
    edge, which sits STAND_FRONT_H above the table."""
    y_front = plate_outline().bounding_box().min.Y
    return bd.Pos(0, 0, STAND_FRONT_H) * bd.Rot(TILT, 0, 0) * bd.Pos(0, -y_front, 0)


def to_table(points):
    """Plate-frame outline points straight down onto the table, as (x, y)."""
    t = tilt()
    return [
        ((t * bd.Pos(x, y, 0)).position.X, (t * bd.Pos(x, y, 0)).position.Y)
        for x, y in points
    ]


def inset(points, d):
    """Convex polygon with each edge moved inwards by d, corners kept sharp."""
    n = len(points)
    lines = []
    for i in range(n):
        (x0, y0), (x1, y1) = points[i], points[(i + 1) % n]
        tx, ty = x1 - x0, y1 - y0
        length = math.hypot(tx, ty)
        tx, ty = tx / length, ty / length
        lines.append(((x0 - ty * d, y0 + tx * d), (tx, ty)))  # inward normal for CCW
    out = []
    for (p, r), (q, u) in zip(lines[-1:] + lines[:-1], lines):
        k = ((q[0] - p[0]) * u[1] - (q[1] - p[1]) * u[0]) / (r[0] * u[1] - r[1] * u[0])
        out.append((p[0] + r[0] * k, p[1] + r[1] * k))
    return out


def build_stand():
    """Open stand that holds the plate at TILT. Its walls stand straight up
    from a foot ring on the table, whose rubber pads keep it from sliding
    when the fingers press forward down the slope."""
    t = tilt()
    outline = plate_outline()

    # Outline sampled finely enough that the rounded corners stay round
    def sampled(face):
        w = face.faces()[0].outer_wire()
        return [(w @ (i / 400)).X for i in range(400)], [
            (w @ (i / 400)).Y for i in range(400)
        ]

    def on_table(face):
        xs, ys = sampled(face)
        pts = to_table(list(zip(xs, ys)))
        return bd.Face(
            bd.Wire.make_polygon([bd.Vector(x, y) for x, y in pts], close=True)
        )

    outer = on_table(bd.offset(outline, STAND_FIT + STAND_WALL))
    inner = on_table(bd.offset(outline, -STAND_LEDGE))
    height = 200.0
    # One solid with one hollow taken out: walls above the foot ring, the
    # foot's opening all the way through. Joining a separate foot onto
    # walls with the same many-sided outside gives an invalid solid.
    hollow = bd.Pos(0, 0, STAND_FOOT_T) * bd.extrude(inner, height) + bd.extrude(
        bd.offset(outer, -STAND_FOOT_W), height
    )
    # Everything under the plate's underside
    below = t * bd.Box(
        1000, 1000, 1000, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX)
    )
    stand = (bd.extrude(outer, height) & below) - hollow
    stand += t * bd.extrude(
        bd.offset(outline, STAND_FIT + STAND_WALL) - bd.offset(outline, STAND_FIT),
        STAND_LIP,
    )
    # Rubber pad pockets at the outline's corners, in the foot's underside
    corners = inset(to_table(plate_hull()), PAD_EDGE + PAD / 2 - STAND_FIT - STAND_WALL)
    for x, y in corners:
        stand -= bd.Pos(x, y, 0) * bd.Box(
            PAD + 2 * mj.FIT,
            PAD + 2 * mj.FIT,
            PAD_RECESS,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
    return stand


def run():
    """Preview the tilted plate on its stand with the motors and drivers."""
    t = tilt()
    plate = t * build_plate()
    plate.label, plate.color = "plate", bd.Color("orange")
    stand = build_stand()
    stand.label, stand.color = "stand", bd.Color(0.35, 0.35, 0.38)
    parts = [plate, stand]
    for name, c, a in motors():
        loc = t * placement(c, a)
        for g in mj.build_hardware(1):
            if not g.children:
                continue
            moved = bd.Compound(
                children=[loc * ch for ch in g.children], label=f"{g.label}_{name}"
            )
            moved.color = g.color
            parts.append(moved)
    show(*parts, reset_camera=Camera.RESET)


def xyz(v):
    return [v.X, v.Y, v.Z]


def export_render_scene(out_dir):
    """Meshes and placements for the Blender video, Z up in mm: the plate,
    stand and boards as placed, one rotor in its own frame, and for each
    motor where its rotor sits and where its fingertip rests."""
    import json

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    t = tilt()
    groups = {g.label: g for g in mj.build_hardware(1)}
    pcb_z = mj.BASE_H + mj.STANDOFF_H
    rotor_z = pcb_z + mj.PCB_T + mj.STATOR_GAP
    stator_h = mj.MOTOR_H * 0.45
    stator = bd.Pos(0, 0, rotor_z) * bd.Cylinder(
        mj.MOTOR_D / 2 - 1.5,
        stator_h,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    # Rotor bell in its own frame: axis on Z, underside at z = 0
    rotor = bd.Pos(0, 0, stator_h) * bd.Cylinder(
        mj.MOTOR_D / 2,
        mj.MOTOR_H - stator_h,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    rotor += bd.Pos(0, 0, mj.MOTOR_H) * bd.Cylinder(
        mj.SHAFT_D / 2,
        mj.SHAFT_H,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    # A mark on the rotor so its turning shows
    rotor += bd.Pos(mj.MOTOR_D / 2 - 4, 0, mj.MOTOR_H) * bd.Box(
        6, 2, 0.4, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )
    bd.export_stl(rotor, out / "rotor.stl")

    meshes = {"plate": [t * build_plate()], "stand": [build_stand()]}
    motors_out = []
    for name, c, a in motors():
        loc = t * placement(c, a)
        meshes.setdefault("boards", []).extend(
            loc * ch for ch in groups["drivers"].children
        )
        meshes.setdefault("encoders", []).extend(
            loc * ch for ch in groups["encoders"].children
        )
        meshes.setdefault("brass", []).extend(
            loc * ch for ch in groups["standoffs"].children
        )
        meshes.setdefault("stators", []).append(loc * stator)
        frame = loc * bd.Pos(0, 0, rotor_z)
        origin = (frame * bd.Pos(0, 0, 0)).position
        axes = [
            xyz((frame * bd.Pos(*e)).position - origin)
            for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))
        ]
        origin = xyz(origin)
        top = (frame * bd.Pos(0, 0, mj.MOTOR_H)).position
        motors_out.append(
            {
                "name": name,
                # Rows of the 4x4 placement: rotor frame to world, mm
                "matrix": [[*(ax[i] for ax in axes), origin[i]] for i in range(3)]
                + [[0, 0, 0, 1]],
                "top": xyz(top),
            }
        )
    for label, parts in meshes.items():
        bd.export_stl(bd.Compound(children=parts), out / f"{label}.stl", tolerance=0.02)
    palm = (t * bd.Pos(PALM[0], PALM[1] + 10, 45)).position
    up = (t * bd.Pos(0, 0, 1)).position - (t * bd.Pos(0, 0, 0)).position
    (out / "scene.json").write_text(
        json.dumps(
            {"motors": motors_out, "palm": xyz(palm), "up": xyz(up)},
            indent=1,
        )
    )


def template_svg():
    """A4 landscape page with the motors at 1:1, to rest a right hand on."""
    page_w, page_h = 297.0, 210.0
    ms = motors()
    xs = [c[0] for _, c, _ in ms] + [driver_centre(c, a)[0] for _, c, a in ms]
    ys = [c[1] for _, c, _ in ms] + [driver_centre(c, a)[1] for _, c, a in ms]
    # Centre on the parts' full extent, drivers included
    reach = DRIVER_D * math.sqrt(2) / 2
    ox = page_w / 2 - (min(xs) + max(xs)) / 2
    oy = 24 + max(ys) + reach

    def pt(x, y):
        return ox + x, oy - y

    out = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{page_w}mm" '
            f'height="{page_h}mm" viewBox="0 0 {page_w} {page_h}" '
            'font-family="Helvetica, Arial, sans-serif">'
        ),
        f'<rect width="{page_w}" height="{page_h}" fill="white"/>',
        (
            f'<text x="{page_w / 2}" y="18" font-size="8" font-weight="bold" '
            'text-anchor="middle">MOTOR JIG, RIGHT HAND, 1:1</text>'
        ),
    ]
    for name, c, angle in ms:
        x, y = pt(*c)
        dx, dy = pt(*driver_centre(c, angle))
        h = STANDOFF_SQUARE / 2
        out += [
            (
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{MOTOR_D / 2}" fill="#eee" '
                'stroke="black" stroke-width="0.3"/>'
            ),
            (
                f'<path d="M{x - 5:.2f} {y:.2f}H{x + 5:.2f}M{x:.2f} {y - 5:.2f}V{y + 5:.2f}" '
                'stroke="black" stroke-width="0.15"/>'
            ),
            (
                f'<rect x="{dx - DRIVER_D / 2:.2f}" y="{dy - DRIVER_D / 2:.2f}" '
                f'width="{DRIVER_D}" height="{DRIVER_D}" fill="none" stroke="#888" '
                f'stroke-width="0.2" stroke-dasharray="1.5 1" '
                f'transform="rotate({angle:.2f} {dx:.2f} {dy:.2f})"/>'
            ),
            (
                f'<rect x="{x - h:.2f}" y="{y - h:.2f}" width="{2 * h}" height="{2 * h}" '
                f'fill="none" stroke="#bbb" stroke-width="0.15" '
                f'transform="rotate({angle:.2f} {x:.2f} {y:.2f})"/>'
            ),
            (
                f'<text x="{x:.2f}" y="{y + 11:.2f}" font-size="3.5" '
                f'text-anchor="middle">{name}</text>'
            ),
        ]
    px, py = pt(*PALM)
    out += [
        (
            f'<ellipse cx="{px:.2f}" cy="{py + 5:.2f}" rx="38" ry="22" fill="none" '
            'stroke="#aaa" stroke-width="0.2" stroke-dasharray="3 2"/>'
        ),
        (
            f'<text x="{px:.2f}" y="{py + 8:.2f}" font-size="4" fill="#888" '
            'text-anchor="middle">PALM</text>'
        ),
    ]
    # Scale check both ways
    sx, sy = 12.0, page_h - 18
    vx, vy = page_w - 12.0, page_h - 120
    out += [
        (
            f'<path d="M{sx} {sy}H{sx + 100}M{sx} {sy - 3}V{sy + 3}M{sx + 100} {sy - 3}'
            f'V{sy + 3}" stroke="black" stroke-width="0.3"/>'
        ),
        (
            f'<path d="M{vx} {vy}V{vy + 100}M{vx - 3} {vy}H{vx + 3}M{vx - 3} {vy + 100}'
            f'H{vx + 3}" stroke="black" stroke-width="0.3"/>'
        ),
        (
            f'<text x="{sx}" y="{sy + 8}" font-size="3.5">'
            "Print at 100 %, single-sided. Both lines must measure 100 mm.</text>"
        ),
        "</svg>",
    ]
    return "\n".join(out)


def portrait(svg):
    """The landscape template turned onto a portrait A4 page: printers put
    A4 in portrait and cut off a landscape page instead of turning it."""
    body = svg.split(">", 1)[1]
    body = body.rsplit("</svg>", 1)[0]
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" '
        'viewBox="0 0 210 297" font-family="Helvetica, Arial, sans-serif">'
        f'<g transform="translate(210 0) rotate(90)">{body}</g></svg>'
    )


def export():
    check()
    Path("motor_hand_jig_template.svg").write_text(portrait(template_svg()))
    for name, part in (
        ("motor_hand_jig_plate", build_plate()),
        ("motor_hand_jig_stand", build_stand()),
    ):
        assert part.is_valid, name
        bd.export_step(part, f"{name}.step")
        bd.export_stl(part, f"{name}.stl")
        bb = part.bounding_box()
        print(
            f"Exported: {name}  {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm"
        )
    # Print one-sided at 100 %: the office Brother defaults to duplex.
    #   rsvg-convert -f pdf -o motor_hand_jig_template.pdf motor_hand_jig_template.svg
    #   lp -o sides=one-sided -o Duplex=None -o print-scaling=none \
    #     motor_hand_jig_template.pdf


if __name__ == "__main__":
    export()
