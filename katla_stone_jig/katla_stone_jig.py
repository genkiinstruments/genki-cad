import math
from functools import cache
from pathlib import Path

import build123d as bd
from drawing_sheet import PAGE_H, PAGE_W, Sheet, loop, num, xy
from ocp_vscode import Camera, show

# Check jig for Katla's lava stone parts, for Steinkompaní to try each piece
# in before it ships to us.
#
# Box: the stone outline, how big the stone should be cut so it covers the
# enclosure side with an even rim. Three of Katla's own M4 screws stand where
# the side screws go, put in from underneath. A stone that drops over the
# screws and into the box, and sits flush with its rim, has its holes,
# outline and thickness right. The stones are mirror images, so one box does
# both: the left stone goes in outer face up, the right one outer face down.
#
# Gauge: GO / NO-GO slots for the stone thickness, and copies of the knob
# pockets that the stone inserts go into.
#
# Sources:
# - Holes and side wall: EHT Genki_20841_BACK_Rev5.STEP, read directly from
#   the file. A real Katla agrees: its bottom screw holes are 20 mm up.
# - Outline: the side silhouette of BACK Rev5 with the FRONT Rev6 cover
#   fitted on it, straight edges run on to sharp corners. That gives 131.97
#   back and 50.44 top, against the (131.96) and (50.29) on EHT's
#   Genki_20841_Assembly_Rev3.PDF (10.04.2025); its bottom and slope come
#   out about 4 and 5.5 mm shorter there because EHT measured them over the
#   rounded corners.
# - The Figma dimension sheet sent to Steinkompaní (Messurments.pdf, Figma
#   "Katla hljóðgervill" node 855:12695) copied those enclosure numbers and
#   asked for the stone 1 mm larger all round. Its "27 mm" hole distances
#   hold for the enclosure's back, slope and top, but the bottom holes are
#   20 mm up, not 27, and 110 should be 115.5.
# - Stone size: an even overhang past the enclosure on every edge. A stone
#   Steinkompaní cut (measured 2026-10-08: edges 136 bottom, 136 back,
#   185 slope, 51 top) overhung by +3 bottom, +2 back and top, but stopped
#   1 mm short of the cover on the slope; the new ones should not.
# - Knob pockets: EHT Volume_Knob / Filter_Knob Rev02 STEP.
#
# The side is laid flat as seen from outside the left side: x from the
# enclosure's outer back face towards the front, y up from its underside.

BACK_STEP = Path(__file__).with_name("Genki_20841_BACK_Rev5.STEP")
FRONT_STEP = Path(__file__).with_name("Genki_20841_FRONT_Rev6.STEP")
# FRONT Rev6 comes in its own frame; this moves it onto BACK Rev5, found by
# the least overlap between the two (0.3 mm^3): the cover then sits on the
# side walls' slope and top edges
FRONT_TO_BACK = bd.Pos(0, 2.23, 133.15)

# --- Stone ---
STONE_OVERHANG = 2.0  # past the enclosure side (cover included), all round
# Edge lengths of the measured stone (bottom, slope, top, back), for reference
MEASURED_STONE_EDGES = [136.0, 185.0, 51.0, 136.0]
STONE_T = 14.0
# What the Figma sheet tells Steinkompaní; printed next to the real values
SHEET_HOLE_EDGE = 27.0
SHEET_BOTTOM_PITCH = 64.0
SHEET_SLOPE_PITCH = 110.0
# --- Screws: DIN 7991 M4x20, as on Katla (the sheet says "4 mm holes") ---
SCREW_L = 20.0  # overall, head included
# DIN 7991 M4 countersunk head: 90 deg, head up to 8.96 across
SCREW_CLEAR_D = 4.5  # ISO 273 medium clearance for M4
# The stones' own through holes, as Binni drills them: 5-6 on his stones
# (2026-11-27). The countersink still centres the screw head.
STONE_HOLE_D = 6.0
STONE_HOLE_MIN = 5.0
SCREW_HEAD_D = 9.2  # a little over the head so it sits just below flush
SCREW_HEAD_ANGLE = 90.0

# --- Printed stand-in for a stone panel ---
# Binni takes one flat 45 deg pass off each edge: round the outer face and
# down the four corners through the thickness; match that
PANEL_EDGE_CHAMFER = 1.5
PANEL_BASE_CHAMFER = 0.4  # bed-side edge break, also takes the elephant foot
TEST_PLATE_T = 2.0  # quick-print outline and hole check
TEST_RIM_W = 6.0
TEST_RIB_W = 5.0
TEST_RING_D = 14.0

# --- Knob pockets the inserts go into: (name, diameter, depth) ---
# Inserts 3.3 mm thick, as the last batch. EHT's knob CAD (Rev02 and the
# final Rev03) has 4.0 mm deep pockets; the knobs measure about 3.3, so
# this follows the knobs until Allwin confirms what they make.
KNOBS = [("ON/OFF", 14.0, 3.3), ("FILTER", 24.0, 3.3)]

# --- Tolerances ---
FIT = 0.25  # gap all round between the stone and the box wall
THICKNESS_TOL = 0.5
# Small printed holes come out undersized; added to round holes only.
HOLE_COMP = 0.1

# --- Box ---
# Each screw is clamped through the floor between its head, countersunk
# underneath, and an M4 nut (DIN 934) sunk flush into the top, so it can't
# work loose in the plastic. 20 - 8 = 12 mm of thread stands up, its tip
# 2 mm under the rim.
FLOOR_T = 8.0
SCREW_HOLE_D = 4.3  # clearance; the nut does the holding
NUT_AF = 7.0  # across flats
NUT_H = 2.9  # measured on the nuts we have; DIN 934 allows up to 3.2
NUT_FIT = 0.25  # extra across flats and depth for the pocket
# A washer under each nut spreads the pull of a stone levered on a screw
# over three times the nut's own footprint (DIN 125 M4)
WASHER_D = 9.0
WASHER_T = 0.8
WASHER_FIT = 0.4
WALL_W = 3.0
WALL_H = STONE_T  # a correct stone sits flush with the rim
# Notches in the wall to get a finger under the stone
NOTCH_W = 25.0
CORNER_RELIEF_D = 2.0
ENGRAVE = 0.6
# Engraved strokes narrower than the 0.42 mm line close up when printed; bold
# text at these sizes keeps them at about 0.5 mm or wider.
BOLD = bd.FontStyle.BOLD

