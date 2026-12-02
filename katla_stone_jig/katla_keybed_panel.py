import math
from pathlib import Path

import build123d as bd
from drawing_sheet import PAGE_H, PAGE_W, Sheet, loop, num, xy
from ocp_vscode import Camera, show

import katla_stone_jig as k

# Side panels for Katla with a 37-key keybed in front of it, 3D printed.
#
# Katla stands raised on the two panels, its front lip over the keybed's
# back rail; the keybed sits on the table between them. Each panel is the
# lava stone's outline (Katla's side plus an even 2 mm overhang) run down to
# the table, with a step forward at the height of the black keys out to the
# front of the keys. It screws on with Katla's own three M4 side holes.
#
# The keybed is narrower than Katla and about centred on it, but its end PCBs
# stick out past Katla's side walls, the right one much further. A pocket in
# the inside face of each panel, in front of and under Katla, clears them;
# the pocket is open at the bottom so the panels slide on over the ends. The
# pockets differ, so the right panel is the left one's mirror image apart
# from its pocket.
#
# Same frame as katla_stone_jig: the left side laid flat as seen from
# outside, x from Katla's outer back face towards the front, y up from its
# underside; the panel's inside face on z = 0, its outside face up. The right
# panel is built the same way and mirrored.
#
# Keybed numbers measured on the keybed 2026-10-27 and -28, the paper
# template held against it (holes line up).

# --- Setup ---
KATLA_ON_RAIL = 30.0  # Katla's underside above the table, resting on the rail
# The panels lift Katla a little off the rail, so it rests on them and
# not on the keybed
RAIL_GAP = 2.0
KATLA_RAISE = KATLA_ON_RAIL + RAIL_GAP  # Katla's underside above the table
RAIL_OVERLAP = 30.0  # Katla's front edge past the keybed's back rail
KEYBED_DEPTH = 138.0  # back of the rail to the front of the white keys
WHITE_KEY_TOP = 35.0  # above the table
BLACK_KEY_TOP = 41.8  # above the table, level front to back
KATLA_WIDTH = 436.0  # across the FRONT Rev6 cover, which the panels sit on
KEYBED_WIDTH = 424.0  # across the keys
# The keys sit this far left of Katla's centre, to share the room between
# the pockets: the right PCB sticks out much further than the left
KEYBED_SHIFT = 2.0
# The end PCBs past the outermost keys (the right end's plastic frame is cut
# back flush), and how far forward from the back of the rail they reach:
# measured 30-94 left and 28-98 right, with some room. The left panel
# (printed 2026-10-27) fits; the right pocket is run on closer to the keys'
# fronts.
END_PCB = {"left": 7.4, "right": 16.5}
END_LENGTH = {"left": 100.0, "right": 110.0}

# --- Panel ---
STEP_ABOVE_BLACK = 0.0  # the step is flush with the black keys' tops
FRONT_OVERHANG = k.STONE_OVERHANG  # past the front of the keys
# Left as printed; the right as deep as MIN_WALL allows
POCKET_DEPTH = {"left": 7.0, "right": 11.0}
MIN_FLOOR_GAP = 1.0  # between an end and its pocket's floor
MIN_WALL = 3.0  # behind a pocket
POCKET_CLEAR = 2.0  # round the keybed, and off Katla's side
POCKET_TOP_WALL = 4.0  # under the step; leaves 2.8 over the white keys

# --- Print ---
BED = 256.0  # Bambu P2S

SIDES = ("left", "right")


def end_stickout(side):
    """How far that end's PCB sticks out past Katla's side wall."""
    shift = KEYBED_SHIFT if side == "left" else -KEYBED_SHIFT
    return (KEYBED_WIDTH - KATLA_WIDTH) / 2 + END_PCB[side] + shift


def pocket_depth(side):
    return POCKET_DEPTH[side]


assert all(k.STONE_T - pocket_depth(s) >= MIN_WALL for s in SIDES)
assert all(pocket_depth(s) - end_stickout(s) >= MIN_FLOOR_GAP - 1e-9 for s in SIDES)


def table_y():
    return -KATLA_RAISE


def keybed_x():
    """Back of the keybed's rail and front of its keys."""
    back = k.side_corners()[1].X - RAIL_OVERLAP
    return back, back + KEYBED_DEPTH


def step_y():
    return BLACK_KEY_TOP + STEP_ABOVE_BLACK - KATLA_RAISE


