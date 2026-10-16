import build123d as bd

# Lid for the top tray of the large IKEA RÅSKOG trolley (35x45x77 cm), the
# printed stand-in for NORRÅVA 005.428.61 (42x31 cm), which ikea.is does not
# list.
#
# 420x310 mm does not fit the P2S bed (256x256) whole or in halves, so the
# lid is four 210x155 tiles glued together. The plate seams are dovetailed
# so the tiles cannot slide apart, and every tab points the same way along
# its seam: the tab's owner drops onto its neighbour from above, and the
# rib under the neighbour's seam catches the tab as a glue ledge.
#
# Glue up in this order, all tops facing up:
#   1. (+X, +Y)
#   2. (+X, -Y) and (-X, +Y), tabs dropping into tile 1
#   3. (-X, -Y), tabs dropping into both
#
# A skirt under the plate drops inside the tray's rim, so the lid cannot
# slide off the trolley.
#
# MEASURE BEFORE PRINTING: the TRAY_* values are estimates, not measured.
# Print fit_test first; it is one corner of the skirt.

# --- Tray (MEASURE: inside of the top tray at its rim) ---
TRAY_IN_L = 396.0  # along the trolley's 45 cm side
TRAY_IN_W = 286.0  # along the 35 cm side
TRAY_IN_R = 25.0  # inside corner radius at the rim
SKIRT_CLEARANCE = 1.0  # per side, inside the tray

# --- Lid ---
LID_L = 420.0  # NORRÅVA's footprint
LID_W = 310.0
LID_R = 20.0
PLATE_T = 4.0
TOP_CHAMFER = 1.0  # softens the top edge, on the print bed

# --- Skirt and seam ribs, under the plate ---
SKIRT_T = 2.4
SKIRT_H = 8.0
RIB_W = 14.0  # carries the neighbour's dovetail tabs
RIB_H = 8.0

# --- Dovetails ---
TAB_NECK = 14.0
TAB_HEAD = 22.0
TAB_DEPTH = 10.0
TAB_CLEARANCE = 0.15  # per side, room for glue
TABS_PER_EDGE = 2  # on each tile's half of a seam

SKIRT_L = TRAY_IN_L - 2 * SKIRT_CLEARANCE
SKIRT_W = TRAY_IN_W - 2 * SKIRT_CLEARANCE
SKIRT_R = TRAY_IN_R - SKIRT_CLEARANCE

assert SKIRT_L < LID_L and SKIRT_W < LID_W, "skirt wider than the lid"
assert RIB_W > TAB_DEPTH + TAB_CLEARANCE, "rib does not carry the tabs"
assert LID_L / 2 + TAB_DEPTH < 256 and LID_W / 2 < 256, "tile overflows the P2S"

BIG = 1000.0
TILES = [(sx, sy) for sx in (-1, 1) for sy in (-1, 1)]


def quadrant(sx, sy):
    return bd.Pos(sx * BIG / 2, sy * BIG / 2) * bd.Rectangle(BIG, BIG)


def dovetail(neck_at, axis, offset=0.0):
    """A tab whose neck sits on a seam, pointing +X or +Y along `axis`.
    neck_at is the tab's centre along the seam; offset grows it for sockets."""
    n, h, d = TAB_NECK / 2 + offset, TAB_HEAD / 2 + offset, TAB_DEPTH + offset
    # The neck starts behind the seam so the tab fuses with its tile
    pts = [(-1.0, -n), (d, -h), (d, h), (-1.0, n)]
    face = bd.Polygon(*pts, align=None)
    if axis == "y":
        face = bd.Rot(0, 0, 90) * face
    return bd.Pos(*((0, neck_at) if axis == "x" else (neck_at, 0))) * face


def tabs():
    """(owner tile, tab face) for every dovetail. On the X seam the -X tiles
    own the tabs, on the Y seam the -Y tiles do."""
    out = []
    for k in range(TABS_PER_EDGE):
        frac = (k + 1) / (TABS_PER_EDGE + 1)
        for s in (-1, 1):
            y = s * frac * SKIRT_W / 2
            out.append(((-1, s), y, "x"))
            x = s * frac * SKIRT_L / 2
            out.append(((s, -1), x, "y"))
    return out