# --- Gauge ---
GAUGE_T = 8.0
GAUGE_W = 48.0
SLOT_DEPTH = 22.0
GAUGE_GAP = 8.0
POP_HOLE_D = 4.0  # to push an insert back out
# Feeler tab for the gap between a stone and the box wall. A true stone
# leaves FIT (0.25) all round; if this slides in anywhere, that edge is more
# than about 0.5 mm off and the overhang there would look uneven.
FEELER_T = 0.8
FEELER_W = 12.0
FEELER_L = 22.0
FEELER_LABEL_W = 12.0  # bar extension the tab's label is engraved on

assert max(depth for _, _, depth in KNOBS) + 2.0 <= GAUGE_T

# --- Printed replicas of the knob inserts, to try in a stone's pockets ---
REPLICA_GAP = 8.0
REPLICA_BASE_CHAMFER = 0.3  # takes the first layer's flare off the diameter


@cache
def side_wall():
    """The left side wall's outer face from EHT's STEP, laid flat as seen
    from outside, holes included."""
    back = bd.import_step(BACK_STEP)
    x_min = back.bounding_box().min.X
    face = max(
        (
            f
            for f in back.faces()
            if f.normal_at().X < -0.999 and abs(f.bounding_box().min.X - x_min) < 1e-3
        ),
        key=lambda f: f.area,
    )
    # Turning about Y by 90 deg sends the wall's normal (-X) up, its depth
    # (+Z) to +X and keeps its height on +Y.
    return bd.Rot(0, 90, 0) * bd.Pos(-x_min, 0, 0) * face


def wall_corners():
    """Side wall corners with its straight edges run on to sharp corners (the
    sheet metal rounds them with bends; the stone is cut straight),
    counter-clockwise from back-bottom."""
    lines = [
        (e.start_point(), e.end_point())
        for e in side_wall().outer_wire().edges()
        if e.geom_type == bd.GeomType.LINE
    ]
    corners = []
    for (a, b), (c, d) in zip(lines, lines[1:] + lines[:1]):
        # Where line a-b meets line c-d
        r, q = b - a, d - c
        t = ((c - a).X * q.Y - (c - a).Y * q.X) / (r.X * q.Y - r.Y * q.X)
        corners.append(bd.Vector(round(a.X + r.X * t, 6), round(a.Y + r.Y * t, 6)))
    assert len(corners) == 4
    if (
        sum(p.X * q.Y - q.X * p.Y for p, q in zip(corners, corners[1:] + corners[:1]))
        < 0
    ):
        corners.reverse()
    i = min(range(4), key=lambda i: corners[i].X + corners[i].Y)
    return corners[i:] + corners[:i]


@cache
def side_corners():
    """The enclosure's side as seen from outside, sharp-cornered, in the
    order bottom-back, front-bottom, top, top-back: each side wall edge
    moved out to the furthest point of the assembled enclosure (BACK and
    the FRONT cover on it) beyond it. That runs the back edge to the back
    face (past the bend) and takes in the cover over the slope and top."""
    wall = wall_corners()
    back = bd.import_step(BACK_STEP)
    front = FRONT_TO_BACK * bd.import_step(FRONT_STEP)
    # Seen from the side: depth (Z) across, height (Y) up
    pts = [
        bd.Vector(q.Z, q.Y)
        for shape in (back, front)
        for e in shape.edges()
        for q in (e.position_at(i / 8) for i in range(9))
    ]
    out = []
    for a, b in zip(wall, wall[1:] + wall[:1]):
        t = (b - a).normalized()
        n = bd.Vector(t.Y, -t.X)
        out.append(round(max((p - a).dot(n) for p in pts), 3))
    return grow(wall, out)


def grow(corners, amount):
    """Polygon with each edge moved outwards by `amount`, or by its own
    amount from a list (one per edge, starting with corners[0] to
    corners[1]), corners kept sharp. Negative shrinks it."""
    amounts = amount if isinstance(amount, list) else [amount] * len(corners)
    lines = []
    for p, q, a in zip(corners, corners[1:] + corners[:1], amounts):
        t = (q - p).normalized()
        n = bd.Vector(t.Y, -t.X)  # outward for a counter-clockwise polygon
        lines.append((p + n * a, t))
    out = []
    for (p, r), (q, s) in zip(lines[-1:] + lines[:-1], lines):
        k = ((q - p).X * s.Y - (q - p).Y * s.X) / (r.X * s.Y - r.Y * s.X)
        out.append(p + r * k)
    return out


def stone_corners(overhang=STONE_OVERHANG):
    return grow(side_corners(), overhang)


def holes():
    """Screw hole centres: rear-bottom, front-bottom, top."""
    centres = [w.edges()[0].arc_center for w in side_wall().inner_wires()]
    bottom = sorted((p for p in centres if p.Y < 60), key=lambda p: p.X)
    top = [p for p in centres if p.Y >= 60]
    assert len(bottom) == 2 and len(top) == 1
    return [bd.Vector(p.X, p.Y) for p in bottom + top]


def edge_distance(p, a, b):
    t = (b - a).normalized()
    return abs((p - a).X * t.Y - (p - a).Y * t.X)


def check():
    """Print the stone and hole geometry, next to what the Figma sheet says."""
    sc = side_corners()
    slope = sc[2] - sc[1]
    print(f"Slope angle: {math.degrees(math.atan2(slope.Y, -slope.X)):.2f} deg")
    # EHT Assembly Rev3 reference sizes; bottom and slope are over the
    # rounded corners, so these sharp ones run longer
    print(
        "Enclosure edges, sharp (Rev3 drawing): "
        + "  ".join(
            f"{n} {(q - p).length:.2f} ({ref})"
            for n, p, q, ref in zip(
                ("bottom", "slope", "top", "back"),
                sc,
                sc[1:] + sc[:1],
                ("130.09", "176", "50.29", "131.96"),
            )
        )
    )
    st = stone_corners()
    names = ["back-bottom", "front-bottom", "top", "top-back"]
    print("Stone corners (x from enclosure back face, y up):")
    for n, p in zip(names, st):
        print(f"  {n:13s} ({p.X:7.2f}, {p.Y:7.2f})")
    lengths = [(q - p).length for p, q in zip(st, st[1:] + st[:1])]
    print(
        "Stone edges (measured stone): "
        + "  ".join(
            f"{n} {length:.2f} ({m:g})"
            for n, length, m in zip(
                ("bottom", "slope", "top", "back"), lengths, MEASURED_STONE_EDGES
            )
        )
    )
    edges = {
        "bottom": (st[0], st[1]),
        "slope": (st[1], st[2]),
        "top": (st[2], st[3]),
        "back": (st[3], st[0]),
    }
    nearest = [("back", "bottom"), ("bottom", "slope"), ("slope", "top")]
    rb, fb, tp = holes()
    # The real enclosure: bottom holes 20 mm up (measured on a Katla)
    assert abs(rb.Y - 20) < 0.01 and abs(fb.Y - 20) < 0.01
    print(f"Holes, distance to the nearest stone edges (sheet: {SHEET_HOLE_EDGE:g}):")
    for n, p, pair in zip(
        ("rear-bottom", "front-bottom", "top"), (rb, fb, tp), nearest
    ):
        ds = [edge_distance(p, *edges[e]) for e in pair]
        print(
            f"  {n:13s} ({p.X:7.2f}, {p.Y:7.2f})  "
            + "  ".join(f"{e} {d:.2f}" for e, d in zip(pair, ds))
        )
        # A countersunk head needs stone all round it
        assert min(edge_distance(p, *e) for e in edges.values()) > SCREW_HEAD_D
    pitch = (fb - rb).length
    along = abs((tp - fb).dot(slope.normalized()))
    print(f"Bottom hole pitch: {pitch:.2f} (sheet: {SHEET_BOTTOM_PITCH:g})")
    print(
        f"Front-bottom to top, along slope: {along:.2f}"
        f" (sheet: {SHEET_SLOPE_PITCH:g}; straight line {(tp - fb).length:.2f})"
    )