def panel_corners():
    """Counter-clockwise from back-bottom: the stone's back edge run down to
    the table, the bottom out to the front of the keys, up to the step,
    back along it to the stone's slope, and the stone's slope, top and
    back."""
    bb, fb, top, tb = k.stone_corners()
    front = keybed_x()[1] + FRONT_OVERHANG
    s = step_y()
    # Where the stone's slope comes down to the step
    slope_x = fb.X + (s - fb.Y) * (top.X - fb.X) / (top.Y - fb.Y)
    return [
        bd.Vector(bb.X, table_y()),
        bd.Vector(front, table_y()),
        bd.Vector(front, s),
        bd.Vector(slope_x, s),
        top,
        tb,
    ]


def inside_corner():
    """The one concave corner, where the step meets the slope."""
    return panel_corners()[3]


def pocket(side):
    """That side's keybed end seen from outside, grown by POCKET_CLEAR, open
    through the panel's bottom edge. It stops at Katla's side, where the
    panel has to sit flat on the wall; the rail runs right up under Katla."""
    back, _ = keybed_x()
    front = back + END_LENGTH[side] + POCKET_CLEAR
    top = step_y() - POCKET_TOP_WALL
    bottom = table_y() - 1.0  # through the bottom edge
    x0 = back - POCKET_CLEAR
    rect = bd.Pos((x0 + front) / 2, (bottom + top) / 2) * bd.Rectangle(
        front - x0, top - bottom
    )
    katla = bd.Face(bd.Wire.make_polygon(k.side_corners()))
    return rect - katla


def build_panel(side):
    """That side's panel laid out as the left one, inside face down on
    z = 0; mirror it for the right."""
    corners = panel_corners()
    hs = k.holes()
    # Made outside the builder: a Rectangle made inside one adds itself to it
    cut = pocket(side)
    with bd.BuildPart() as part:
        bd.extrude(bd.Face(bd.Wire.make_polygon(corners)), k.STONE_T)
        # Binni's finish: the outer face's edges and the outline's corners
        # through the thickness; the inside corner stays sharp, as a saw
        # would leave it
        c = inside_corner()
        corner_edges = (
            part.edges()
            .filter_by(bd.Axis.Z)
            .filter_by(
                lambda e: (bd.Vector(e.center().X, e.center().Y) - c).length > 1e-3
            )
        )
        bd.chamfer(
            corner_edges + part.edges().group_by(bd.Axis.Z)[-1], k.PANEL_EDGE_CHAMFER
        )
        # Countersinks from the outside face, a 90 deg cone down from z =
        # STONE_T
        hole_r = (k.SCREW_CLEAR_D + k.HOLE_COMP) / 2
        sink = k.SCREW_HEAD_D / 2 - hole_r
        for h in hs:
            with bd.Locations((h.X, h.Y, k.STONE_T)):
                bd.Cone(
                    hole_r,
                    k.SCREW_HEAD_D / 2,
                    sink,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                    mode=bd.Mode.SUBTRACT,
                )
            with bd.Locations((h.X, h.Y, 0)):
                bd.Cylinder(
                    hole_r,
                    k.STONE_T,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    mode=bd.Mode.SUBTRACT,
                )
        bd.extrude(cut, pocket_depth(side), mode=bd.Mode.SUBTRACT)
    return part.part


def keybed_end(side):
    """That end's PCB as it sits beside its panel, laid out as the left:
    up to the white keys' tops, under Katla where its rail goes, standing
    end_stickout() into the panel's inside face."""
    back, _ = keybed_x()
    front = back + END_LENGTH[side]
    w, h = END_LENGTH[side], WHITE_KEY_TOP
    outline = bd.Pos((back + front) / 2, table_y() + h / 2) * bd.Rectangle(w, h)
    outline -= bd.Face(bd.Wire.make_polygon(k.side_corners()))
    out = end_stickout(side)
    return bd.Pos(0, 0, -out) * bd.extrude(outline, 2 * out)


def katla_side():
    """Katla's side wall and cover from the side, against the inside face."""
    return bd.extrude(bd.Face(bd.Wire.make_polygon(k.side_corners())), -50)