def tile_outline(sx, sy):
    lid = bd.RectangleRounded(LID_L, LID_W, LID_R)
    face = quadrant(sx, sy)
    for owner, at, axis in tabs():
        if owner == (sx, sy):
            face += dovetail(at, axis)
        elif (axis == "x" and owner[1] == sy) or (axis == "y" and owner[0] == sx):
            face -= dovetail(at, axis, TAB_CLEARANCE)
    return face & lid


def tile(sx, sy):
    """One tile, upright, the lid's top face at z = PLATE_T."""
    plate = bd.extrude(tile_outline(sx, sy), PLATE_T)
    top = plate.faces().sort_by(bd.Axis.Z)[-1]
    # Chamfer only the lid's outer edge, not the seams
    outer = [
        e
        for e in top.edges()
        if abs(abs(e.center().X) - LID_L / 2) < 1e-3
        or abs(abs(e.center().Y) - LID_W / 2) < 1e-3
        or (e.geom_type != bd.GeomType.LINE and e.radius > LID_R - 1e-3)
    ]
    plate = bd.chamfer(outer, TOP_CHAMFER)

    skirt_out = bd.RectangleRounded(SKIRT_L, SKIRT_W, SKIRT_R)
    skirt_in = bd.RectangleRounded(
        SKIRT_L - 2 * SKIRT_T, SKIRT_W - 2 * SKIRT_T, SKIRT_R - SKIRT_T
    )
    under = (skirt_out - skirt_in) & quadrant(sx, sy)
    seam_x = bd.Pos(sx * RIB_W / 2, 0) * bd.Rectangle(RIB_W, BIG)
    seam_y = bd.Pos(0, sy * RIB_W / 2) * bd.Rectangle(BIG, RIB_W)
    under += (seam_x + seam_y) & skirt_in & quadrant(sx, sy)
    below = bd.extrude(bd.Plane.XY * under, -max(SKIRT_H, RIB_H))
    part = plate + below
    part.label = f"tile_{'m' if sx < 0 else 'p'}x_{'m' if sy < 0 else 'p'}y"
    return part


def fit_test():
    """The +X+Y corner of the skirt under a thin plate, to try in the tray."""
    size = 80.0
    region = bd.Pos(LID_L / 2 - size / 2, LID_W / 2 - size / 2) * bd.Rectangle(
        size, size
    )
    lid = bd.RectangleRounded(LID_L, LID_W, LID_R)
    skirt_out = bd.RectangleRounded(SKIRT_L, SKIRT_W, SKIRT_R)
    skirt_in = bd.RectangleRounded(
        SKIRT_L - 2 * SKIRT_T, SKIRT_W - 2 * SKIRT_T, SKIRT_R - SKIRT_T
    )
    plate = bd.extrude(lid & region, 1.6)
    skirt = bd.extrude((skirt_out - skirt_in) & region, -SKIRT_H)
    return plate + skirt


def for_printing(part):
    """Top face down on the bed, bottom-left corner at the origin."""
    p = bd.Rot(180, 0, 0) * part
    bb = p.bounding_box()
    return bd.Pos(-bb.min.X, -bb.min.Y, -bb.min.Z) * p


def run():
    from ocp_vscode import Camera, show

    colors = ["orange", "steelblue", "seagreen", "tomato"]
    parts = []
    for (sx, sy), c in zip(TILES, colors):
        t = tile(sx, sy)
        t.color = bd.Color(c)
        parts.append(t)
    show(*parts, reset_camera=Camera.RESET)


def export():
    for sx, sy in TILES:
        t = tile(sx, sy)
        assert t.is_valid
        p = for_printing(t)
        name = f"raskog_lid_{t.label}"
        bd.export_step(p, f"{name}.step")
        bd.export_stl(p, f"{name}.stl")
        bb = p.bounding_box()
        print(
            f"Exported: {name}  {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm"
        )
    f = for_printing(fit_test())
    assert f.is_valid
    bd.export_step(f, "raskog_lid_fit_test.step")
    bd.export_stl(f, "raskog_lid_fit_test.stl")
    print("Exported: raskog_lid_fit_test")


if __name__ == "__main__":
    export()