def build_box():
    """The check box, its floor down on z = 0, laid out as the left side seen
    from outside. The screws go in from underneath."""
    pocket_corners = grow(stone_corners(), FIT)
    pocket = bd.Face(bd.Wire.make_polygon(pocket_corners))
    rim = bd.offset(pocket, WALL_W, kind=bd.Kind.ARC)
    # Printed inside corners come out rounded, and a sawn stone's corners are
    # sharp; relieve them so the corners can't hold the stone up.
    reliefs = [
        bd.Pos(c.X, c.Y) * bd.Circle(CORNER_RELIEF_D / 2) for c in pocket_corners
    ]
    # Finger notches in the middle of the back and bottom edges
    bb = bd.Face(bd.Wire.make_polygon(side_corners())).bounding_box()
    notches = [
        bd.Pos(bb.min.X, bb.center().Y) * bd.Rectangle(4 * WALL_W, NOTCH_W),
        bd.Pos(bb.center().X - 15, bb.min.Y) * bd.Rectangle(NOTCH_W, 4 * WALL_W),
    ]

    with bd.BuildPart() as part:
        bd.extrude(rim, FLOOR_T)
        bd.extrude(bd.Plane.XY.offset(FLOOR_T) * (rim - pocket), WALL_H)
        with bd.BuildSketch(bd.Plane.XY.offset(FLOOR_T)):
            bd.insert(reliefs)
        bd.extrude(amount=WALL_H, mode=bd.Mode.SUBTRACT)
        with bd.BuildSketch(bd.Plane.XY.offset(FLOOR_T)):
            bd.insert(notches)
        bd.extrude(amount=WALL_H, mode=bd.Mode.SUBTRACT)

        # Screw seats: countersunk from underneath, so the head sits flush
        # with the bottom and the 45 deg cone prints without support
        sink = (SCREW_HEAD_D - SCREW_HOLE_D) / 2
        for h in holes():
            with bd.Locations((h.X, h.Y, 0)):
                bd.Cone(
                    SCREW_HEAD_D / 2,
                    SCREW_HOLE_D / 2,
                    sink,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    mode=bd.Mode.SUBTRACT,
                )
                bd.Cylinder(
                    SCREW_HOLE_D / 2,
                    FLOOR_T,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    mode=bd.Mode.SUBTRACT,
                )
        # Nut pockets, open to the top so they print without support
        with (
            bd.BuildSketch(bd.Plane.XY.offset(FLOOR_T)),
            bd.Locations(*[(h.X, h.Y) for h in holes()]),
        ):
            bd.RegularPolygon((NUT_AF + NUT_FIT) / 2, 6, major_radius=False)
        bd.extrude(amount=-(NUT_H + NUT_FIT), mode=bd.Mode.SUBTRACT)
        # Washer pockets under the nuts; the floor overhangs their edge by
        # about 1 mm, which prints without support
        with (
            bd.BuildSketch(bd.Plane.XY.offset(FLOOR_T - NUT_H - NUT_FIT)),
            bd.Locations(*[(h.X, h.Y) for h in holes()]),
        ):
            bd.Circle((WASHER_D + WASHER_FIT) / 2)
        bd.extrude(amount=-WASHER_T, mode=bd.Mode.SUBTRACT)

    return part.part


def box_screws():
    """The three M4x20 screws, washers and nuts as they sit in the box:
    heads flush with its bottom, threads up, nuts flush in the floor."""
    flip = bd.Rot(180, 0, 0)  # build_screw() has its head up
    nut = bd.extrude(bd.RegularPolygon(NUT_AF / 2, 6, major_radius=False), NUT_H)
    washer = bd.extrude(bd.Circle(WASHER_D / 2) - bd.Circle(SCREW_HOLE_D / 2), WASHER_T)
    nut_z = FLOOR_T - NUT_H - NUT_FIT
    out = []
    for h in holes():
        out.append(bd.Pos(h.X, h.Y, 0) * flip * build_screw())
        out.append(bd.Pos(h.X, h.Y, nut_z - WASHER_T) * washer)
        out.append(bd.Pos(h.X, h.Y, nut_z) * nut)
    return out


def build_panel(both_faces=False):
    """Left side panel, inside face down on z = 0 and the outside face, with
    the screw countersinks, on top. The corners through the thickness and
    the outer face's edges are chamfered the way Binni finishes his stones.
    With both_faces the inside face is finished the same, so a printed one
    turned over fits the right side too."""
    outline = bd.Face(bd.Wire.make_polygon(stone_corners()))
    hs = holes()
    with bd.BuildPart() as part:
        bd.extrude(outline, STONE_T)
        # In one go: OpenCascade can't chamfer face edges that meet already
        # chamfered corners
        edges = part.edges().filter_by(bd.Axis.Z) + part.edges().group_by(bd.Axis.Z)[-1]
        if both_faces:
            edges += part.edges().group_by(bd.Axis.Z)[0]
        bd.chamfer(edges, PANEL_EDGE_CHAMFER)
        if not both_faces:
            bd.chamfer(part.edges().group_by(bd.Axis.Z)[0], PANEL_BASE_CHAMFER)
        with bd.Locations(*[(h.X, h.Y, STONE_T) for h in hs]):
            bd.CounterSinkHole(
                (SCREW_CLEAR_D + HOLE_COMP) / 2,
                SCREW_HEAD_D / 2,
                counter_sink_angle=SCREW_HEAD_ANGLE,
            )
        if both_faces:
            # Countersinks from underneath too: a 90 deg cone up from z = 0
            sink = (SCREW_HEAD_D - SCREW_CLEAR_D - HOLE_COMP) / 2
            for h in hs:
                with bd.Locations((h.X, h.Y, 0)):
                    bd.Cone(
                        SCREW_HEAD_D / 2,
                        (SCREW_CLEAR_D + HOLE_COMP) / 2,
                        sink,
                        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                        mode=bd.Mode.SUBTRACT,
                    )
    return part.part