def build_test_plate():
    """2 mm open frame of the left panel to hold against Katla and the
    keybed: the outline as a rim, a ring round each screw hole, ribs between
    the holes and the pocket's outline as a thin rib."""
    corners = panel_corners()
    outline = bd.Face(bd.Wire.make_polygon(corners))
    hs = k.holes()

    def rib(a, b):
        d = b - a
        return (
            bd.Pos((a.X + b.X) / 2, (a.Y + b.Y) / 2)
            * bd.Rot(0, 0, math.degrees(math.atan2(d.Y, d.X)))
            * bd.Rectangle(d.length, k.TEST_RIB_W)
        )

    inner = bd.offset(outline, -k.TEST_RIM_W, kind=bd.Kind.INTERSECTION)
    ribs = [rib(a, b) for a, b in zip(hs, hs[1:] + hs[:1])]
    # Each bottom hole straight down to the bottom rim
    ribs += [rib(h, bd.Vector(h.X, table_y())) for h in hs[:2]]
    rings = [bd.Pos(h.X, h.Y) * bd.Circle(k.TEST_RING_D / 2) for h in hs]
    p = pocket("left")
    pocket_rim = p - bd.offset(p, -2.0, kind=bd.Kind.INTERSECTION)
    frame = (outline - inner) + ((bd.Sketch() + ribs + rings + pocket_rim) & outline)
    with bd.BuildPart() as part:
        bd.extrude(frame, k.TEST_PLATE_T)
        with bd.Locations(*[(h.X, h.Y, k.TEST_PLATE_T) for h in hs]):
            bd.Hole((k.SCREW_CLEAR_D + k.HOLE_COMP) / 2)
    return part.part


def for_print(part):
    """Outer face down on the bed: the chamfers and countersinks then slope
    out at 45 deg and the pocket opens upwards, no supports."""
    out = bd.Rot(180, 0, 0) * part
    return bd.Pos(0, 0, -out.bounding_box().min.Z) * out


def check(panel, side):
    """The panel stands on the table, steps at the black keys, holds Katla's
    screws with stone all round them, clears the keybed and fits the bed."""
    corners = panel_corners()
    print("Panel corners (x from Katla's back face, y up from its underside):")
    for n, p in zip(
        ("back-bottom", "front-bottom", "front-top", "step", "top", "top-back"),
        corners,
    ):
        print(f"  {n:12s} ({p.X:7.2f}, {p.Y:7.2f})")
    bb = panel.bounding_box()
    print(f"Panel {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")
    assert panel.is_valid
    assert abs(bb.min.Y - table_y()) < 1e-6
    assert abs(corners[2].Y - step_y()) < 1e-6
    # The step stays in front of Katla's slope
    assert inside_corner().X > k.side_corners()[1].X - step_y() / math.tan(
        math.radians(60)
    )
    # The screw heads have panel all round them, the pocket included
    p = pocket(side)
    for h in k.holes():
        ring = bd.Pos(h.X, h.Y) * bd.Circle(k.SCREW_HEAD_D / 2 + 3)
        assert (ring & p).area < 1e-6
    # Nothing goes through the panel but the screw holes (the chamfers come
    # off as one thin ring round the whole outline)
    blank = bd.extrude(bd.Face(bd.Wire.make_polygon(corners)), k.STONE_T)
    for cut in (blank - panel).solids():
        cb = cut.bounding_box()
        if cb.size.Z > k.STONE_T - 1e-3 and cb.size.X < bb.size.X / 2:
            assert max(cb.size.X, cb.size.Y) <= k.SCREW_HEAD_D + 0.01, cb
    end = keybed_end(side)
    clash = (panel & end).volume + (panel & katla_side()).volume
    print(f"{side} panel overlap with the keybed end and Katla: {clash:.6f} mm^3")
    assert clash < 1e-6
    # The test above isn't passing on an empty keybed: half a millimetre
    # further out and the ends would hit the pocket's floor
    pushed = bd.Pos(0, 0, pocket_depth(side) - end_stickout(side) + 0.5) * end
    assert (panel & pushed).volume > 0
    thinnest = k.STONE_T - pocket_depth(side)
    print(f"Wall behind the pocket: {thinnest:.1f} mm")
    # A few mm to spare on the bed; a deeper keybed won't fit lying straight
    assert max(bb.size.X, bb.size.Y) < BED - 5