def build_test_plate():
    """Open frame of the left panel to hold against a Katla, quick to print:
    the stone's outline as a rim, a ring round each screw hole, and ribs
    from each hole to the others and square to its nearest edges."""
    st = stone_corners()
    outline = bd.Face(bd.Wire.make_polygon(st))
    inner = bd.Face(bd.Wire.make_polygon(grow(st, -TEST_RIM_W)))
    hs = holes()

    def rib(a, b):
        d = b - a
        return (
            bd.Pos((a.X + b.X) / 2, (a.Y + b.Y) / 2)
            * bd.Rot(0, 0, math.degrees(math.atan2(d.Y, d.X)))
            * bd.Rectangle(d.length, TEST_RIB_W)
        )

    def foot(p, a, b):
        t = (b - a).normalized()
        return a + t * (p - a).dot(t)

    edges = list(zip(st, st[1:] + st[:1]))  # bottom, slope, top, back
    nearest = [(3, 0), (0, 1), (1, 2)]  # rear-bottom, front-bottom, top
    ribs = [rib(a, b) for a, b in zip(hs, hs[1:] + hs[:1])]
    ribs += [rib(h, foot(h, *edges[i])) for h, pair in zip(hs, nearest) for i in pair]
    rings = [bd.Pos(h.X, h.Y) * bd.Circle(TEST_RING_D / 2) for h in hs]
    frame = (outline - inner) + (bd.Sketch() + ribs + rings) & outline
    with bd.BuildPart() as part:
        bd.extrude(frame, TEST_PLATE_T)
        with bd.Locations(*[(h.X, h.Y, TEST_PLATE_T) for h in hs]):
            bd.Hole((SCREW_CLEAR_D + HOLE_COMP) / 2)
    return part.part


def build_stone(side):
    """Preview of a correctly cut stone sitting in the box: the left one
    outer face up, the right one outer face down, which is the same outline
    and holes."""
    stone = build_panel()
    if side == "right":
        stone = bd.mirror(stone, bd.Plane.XY.offset(STONE_T / 2))
    return bd.Pos(0, 0, FLOOR_T) * stone


def build_knob_replicas():
    """The knob inserts at their nominal size, side by side, flat side
    down: solid discs to drop into a cut stone's pockets."""
    parts, x = [], 0.0
    for _, d, depth in KNOBS:
        with bd.BuildPart() as disc:
            bd.Cylinder(
                d / 2, depth, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
            )
            bd.chamfer(disc.edges().group_by(bd.Axis.Z)[0], REPLICA_BASE_CHAMFER)
        parts.append(bd.Pos(x + d / 2, 0, 0) * disc.part)
        x += d + REPLICA_GAP
    return bd.Compound(children=parts)


def build_gauge():
    """Bar with the thickness slots open on its front edge (-Y) and the knob
    pockets behind them."""
    go, no_go = STONE_T + THICKNESS_TOL, STONE_T - THICKNESS_TOL
    slots = [(go, "GO"), (no_go, "NO")]
    widths = [w for w, _ in slots] + [d for _, d, _ in KNOBS]
    length = sum(widths) + GAUGE_GAP * (len(widths) + 1) + FEELER_LABEL_W
    xs, x = [], -length / 2 + GAUGE_GAP
    for w in widths:
        xs.append(x + w / 2)
        x += w + GAUGE_GAP

    with bd.BuildPart() as part:
        bd.Box(
            length,
            GAUGE_W,
            GAUGE_T,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
        )
        bd.fillet(part.edges().filter_by(bd.Axis.Z), radius=3.0)
        # Feeler tab off the +X end, flat on the bed
        with bd.Locations((length / 2 + FEELER_L / 2 - 1, 0, 0)):
            bd.Box(
                FEELER_L + 2,
                FEELER_W,
                FEELER_T,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        y0 = -GAUGE_W / 2
        for (w, _), sx in zip(slots, xs):
            with bd.Locations((sx, y0 + SLOT_DEPTH / 2 - 1, GAUGE_T / 2)):
                bd.Box(w, SLOT_DEPTH + 2, GAUGE_T + 2, mode=bd.Mode.SUBTRACT)
        for (_, d, depth), kx in zip(KNOBS, xs[len(slots) :]):
            ky = y0 + GAUGE_W - d / 2 - 4.0
            with bd.Locations((kx, ky, GAUGE_T)):
                bd.Hole((d + HOLE_COMP) / 2, depth=depth)
                bd.Hole(POP_HOLE_D / 2)

        with bd.BuildSketch(bd.Plane.XY.offset(GAUGE_T)):
            for (w, label), sx in zip(slots, xs):
                with bd.Locations((sx, y0 + SLOT_DEPTH + 13)):
                    bd.Text(label, 5.5, font_style=BOLD)
                with bd.Locations((sx, y0 + SLOT_DEPTH + 5)):
                    bd.Text(f"{w:g}", 5.5, font_style=BOLD)
            for (name, d, _), kx in zip(KNOBS, xs[len(slots) :]):
                with bd.Locations((kx, y0 + 12)):
                    bd.Text(name, 5, font_style=BOLD)
                with bd.Locations((kx, y0 + 5)):
                    bd.Text(f"Ø{d:g}", 5, font_style=BOLD)
            with bd.Locations(
                bd.Location((length / 2 - FEELER_LABEL_W / 2, 0), (0, 0, 90))
            ):
                bd.Text(f"BIL {FEELER_T:g} NEI", 5, font_style=BOLD)
        bd.extrude(amount=-ENGRAVE, mode=bd.Mode.SUBTRACT)
    return part


def build_screw():
    """DIN 7991 M4x20 countersunk screw, head up, its top at z = 0."""
    head_d, head_k, length = 8.0, 2.0, 20.0
    with bd.BuildPart() as part:
        # Widest at the top, narrowing down into the shank
        bd.Cone(
            2.0,
            head_d / 2,
            head_k,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
        )
        with bd.Locations((0, 0, -head_k)):
            bd.Cylinder(
                2.0,
                length - head_k,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
            )
    return part.part


def assembly():
    """EHT's enclosure with both stone panels screwed on, Z up: a list of
    (label, colour, shape)."""
    back = bd.import_step(BACK_STEP)
    front = FRONT_TO_BACK * bd.import_step(FRONT_STEP)
    # The cover is 0.25 mm wider each side than the side walls; the stones
    # rest on its edges
    x_wall = min(back.bounding_box().min.X, front.bounding_box().min.X)
    # Panel frame (depth, height, thickness out) onto the left side wall:
    # depth to +Z, thickness out to -X
    on_left = bd.Pos(x_wall, 0, 0) * bd.Rot(0, -90, 0)
    panel, screw = build_panel(), build_screw()
    screws = [bd.Pos(h.X, h.Y, STONE_T - 0.3) * screw for h in holes()]
    left = [on_left * panel] + [on_left * s for s in screws]
    right = [bd.mirror(s, bd.Plane.YZ) for s in left]
    stone, steel = bd.Color(0.33, 0.3, 0.28), bd.Color("silver")
    parts = [
        ("back", bd.Color(0.12, 0.12, 0.13), back),
        ("front", bd.Color(0.2, 0.2, 0.22), front),
    ]
    for side, shapes in (("left", left), ("right", right)):
        parts.append((f"stone_{side}", stone, shapes[0]))
        parts += [(f"screw_{side}_{i}", steel, s) for i, s in enumerate(shapes[1:])]
    # EHT's files have Y up
    upright = bd.Rot(90, 0, 0)
    return [(label, color, upright * shape) for label, color, shape in parts]


def run_assembly():
    """Show the enclosure with its stones, to see the overhang on the real
    thing."""
    parts = []
    for label, color, shape in assembly():
        shape.label, shape.color = label, color
        parts.append(shape)
    show(*parts, reset_camera=Camera.RESET)


def export_render_meshes(out_dir):
    """STL per part of the assembly, Z up in mm, for rendering."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for label, _, shape in assembly():
        bd.export_stl(
            shape, out / f"{label}.stl", tolerance=0.02, angular_tolerance=0.1
        )


def run():
    box = build_box()
    box.label, box.color = "box", bd.Color("orange")
    parts = [box]
    for i, screw in enumerate(box_screws()):
        screw.label, screw.color = f"screw_{i}", bd.Color("silver")
        parts.append(screw)
    stone = build_stone("left")
    stone.label, stone.color = "stone_left", bd.Color(0.15, 0.15, 0.17, 0.6)
    gauge = bd.Pos(0, -45, 0) * build_gauge().part
    gauge.label, gauge.color = "gauge", bd.Color("orange")
    show(*parts, stone, gauge, reset_camera=Camera.RESET)


def check_fit(box):
    """Nominal stones, left outer face up and right outer face down, sit in
    the box touching neither it nor the screws, flush with the rim, and the
    screw tips stay under the rim."""
    screws = box_screws()
    rim = box.bounding_box().max.Z
    for side in ("left", "right"):
        stone = build_stone(side)
        overlap = (box & stone).volume + sum((s & stone).volume for s in screws)
        print(f"Nominal {side} stone overlap with box and screws: {overlap:.6f} mm^3")
        assert overlap < 1e-6
        assert abs(stone.bounding_box().max.Z - rim) < 1e-6
    tip = max(s.bounding_box().max.Z for s in screws)
    print(f"Screw tips {rim - tip:.1f} mm under the rim")
    assert 0 < rim - tip < 3
    # Heads and nuts sit in their seats without the parts colliding
    clash = sum((s & box).volume for s in screws)
    print(f"Screw and nut overlap with box: {clash:.3f} mm^3")
    assert clash < 1e-6


def template_svg(side, overhang=STONE_OVERHANG):
    """A4 page with the stone at 1:1, seen from outside, to print on paper
    and cut out: the stone's cut line, the enclosure side inside it, and the
    screw holes with their countersinks. A scale bar to check that the
    printer didn't scale it."""
    page_w, page_h = 210.0, 297.0
    st, sc, hs = stone_corners(overhang), side_corners(), holes()
    xs = [p.X for p in st]
    ys = [p.Y for p in st]
    flip = -1 if side == "right" else 1
    ox = page_w / 2 - flip * (min(xs) + max(xs)) / 2
    oy = 40 + max(ys)  # stone top 40 mm below the page top

    def pt(p):
        return f"{ox + flip * p.X:.3f},{oy - p.Y:.3f}"

    def poly(corners, style):
        return f'<polygon points="{" ".join(pt(c) for c in corners)}" {style}/>'

    out = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{page_w}mm" '
            f'height="{page_h}mm" viewBox="0 0 {page_w} {page_h}" '
            'font-family="Helvetica, Arial, sans-serif">'
        ),
        f'<rect width="{page_w}" height="{page_h}" fill="white"/>',
        poly(st, 'fill="none" stroke="black" stroke-width="0.3"'),
        poly(
            sc, 'fill="none" stroke="#888" stroke-width="0.2" stroke-dasharray="2 1.5"'
        ),
    ]
    for h in hs:
        x, y = ox + flip * h.X, oy - h.Y
        out += [
            (
                f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{SCREW_CLEAR_D / 2}" fill="none" '
                'stroke="black" stroke-width="0.2"/>'
            ),
            (
                f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{SCREW_HEAD_D / 2}" fill="none" '
                'stroke="#888" stroke-width="0.15" stroke-dasharray="1 0.8"/>'
            ),
            (
                f'<path d="M{x - 6:.3f} {y:.3f}H{x + 6:.3f}M{x:.3f} {y - 6:.3f}V{y + 6:.3f}" '
                'stroke="black" stroke-width="0.1"/>'
            ),
        ]

    def num(v, digits=1):
        return f"{v:.{digits}f}".replace(".", ",")

    def page(v):
        return ox + flip * v.X, oy - v.Y

    def label(x, y, angle, text):
        # Keep text reading left to right whichever way the line runs
        if angle > 90:
            angle -= 180
        elif angle < -90:
            angle += 180
        return (
            f'<text x="{x:.2f}" y="{y:.2f}" font-size="3.2" text-anchor="middle" '
            f'dominant-baseline="middle" transform="rotate({angle:.2f} {x:.2f} {y:.2f})">'
            f"{text}</text>"
        )

    cx = sum(page(c)[0] for c in st) / len(st)
    cy = sum(page(c)[1] for c in st) / len(st)

    # Length of each side along it, just outside the outline (sharp corners)
    for a_, b_ in zip(st, st[1:] + st[:1]):
        (x0, y0), (x1, y1) = page(a_), page(b_)
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        length = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / length, (x1 - x0) / length
        if nx * (mx - cx) + ny * (my - cy) < 0:  # point away from the middle
            nx, ny = -nx, -ny
        angle = math.degrees(math.atan2(y1 - y0, x1 - x0))
        out.append(label(mx + nx * 5, my + ny * 5, angle, f"{num(length)} mm"))

    # Angle inside each corner, written along its bisector
    for i, c in enumerate(st):
        prev, nxt = st[i - 1], st[(i + 1) % len(st)]
        u, w = (prev - c).normalized(), (nxt - c).normalized()
        inside = math.degrees(math.acos(max(-1.0, min(1.0, u.dot(w)))))
        bis = (u + w).normalized()
        # Further in for a sharp corner, so the text clears both edges
        reach = 4.5 / math.sin(math.radians(inside) / 2)
        x, y = page(c + bis * reach)
        out.append(
            f'<text x="{x:.2f}" y="{y:.2f}" font-size="3.2" text-anchor="middle" '
            f'dominant-baseline="middle">{inside:.0f}°</text>'
        )

    # Each hole's distance square to its two nearest edges, and the spacing
    # between holes, as thin dimension lines
    edges = {
        "bottom": (st[0], st[1]),
        "slope": (st[1], st[2]),
        "top": (st[2], st[3]),
        "back": (st[3], st[0]),
    }
    nearest = [("back", "bottom"), ("bottom", "slope"), ("slope", "top")]

    def dim(p0, p1, text, side=1.0):
        (x0, y0), (x1, y1) = p0, p1
        length = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / length * side, (x1 - x0) / length * side
        angle = math.degrees(math.atan2(y1 - y0, x1 - x0))
        return [
            (
                f'<path d="M{x0:.2f} {y0:.2f}L{x1:.2f} {y1:.2f}" stroke="#c00" '
                'stroke-width="0.15"/>'
            ),
            label((x0 + x1) / 2 + nx * 2.2, (y0 + y1) / 2 + ny * 2.2, angle, text),
        ]

    for h, pair in zip(hs, nearest):
        for e in pair:
            a_, b_ = edges[e]
            t = (b_ - a_).normalized()
            foot = a_ + t * (h - a_).dot(t)
            out += dim(page(h), page(foot), num(edge_distance(h, a_, b_)))
    rb, fb, tp = hs
    out += dim(page(rb), page(fb), f"{num((fb - rb).length, 2)} mm", side=-1.0)
    out += dim(page(fb), page(tp), f"{num((tp - fb).length)} mm")
    back = ox + flip * min(xs)
    anchor = "end" if side == "right" else "start"
    out += [
        (
            f'<text x="{page_w / 2}" y="18" font-size="9" font-weight="bold" '
            f'text-anchor="middle">HLIÐARPLATA, +{overhang:g} mm</text>'
        ),
        # One sheet does both sides: turned over it is the other one
        (
            f'<text x="{page_w / 2}" y="25" font-size="4" text-anchor="middle">'
            + (
                "Vinstri hlið séð utan frá. Snúið blaðinu við fyrir hægri hlið."
                if side == "left"
                else "Hægri hlið séð utan frá. Snúið blaðinu við fyrir vinstri hlið."
            )
            + "</text>"
        ),
        (
            f'<text x="{back + flip * 3:.3f}" y="{oy - max(ys) / 2:.3f}" font-size="4" '
            f'text-anchor="{anchor}">BAK</text>'
        ),
        (
            f'<text x="{page_w / 2}" y="{oy + 15:.3f}" font-size="3.5" text-anchor="middle">'
            f"Heil lína: steinninn, {overhang:g} mm út fyrir hlífina.  "
            "Strikalína: álhlífin.</text>"
        ),
        (
            f'<text x="{page_w / 2}" y="{oy + 21:.3f}" font-size="3.5" text-anchor="middle">'
            f"Göt Ø{num(SCREW_CLEAR_D)} fyrir M4, úrsnörun Ø{num(SCREW_HEAD_D)} (DIN 7991). "
            "Rauð mál í mm frá miðju gats.</text>"
        ),
    ]
    # Scale check both ways: a laser printer can stretch along the paper
    # feed differently from across it
    sx, sy = page_w / 2 - 50, page_h - 30
    vx, vy = 12.0, 100.0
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
            f'<text x="{page_w / 2}" y="{sy + 8}" font-size="3.5" text-anchor="middle">'
            "Prentið í 100 % (raunstærð). Báðar línurnar eiga að vera 100 mm.</text>"
        ),
        "</svg>",
    ]
    return "\n".join(out)