def assembly():
    """Katla (EHT's BACK and FRONT) raised on both panels, with blocks for
    the keybed's keys and end PCBs, Z up: a list of (label, colour, shape)."""
    back = bd.import_step(k.BACK_STEP)
    front = k.FRONT_TO_BACK * bd.import_step(k.FRONT_STEP)
    x_wall = min(back.bounding_box().min.X, front.bounding_box().min.X)
    # Panel frame (depth, height, thickness out) onto the left side wall, as
    # in katla_stone_jig.assembly()
    on_left = bd.Pos(x_wall, 0, 0) * bd.Rot(0, -90, 0)
    left = on_left * build_panel("left")
    right = bd.mirror(on_left * build_panel("right"), bd.Plane.YZ)
    end_left = on_left * keybed_end("left")
    end_right = bd.mirror(on_left * keybed_end("right"), bd.Plane.YZ)
    # Keys between the ends: white keys up to their tops, black keys over
    # them as one strip, from the rail's back to the keys' front
    kb_back, kb_front = keybed_x()
    inner = KEYBED_WIDTH / 2

    def strip(x0, x1, y0, y1):
        return bd.Pos(-KEYBED_SHIFT, (y0 + y1) / 2, (x0 + x1) / 2) * bd.Box(
            2 * inner, y1 - y0, x1 - x0
        )

    white = strip(kb_back, kb_front, table_y(), WHITE_KEY_TOP - KATLA_RAISE)
    black = strip(kb_back, kb_front - 50, WHITE_KEY_TOP - KATLA_RAISE, step_y())
    printed, dark = bd.Color("orange"), bd.Color(0.12, 0.12, 0.13)
    parts = [
        ("katla_back", dark, back),
        ("katla_front", bd.Color(0.2, 0.2, 0.22), front),
        ("panel_left", printed, left),
        ("panel_right", printed, right),
        ("keys_white", bd.Color(0.95, 0.95, 0.93), white),
        ("keys_black", bd.Color(0.05, 0.05, 0.05), black),
        ("pcb_left", bd.Color(0.1, 0.45, 0.2), end_left),
        ("pcb_right", bd.Color(0.1, 0.45, 0.2), end_right),
    ]
    upright = bd.Rot(90, 0, 0)  # EHT's files have Y up
    return [(label, color, upright * shape) for label, color, shape in parts]


def run():
    parts = []
    for label, color, shape in assembly():
        shape.label, shape.color = label, color
        parts.append(shape)
    show(*parts, reset_camera=Camera.RESET)