# --- Stonemason's drawing ---
# One A4 sheet per side: the outside face at 1:1 with its dimensions, tables
# of the corners and holes in mm from corner 1 (back-bottom), and a section
# through the back hole at 2:1 showing the countersink and the chamfer.
DRAWING_DATE = "27. nóvember 2026"
DETAIL_SCALE = 1.5
DETAIL_LEN = 42.0  # how far in from the back edge the section shows


def drawing_data():
    """The stone's corners and holes in mm from corner 1, and each hole's
    distance square to its two nearest edges."""
    st, hs = stone_corners(), holes()
    o = st[0]

    def rel(v):
        return (round(v.X - o.X, 2), round(v.Y - o.Y, 2))

    edges = {
        "botni": (st[0], st[1]),
        "halla": (st[1], st[2]),
        "toppi": (st[2], st[3]),
        "baki": (st[3], st[0]),
    }
    nearest = [("baki", "botni"), ("botni", "halla"), ("halla", "toppi")]
    return {
        "corners": [rel(v) for v in st],
        "holes": [rel(v) for v in hs],
        "edge_dist": [
            [(e, edge_distance(h, *edges[e])) for e in pair]
            for h, pair in zip(hs, nearest)
        ],
    }


def corner_angles(corners):
    out = []
    for i, c in enumerate(corners):
        u = (bd.Vector(*corners[i - 1]) - bd.Vector(*c)).normalized()
        w = (bd.Vector(*corners[(i + 1) % len(corners)]) - bd.Vector(*c)).normalized()
        out.append(math.degrees(math.acos(max(-1.0, min(1.0, u.dot(w))))))
    return out