def template_svg():
    """A4 sheet, turned sideways, with the left panel at 1:1, seen from outside, to
    cut out and hold against Katla and the keybed: the cut line, Katla's
    side and the pocket behind it dashed, the screw holes, the key heights,
    and scale bars to check that the printer didn't scale it. Turned over it
    is the right panel."""
    page_w, page_h = 297.0, 210.0
    corners, sc, hs = panel_corners(), k.side_corners(), k.holes()
    xs, ys = [p.X for p in corners], [p.Y for p in corners]
    ox = page_w / 2 - (min(xs) + max(xs)) / 2
    oy = page_h / 2 + (min(ys) + max(ys)) / 2

    def page(p):
        return ox + p.X, oy - p.Y

    def poly(pts, style):
        s = " ".join(f"{x:.3f},{y:.3f}" for x, y in map(page, pts))
        return f'<polygon points="{s}" {style}/>'

    def text(x, y, s, size=3.2, anchor="middle", angle=0.0, extra=""):
        # Keep text reading left to right whichever way its line runs
        if angle > 90:
            angle -= 180
        elif angle < -90:
            angle += 180
        return (
            f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" '
            f'text-anchor="{anchor}" dominant-baseline="middle" {extra}'
            f'transform="rotate({angle:.2f} {x:.2f} {y:.2f})">{s}</text>'
        )

    def num(v):
        return f"{v:.1f}"

    def line(a, b, style):
        (x0, y0), (x1, y1) = page(a), page(b)
        return f'<path d="M{x0:.3f} {y0:.3f}L{x1:.3f} {y1:.3f}" {style}/>'

    red = 'stroke="#c00" stroke-width="0.15"'
    # Drawn landscape, but the page itself is portrait with the drawing
    # turned a quarter: the office Brother printed a landscape page unrotated
    # and cut its right side off
    out = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{page_h}mm" '
            f'height="{page_w}mm" viewBox="0 0 {page_h} {page_w}" '
            'font-family="Helvetica, Arial, sans-serif">'
        ),
        f'<rect width="{page_h}" height="{page_w}" fill="white"/>',
        f'<g transform="translate({page_h} 0) rotate(90)">',
        poly(
            sc, 'fill="none" stroke="#888" stroke-width="0.2" stroke-dasharray="2 1.5"'
        ),
        *[
            line(
                e.start_point(),
                e.end_point(),
                'stroke="#2a6" stroke-width="0.25" stroke-dasharray="1.2 1"',
            )
            for e in pocket("left").edges()
        ],
        poly(corners, 'fill="none" stroke="black" stroke-width="0.3"'),
    ]
    # Key tops across the keybed, dotted, to line the sheet up against them
    kb_front = keybed_x()[1]
    white = WHITE_KEY_TOP - KATLA_RAISE
    out.append(
        line(
            bd.Vector(sc[1].X, white),
            bd.Vector(kb_front, white),
            'stroke="#888" stroke-width="0.15" stroke-dasharray="0.4 0.8"',
        )
    )
    out.append(
        line(
            bd.Vector(kb_front, table_y()),
            bd.Vector(kb_front, step_y()),
            'stroke="#888" stroke-width="0.15" stroke-dasharray="0.4 0.8"',
        )
    )
    for h in hs:
        x, y = page(h)
        out += [
            (
                f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{k.SCREW_CLEAR_D / 2}" '
                'fill="none" stroke="black" stroke-width="0.2"/>'
            ),
            (
                f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{k.SCREW_HEAD_D / 2}" '
                'fill="none" stroke="#888" stroke-width="0.15" '
                'stroke-dasharray="1 0.8"/>'
            ),
            (
                f'<path d="M{x - 6:.3f} {y:.3f}H{x + 6:.3f}M{x:.3f} {y - 6:.3f}'
                f'V{y + 6:.3f}" stroke="black" stroke-width="0.1"/>'
            ),
        ]

    # Each edge's length just inside it; the outline runs counter-clockwise,
    # so inside is to the left of each edge
    for a, b in zip(corners, corners[1:] + corners[:1]):
        t = (b - a).normalized()
        m = (a + b) * 0.5 + bd.Vector(-t.Y, t.X) * 4
        x, y = page(m)
        angle = -math.degrees(math.atan2(t.Y, t.X))
        out.append(text(x, y, f"{num((b - a).length)} mm", angle=angle))

    # Heights above the table, at the front edge, and Katla's raise at the
    # back, as red dimension lines
    front = corners[1].X
    for x_at, y_to, label, anchor, dx in (
        (front - 8, white, f"white keys {num(WHITE_KEY_TOP)}", "end", -9.5),
        (front - 16, step_y(), f"step {num(step_y() - table_y())}", "end", -1.5),
        (12, 0.0, f"Katla raised {num(KATLA_RAISE)}", "start", 1.5),
    ):
        a, b = bd.Vector(x_at, table_y()), bd.Vector(x_at, y_to)
        out.append(line(a, b, red))
        x, y = page((a + b) * 0.5)
        out.append(text(x + dx, y, label, size=2.8, anchor=anchor))
    out.append(line(bd.Vector(-2, 0), bd.Vector(sc[1].X, 0), red))

    # Labels in the free paper above the step and in front of the slope
    def at(x, y):
        return page(bd.Vector(x, y))

    tx, ty = at(180, 150)
    out += [
        text(tx, ty, "KATLA + KEYBED SIDE PANEL", size=6, extra='font-weight="bold" '),
        text(tx, ty + 7, "Left panel seen from outside. Turn over for the right.", 3.5),
        text(tx, ty + 13, "Solid: cut line.  Grey dashed: Katla's side.", 3.2),
        text(
            tx,
            ty + 18,
            f"Green: left pocket on the inside face, {num(pocket_depth('left'))} mm deep"
            f" (right: {num(pocket_depth('right'))} deep,"
            f" {num(END_LENGTH['right'] - END_LENGTH['left'])} longer).",
            3.2,
        ),
        text(
            tx,
            ty + 23,
            f"Holes Ø{num(k.SCREW_CLEAR_D)} for M4, countersink "
            f"Ø{num(k.SCREW_HEAD_D)} (DIN 7991).",
            3.2,
        ),
        text(*at(2, 70), "BACK", 4, anchor="start"),
        text(*at(front - 3, 11), "FRONT", 4, anchor="end"),
        text(*at(150, table_y() + 4), "TABLE", 4),
        text(*at(sc[1].X + 3, 2), "Katla's underside", 2.8, anchor="start"),
    ]
    # Scale check both ways: a laser printer can stretch along the paper
    # feed differently from across it
    sx, sy = at(135, 95)
    vx, vy = at(238, 130)
    out += [
        (
            f'<path d="M{sx} {sy}H{sx + 100}M{sx} {sy - 3}V{sy + 3}M{sx + 100} '
            f'{sy - 3}V{sy + 3}" stroke="black" stroke-width="0.3"/>'
        ),
        (
            f'<path d="M{vx} {vy}V{vy + 100}M{vx - 3} {vy}H{vx + 3}M{vx - 3} '
            f'{vy + 100}H{vx + 3}" stroke="black" stroke-width="0.3"/>'
        ),
        text(sx + 50, sy + 5, "Print at 100 % (actual size).", 3.2),
        text(sx + 50, sy + 10, "Both bars must measure 100 mm.", 3.2),
        "</g>",
        "</svg>",
    ]
    return "\n".join(out)


# --- Stonemason's drawing ---
# One A4 sheet per side: the outside and inside faces at 1:2, a section
# through the pocket at 1:1, and tables of every corner, hole and pocket
# point, all numbers in mm from corner 1 (back-bottom), x forward, y up.
DRAW_SCALE = 0.5
POCKET_CORNER_R = 3.0  # most a cutter may leave in the pocket's inside corners
TOLERANCE = 0.5
DRAWING_DATE = "27. nóvember 2026"


def pocket_corners(side):
    """The pocket's outline from its back-bottom corner up the back edge
    (P1..P6 on the drawing), stopped at the panel's bottom edge."""
    vs = loop(pocket(side).faces()[0])
    start = min(range(len(vs)), key=lambda i: (vs[i].X, vs[i].Y))
    vs = vs[start:] + vs[:start]
    if vs[1].Y < vs[-1].Y:
        vs = vs[:1] + vs[1:][::-1]
    return [bd.Vector(v.X, max(v.Y, table_y())) for v in vs]


def drawing_data(side):
    """That panel's corners, holes and pocket in mm from corner 1. The right
    panel is the left one's mirror image, so the outline and holes are the
    same numbers."""
    o = panel_corners()[0]

    def rel(v):
        return (round(v.X - o.X, 2), round(v.Y - o.Y, 2))

    return {
        "corners": [rel(v) for v in panel_corners()],
        "holes": [rel(v) for v in k.holes()],
        "pocket": [rel(v) for v in pocket_corners(side)],
        "depth": pocket_depth(side),
    }


def draw_section(sh, ox, oy, d):
    """Section A-A at 1:1 with its top-left at (ox, oy) on the page: the
    stone's thickness with the pocket open at the bottom on the inside face,
    the wall behind it and the outside face's chamfers."""
    t, dep, ch = k.STONE_T, d["depth"], k.PANEL_EDGE_CHAMFER
    hgt, ph = d["corners"][2][1], d["pocket"][4][1]
    x0, y0 = ox + 12, oy + 10 + hgt  # inside face at x0, bottom edge at y0

    def p(x, y):
        return (x0 + x, y0 - y)

    outline = [
        p(0, 0),
        p(dep, 0),
        p(dep, ph),
        p(0, ph),
        p(0, hgt),
        p(t - ch, hgt),
        p(t, hgt - ch),
        p(t, ch),
        p(t - ch, 0),
    ]
    sh.out.append(
        '<clipPath id="cut"><path d="M'
        + "L".join(f"{x:.3f} {y:.3f}" for x, y in outline)
        + 'Z"/></clipPath>'
    )
    hatch = "".join(f"M{x0 - 60 + i * 1.5:.2f} {y0:.2f}l60 -60" for i in range(60))
    sh.out.append(
        f'<path d="{hatch}" stroke="#666" stroke-width="0.12" clip-path="url(#cut)"/>'
    )
    sh.poly(outline, w=0.35)
    sh.text((x0 + t / 2, oy), "SNIÐ A–A  1:1", 2.8, bold=True)
    sh.dim(p(0, hgt), p(t, hgt), -4, num(t))
    sh.dim(p(0, 0), p(dep, 0), 4, num(dep))
    sh.dim(p(dep, 0), p(t, 0), 4, num(t - dep))
    sh.dim(p(0, 0), p(0, ph), -4, num(ph))
    sh.dim(p(t, 0), p(t, hgt), 4, num(hgt))
    sh.text(p(dep / 2, ph / 2), "vasi", 2.4)
    sh.text(p(-1, -10), "innri", 2.4, anchor="end")
    sh.text(p(t + 1, -10), "ytri", 2.4, anchor="start")