def draw_hole_detail(sh, ox, oy, flip):
    """Section B-B through the back hole at 2:1, its top-left at (ox, oy):
    the stone from its back edge to past the hole, outside face up, with the
    countersink, the through hole and the outside face's chamfer."""
    s, t, ch = DETAIL_SCALE, STONE_T, PANEL_EDGE_CHAMFER
    hx = holes()[0].X - stone_corners()[0].X
    r, R = STONE_HOLE_D / 2, SCREW_HEAD_D / 2
    sink = R - r  # 90 deg: as deep as it is wide on each side
    w = DETAIL_LEN * s
    x0 = ox + (w if flip else 0)
    fx = -1 if flip else 1
    y0 = oy + 16 + t * s  # inside face

    def p(x, y):
        return (x0 + fx * x * s, y0 - y * s)

    back = [
        p(0, 0),
        p(hx - r, 0),
        p(hx - r, t - sink),
        p(hx - R, t),
        p(ch, t),
        p(0, t - ch),
    ]
    front = [
        p(hx + r, 0),
        p(DETAIL_LEN, 0),
        p(DETAIL_LEN, t),
        p(hx + R, t),
        p(hx + r, t - sink),
    ]
    clip = "".join(
        "M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in piece) + "Z"
        for piece in (back, front)
    )
    sh.out.append(f'<clipPath id="cut"><path d="{clip}"/></clipPath>')
    hatch = "".join(f"M{ox - 40 + i * 1.5:.2f} {y0:.2f}l40 -40" for i in range(90))
    sh.out.append(
        f'<path d="{hatch}" stroke="#666" stroke-width="0.12" clip-path="url(#cut)"/>'
    )
    # Outline, leaving the break on the far end thin
    sh.path("M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in [*back, back[0]]), w=0.35)
    sh.path(
        "M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in front[2:] + front[:2]), w=0.35
    )
    sh.line(p(DETAIL_LEN, 0), p(DETAIL_LEN, t), w=0.15, dash="2 1")
    # Hole centre line
    sh.line(p(hx, -3), p(hx, t + 3), w=0.1, dash="3 0.8 0.5 0.8")
    sh.text((x0 + fx * w / 2, oy - 3), "SNIÐ GEGNUM GAT A  1,5:1", 2.8, bold=True)
    sh.dim(p(0, t), p(hx, t), -13 * fx, num(hx))
    sh.dim(p(hx - R, t), p(hx + R, t), -5 * fx, f"Ø{num(SCREW_HEAD_D)} × 90°")
    sh.dim(p(hx - r, 0), p(hx + r, 0), 5 * fx, f"Ø{num(STONE_HOLE_D)}")
    sh.dim(p(DETAIL_LEN, 0), p(DETAIL_LEN, t), 5 * fx, num(t))
    lx, ly = p(ch / 2, t - ch / 2)
    sh.line((lx, ly), (lx - fx * 8, ly - 9), w=0.13)
    sh.arrow((lx, ly), (lx - fx * 8, ly - 9))
    sh.text(
        (lx - fx * 9, ly - 11),
        f"fas {num(ch)} × 45°",
        2.6,
        anchor="end" if not flip else "start",
    )
    side_anchor = "end" if not flip else "start"
    sh.text(p(-2, t - 2), "ytri hlið", 2.4, anchor=side_anchor)
    sh.text(p(-2, 2), "innri hlið", 2.4, anchor=side_anchor)


def draw_view(sh, flip):
    """The outside face at 1:1 on the page with its corners, angles, edge
    lengths and holes dimensioned; returns its left edge and top."""
    d = drawing_data()
    corners, hs = d["corners"], d["holes"]
    w_model = max(x for x, _ in corners)
    h_model = max(y for _, y in corners)
    # 1:1, the back edge towards the page edge it's dimensioned from
    top = 44.0
    x_left = PAGE_W - 33 - w_model if flip else 33.0
    x0 = x_left + (w_model if flip else 0)
    fx = -1 if flip else 1

    def p(v):
        return (x0 + fx * v[0], top + h_model - v[1])

    st = [bd.Vector(*c) for c in corners]
    sc = [bd.Vector(*p(xy(c - stone_corners()[0]))) for c in side_corners()]
    sh.poly([xy(v) for v in sc], w=0.15, dash="2 1.5", color="#888")
    sh.poly([p(c) for c in corners], w=0.4)
    face = bd.Face(bd.Wire.make_polygon(st))
    inner = bd.offset(face, -PANEL_EDGE_CHAMFER, kind=bd.Kind.INTERSECTION)
    sh.poly([p(xy(v)) for v in loop(inner.faces()[0])], w=0.1)
    for i, hc in enumerate(hs):
        c = p(hc)
        sh.circle(c, STONE_HOLE_D / 2, w=0.25)
        sh.circle(c, SCREW_HEAD_D / 2, w=0.18)
        for a, b in (((-7, 0), (7, 0)), ((0, -7), (0, 7))):
            sh.line(
                (c[0] + a[0], c[1] + a[1]),
                (c[0] + b[0], c[1] + b[1]),
                w=0.08,
                dash="2 0.6 0.4 0.6",
            )
        sh.text((c[0] + fx * 6.5, c[1] - 6), "ABC"[i], 3.2, bold=True)

    # Corner numbers just outside each corner, and the angles inside them
    cx = sum(c[0] for c in corners) / 4
    cy = sum(c[1] for c in corners) / 4
    for i, (c, ang) in enumerate(zip(corners, corner_angles(corners))):
        v = bd.Vector(c[0] - cx, c[1] - cy).normalized() * 8
        sh.text(p((c[0] + v.X, c[1] + v.Y)), str(i + 1), 3.2, bold=True)
        u = (st[i - 1] - st[i]).normalized() + (st[(i + 1) % 4] - st[i]).normalized()
        q = st[i] + u.normalized() * (6 / math.sin(math.radians(ang) / 2))
        sh.text(p(xy(q)), f"{ang:.0f}°", 2.8)

    # Overall dimensions; "right of a->b" flips with the view
    f = -1 if flip else 1
    c1, c2, c3, c4 = corners
    sh.dim(p(c1), p(c2), 9 * f, num(c2[0]))
    sh.dim(p(c1), p(c4), -8 * f, num(c4[1]))
    sh.line(p(c3), p((0, c3[1])), w=0.1, dash="2 1")
    sh.dim(p(c1), p((0, c3[1])), -17 * f, num(c3[1]))
    sh.dim(p((0, c3[1])), p(c3), -5 * f, num(c3[0]))
    # Edge lengths along the slope and the top
    for a, b in ((c2, c3), (c3, c4)):
        sh.dim(p(a), p(b), 6 * f, num((bd.Vector(*b) - bd.Vector(*a)).length))

    # Each hole square to its two nearest edges, and A-B
    for h, dists in zip(hs, d["edge_dist"]):
        hv = bd.Vector(*h)
        for e, dist in dists:
            ia = {"botni": 0, "halla": 1, "toppi": 2, "baki": 3}[e]
            a, b = st[ia], st[(ia + 1) % 4]
            t = (b - a).normalized()
            foot = a + t * (hv - a).dot(t)
            sh.dim(p(h), p(xy(foot)), 0, num(dist))
    sh.dim(p(hs[0]), p(hs[1]), 0, num(hs[1][0] - hs[0][0], 2))
    sh.text(p((8, 75)), "BAK", 3.0, anchor="end" if flip else "start")
    return x_left, top


def email_svg(side):
    """Just the stone with its main dimensions and thickness, cropped round
    it, for pasting into an email."""
    flip = side == "right"
    sh = Sheet()
    x_left, top = draw_view(sh, flip)
    w_model = max(x for x, _ in drawing_data()["corners"])
    tx = x_left + w_model - 2 if not flip else x_left + 2
    anchor = "end" if not flip else "start"
    name = {"left": "Vinstri hlið", "right": "Hægri hlið"}[side]
    sh.text((tx, top + 6), name, 5.0, anchor=anchor, bold=True)
    sh.text(
        (tx, top + 13), f"Þykkt er {num(STONE_T, 0)} mm", 5.0, anchor=anchor, bold=True
    )
    sh.text((tx, top + 19), "séð utan frá, mál í mm", 3.0, anchor=anchor)
    return sh.svg(viewbox=(8.0, top - 14, PAGE_W - 16, 200.0))


def drawing_svg(side):
    d = drawing_data()
    corners, hs = d["corners"], d["holes"]
    w_model = max(x for x, _ in corners)
    flip = side == "right"
    sh = Sheet()
    name = {"left": "VINSTRI", "right": "HÆGRI"}[side]
    other = "Hægri" if side == "left" else "Vinstri"

    sh.text((14, 14), f"KATLA – HLIÐARSTEINN: {name}", 5.2, anchor="start", bold=True)
    # The one number he must not miss
    sh.text(
        (PAGE_W - 14, 14),
        f"Þykkt er {num(STONE_T, 0)} mm",
        5.2,
        anchor="end",
        bold=True,
    )
    sh.text(
        (14, 21),
        f"Hraunsteinn {num(STONE_T)} mm · mál í mm · mælikvarði 1:1 "
        f"· Genki Instruments · {DRAWING_DATE}",
        3.0,
        anchor="start",
    )
    sh.text(
        (14, 26),
        f"Séð utan frá. {other} steinninn er spegilmynd af þessum. "
        "Teikningin er í raunstærð: prentið í 100 %.",
        3.0,
        anchor="start",
    )
    sh.line((14, 30), (PAGE_W - 14, 30), w=0.3)

    x_left, top = draw_view(sh, flip)

    # Tables in the free space in front of the slope, top corner side
    tx = x_left + 20 if flip else x_left + w_model - 55
    sh.table(
        tx,
        top + 2,
        "Horn",
        ("", "x", "y"),
        [(str(i + 1), num(x), num(y)) for i, (x, y) in enumerate(corners)],
        (7, 14, 14),
    )
    sh.table(
        tx,
        top + 30,
        "Göt",
        ("", "x", "y"),
        [("ABC"[i], num(x), num(y)) for i, (x, y) in enumerate(hs)],
        (7, 14, 14),
    )
    sh.text((tx, top + 52), "x frá bakbrún, y frá botnbrún.", 2.4, anchor="start")

    draw_hole_detail(sh, (PAGE_W - DETAIL_LEN * DETAIL_SCALE) / 2, 230.0, flip)

    y = PAGE_H - 20
    notes = [
        (
            f"Efni: hraunsteinn, {num(STONE_T)} mm þykkur (±{num(THICKNESS_TOL)}). "
            "Útlínur ±0,5. Mál eru að hvössum hornum, fyrir fösun."
        ),
        (
            f"Steinninn nær {num(STONE_OVERHANG, 0)} mm út fyrir álkassann (grá "
            "strikalína) á öllum hliðum."
        ),
        (
            f"Fasar 45°, {num(PANEL_EDGE_CHAMFER)} mm, á öllum brúnum ytri flatar og "
            "á hornbrúnunum fjórum. Hornin sjálf hvöss, ekki rúnnuð."
        ),
        (
            f"Göt A, B, C: Ø{num(STONE_HOLE_D)} í gegn ({num(STONE_HOLE_MIN)}–"
            f"{num(STONE_HOLE_D)} í lagi), úrsnörun Ø{num(SCREW_HEAD_D)} "
            "× 90° á ytri hlið (M4×20 DIN 7991). Mál að miðju gats."
        ),
    ]
    for n_ in notes:
        sh.text((14, y), n_, 2.6, anchor="start")
        y += 4.0
    # Scale check at 1:1
    sx, sy = PAGE_W - 14 - 50, PAGE_H - 12.0  # beside the notes
    sh.path(
        f"M{sx} {sy}H{sx + 50}M{sx} {sy - 2}V{sy + 2}M{sx + 50} {sy - 2}V{sy + 2}",
        w=0.3,
    )
    sh.text((sx + 25, sy - 3), "50 mm", 2.4)
    return sh.svg()


def export_drawing():
    """The stonemason's drawing, one A4 sheet per side. To make the PDF:
    rsvg-convert -f pdf -o katla_stone_drawing.pdf katla_stone_drawing_*.svg"""
    for side in ("left", "right"):
        Path(f"katla_stone_drawing_{side}.svg").write_text(drawing_svg(side))
        Path(f"katla_stone_email_{side}.svg").write_text(email_svg(side))


def export():
    check()
    export_drawing()
    for side in ("left", "right"):
        Path(f"katla_stone_template_{side}.svg").write_text(template_svg(side))
    # One PDF to print at 100 %, one side per sheet: the office Brother
    # defaults to duplex, and a sheet's back never lines up with its front.
    #   rsvg-convert -f pdf -o katla_stone_template.pdf katla_stone_template_*.svg
    #   lp -o sides=one-sided -o Duplex=None -o print-scaling=none \
    #     katla_stone_template.pdf
    box = build_box()
    check_fit(box)
    for name, part in (
        ("katla_stone_jig", box),
        ("katla_stone_gauge", build_gauge().part),
        ("katla_knob_replicas", build_knob_replicas()),
        ("katla_side_panel", build_panel(both_faces=True)),
        ("katla_side_test_left", build_test_plate()),
    ):
        assert part is not None and part.is_valid
        bd.export_step(part, f"{name}.step")
        bd.export_stl(part, f"{name}.stl")
        bb = part.bounding_box()
        print(f"Exported: {name}.step, {name}.stl")
        print(f"  {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")


if __name__ == "__main__":
    export()