def drawing_svg(side):
    d = drawing_data(side)
    corners, holes, pk = d["corners"], d["holes"], d["pocket"]
    w_model = max(x for x, _ in corners)
    h_model = max(y for _, y in corners)
    s = DRAW_SCALE
    vw, vh = w_model * s, h_model * s
    x_left = (PAGE_W - vw) / 2
    sh = Sheet()
    name = {"left": "VINSTRI", "right": "HÆGRI"}[side]

    # Title block
    sh.text(
        (14, 14),
        f"KATLA – HLIÐARPLATA MEÐ HLJÓMBORÐI: {name}",
        5.2,
        anchor="start",
        bold=True,
    )
    sh.text(
        (14, 21),
        "Hraunsteinn 14,0 mm · mál í mm · mælikvarði 1:2 (snið 1:1) "
        f"· Genki Instruments · {DRAWING_DATE}",
        3.0,
        anchor="start",
    )
    sh.text(
        (14, 26),
        "1 stykki. "
        + (
            "Hægri platan er spegilmynd af þessari, með dýpri og lengri vasa."
            if side == "left"
            else "Vinstri platan er spegilmynd af þessari, með grynnri og styttri vasa."
        ),
        3.0,
        anchor="start",
    )
    sh.line((14, 30), (PAGE_W - 14, 30), w=0.3)

    # The left panel's outside face has the back on the left; everything
    # else is mirrored
    outside_flip = side == "right"
    tops = {"outside": 44.0, "inside": 166.0}
    for which in ("outside", "inside"):
        top = tops[which]
        flip = outside_flip if which == "outside" else not outside_flip
        x0 = x_left + (vw if flip else 0)
        sx = -1 if flip else 1

        def p(v, x0=x0, sx=sx, top=top):
            return (x0 + sx * v[0] * s, top + vh - v[1] * s)

        sh.text(
            (PAGE_W / 2, top - 8),
            "YTRI HLIÐ (séð utan frá)"
            if which == "outside"
            else "INNRI HLIÐ (snýr að Kötlu og hljómborðinu)",
            3.4,
            bold=True,
        )
        if which == "inside":
            sh.poly([p(c) for c in pk], w=0, fill="#e2e2e2", color="none")
        sh.poly([p(c) for c in corners], w=0.4)
        if which == "outside":
            face = bd.Face(bd.Wire.make_polygon([bd.Vector(*c) for c in corners]))
            inner = bd.offset(face, -k.PANEL_EDGE_CHAMFER, kind=bd.Kind.INTERSECTION)
            sh.poly([p(xy(v)) for v in loop(inner.faces()[0])], w=0.1)
            sh.poly([p(c) for c in pk], w=0.18, dash="1.2 0.8")
        else:
            sh.poly([p(c) for c in pk], w=0.35)
        for i, hc in enumerate(holes):
            c = p(hc)
            sh.circle(c, k.SCREW_CLEAR_D / 2 * s, w=0.25)
            sh.circle(
                c,
                k.SCREW_HEAD_D / 2 * s,
                w=0.18,
                dash=None if which == "outside" else "0.8 0.6",
            )
            for a, b in (((-4, 0), (4, 0)), ((0, -4), (0, 4))):
                sh.line(
                    (c[0] + a[0], c[1] + a[1]),
                    (c[0] + b[0], c[1] + b[1]),
                    w=0.08,
                    dash="1.5 0.5 0.3 0.5",
                )
            sh.text((c[0] + 4, c[1] - 3.5), "ABC"[i], 3.0, bold=True)
        sh.text(p((4, 95)), "BAK", 2.8, anchor="end" if flip else "start")
        # The front strip beside the pocket is too narrow for it: above the
        # step outside, under the bottom edge inside
        fy = 62 if which == "outside" else -9
        sh.text(p((w_model, fy)), "FRAMAN", 2.8, anchor="start" if flip else "end")
        # Dimension sides: "right of a->b" flips with the view
        f = -1 if flip else 1
        if which == "outside":
            cx = sum(c[0] for c in corners) / 6
            cy = sum(c[1] for c in corners) / 6
            for i, c in enumerate(corners):
                v = bd.Vector(c[0] - cx, c[1] - cy).normalized() * 6
                if i == 3:  # the inside corner: label it inside the panel
                    v = bd.Vector(-3, -6)
                sh.text(p((c[0] + v.X, c[1] + v.Y)), str(i + 1), 3.0, bold=True)
            sh.dim(p(corners[0]), p(corners[1]), 9 * f, num(corners[1][0]))
            sh.dim(p(corners[0]), p(corners[5]), -7 * f, num(corners[5][1]))
            sh.line(p(corners[4]), p((0, corners[4][1])), w=0.1, dash="2 1")
            sh.dim(p(corners[0]), p((0, corners[4][1])), -15 * f, num(corners[4][1]))
            sh.dim(p(corners[1]), p(corners[2]), 7 * f, num(corners[2][1]))
            sh.dim(
                p(corners[3]), p(corners[2]), -5 * f, num(corners[2][0] - corners[3][0])
            )
            a = math.degrees(
                math.atan2(corners[4][1] - corners[3][1], corners[3][0] - corners[4][0])
            )
            sh.text(p((corners[3][0] - 16, corners[3][1] + 7)), f"{a:.0f}°", 2.8)
            # Tables in the free space in front of the slope, running on
            # into the margin
            front = p((w_model, 0))[0]
            tx = front - 10 if flip else front - 74
            y = sh.table(
                tx,
                top + 4,
                "Horn útlínu",
                ("", "x", "y"),
                [(str(i + 1), num(x), num(yv)) for i, (x, yv) in enumerate(corners)],
                (8, 16, 16),
            )
            sh.table(
                tx + 44,
                top + 4,
                "Göt",
                ("", "x", "y"),
                [("ABC"[i], num(x), num(yv)) for i, (x, yv) in enumerate(holes)],
                (8, 16, 16),
            )
            sh.text(
                (tx, y + 4),
                "x frá bakbrún, y frá botnbrún (frá horni 1).",
                2.4,
                anchor="start",
            )
        else:
            offs = [(5, 4), (5, -4), (3, -5), (-6, 1), (-6, -4), (-6, 4)]
            for i, (c, o) in enumerate(zip(pk, offs)):
                sh.text(p((c[0] + o[0], c[1] + o[1])), f"P{i + 1}", 2.6, bold=True)
            sh.dim(p(corners[0]), p(pk[0]), 6 * f, num(pk[0][0]))
            sh.dim(p((pk[0][0], 6)), p((pk[5][0], 6)), 0, num(pk[5][0] - pk[0][0]))
            sh.dim(p(pk[0]), p(pk[1]), -4 * f, num(pk[1][1]))
            sh.dim(p(pk[5]), p(pk[4]), 4 * f, num(pk[4][1]))
            sh.text(
                p(((pk[3][0] + pk[4][0]) / 2 - 8, pk[4][1] / 2 + 4)),
                f"vasi, {num(d['depth'])} djúpur",
                2.8,
                bold=True,
            )
            xa = pk[4][0] - 26
            a0, a1 = p((xa, -7)), p((xa, corners[2][1] + 7))
            sh.line(a0, a1, w=0.25, dash="4 1 0.5 1")
            for q in (a0, a1):
                sh.text((q[0] + 2.5, q[1]), "A", 3.0, bold=True)
            # Section and pocket table in front of the slope, into the margin
            front = p((w_model, 0))[0]
            sx, tx = (front - 10, front + 34) if flip else (front - 30, front - 74)
            sh.table(
                tx,
                top + 2,
                "Vasi (innri hlið)",
                ("", "x", "y"),
                [(f"P{i + 1}", num(x), num(yv)) for i, (x, yv) in enumerate(pk)],
                (8, 16, 16),
            )
            draw_section(sh, sx, top - 2, d)

    # Notes
    y = PAGE_H - 22
    notes = [
        (
            f"Efni: hraunsteinn, {num(k.STONE_T)} mm þykkur. Vikmörk ±{num(TOLERANCE)} "
            "nema annað sé tekið fram. Mál eru að hvössum hornum, fyrir fösun."
        ),
        (
            f"Fasar 45°, {num(k.PANEL_EDGE_CHAMFER)} mm, á öllum brúnum ytri flatar og "
            "á hornbrúnum 1, 2, 3, 5 og 6. Innra hornið 4 má vera hvasst."
        ),
        (
            f"Göt A, B, C: Ø{num(k.SCREW_CLEAR_D)} í gegn, úrsnörun Ø{num(k.SCREW_HEAD_D)} "
            "× 90° á ytri hlið (M4×20 DIN 7991), eins og á hliðarsteinunum."
        ),
        (
            f"Vasi á innri hlið, {num(d['depth'])} mm djúpur (eftir "
            f"{num(k.STONE_T - d['depth'])} mm veggur), opinn í gegnum botnbrúnina. "
            f"Innri horn vasans mega vera R≤{num(POCKET_CORNER_R)}."
        ),
        "Vasinn má vera allt að 1 mm stærri á lengd og hæð, en ekki minni.",
    ]
    for n_ in notes:
        sh.text((14, y), n_, 2.6, anchor="start")
        y += 4.0
    return sh.svg()


def export_drawing():
    """The stonemason's drawing, one A4 sheet per side. To make the PDF:
    rsvg-convert -f pdf -o katla_keybed_steinn.pdf katla_keybed_steinn_*.svg"""
    for side in SIDES:
        Path(f"katla_keybed_steinn_{side}.svg").write_text(drawing_svg(side))


def export():
    export_drawing()
    panels = {side: build_panel(side) for side in SIDES}
    for side, panel in panels.items():
        check(panel, side)
    Path("katla_keybed_template.svg").write_text(template_svg())
    # Print at 100 %, one-sided:
    #   rsvg-convert -f pdf -o katla_keybed_template.pdf katla_keybed_template.svg
    for name, part in (
        ("katla_keybed_panel_left", for_print(panels["left"])),
        (
            "katla_keybed_panel_right",
            for_print(bd.mirror(panels["right"], bd.Plane.YZ)),
        ),
        ("katla_keybed_test_left", build_test_plate()),
    ):
        assert part is not None and part.is_valid
        bd.export_step(part, f"{name}.step")
        bd.export_stl(part, f"{name}.stl")
        bb = part.bounding_box()
        print(f"Exported: {name}.step, {name}.stl")
        print(f"  {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")


if __name__ == "__main__":
    export()
