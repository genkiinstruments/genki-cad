import build123d as bd
import motor_wheel_jig_v2 as w

import motor_jig as mj

# Dimensioned drawing of motor_wheel_jig_v2: the five-motor base from above
# and from the front at 1:1, and one fin seen from its motor side at 2:1,
# with the rotor and encoder board drawn in for reference.

PAGE = (330.0, 215.0)
DRAFT = bd.Draft(
    font_size=2.6,
    arrow_length=1.8,
    line_width=0.18,
    decimal_precision=2,
    display_units=False,
)
N = w.N_MOTORS


class View:
    """One orthographic view of a shape, placed on the page: model
    coordinates (u, v) across and up the view map to page millimetres."""

    def __init__(self, shape, eye, up, uv_min, origin, scale=1.0):
        bb = shape.bounding_box()
        look_at = bb.center()
        visible, hidden = shape.project_to_viewport(
            look_at + bd.Vector(*eye) * 1000, viewport_up=up, look_at=look_at
        )
        both = bd.Compound(children=[*visible, *hidden]).bounding_box()
        self.uv_min, self.origin, self.scale = uv_min, origin, scale
        place = bd.Pos(*origin) * bd.Pos(-both.min.X * scale, -both.min.Y * scale)
        self.visible = [place * e.scale(scale) for e in visible]
        self.hidden = [place * e.scale(scale) for e in hidden]

    def at(self, u, v):
        return (
            self.origin[0] + (u - self.uv_min[0]) * self.scale,
            self.origin[1] + (v - self.uv_min[1]) * self.scale,
        )

    def dim(self, p0, p1, offset, value):
        """Dimension between two model points, labelled with the true size.
        A positive offset puts it above a left-to-right pair of points, or
        to the left of a bottom-to-top pair."""
        return bd.ExtensionLine(
            border=[self.at(*p0), self.at(*p1)],
            offset=-offset,
            draft=DRAFT,
            label=f"{value:g}",
        )

    def circle(self, u, v, d):
        x, y = self.at(u, v)
        return bd.Pos(x, y) * bd.Circle(d / 2 * self.scale).edge()


def note(text, x, y, size=3.0):
    return bd.Pos(x, y) * bd.Text(
        text, font_size=size, align=(bd.Align.MIN, bd.Align.MIN)
    )


def build():
    base = w.build_base(N)
    x0, x1 = w.BASE_X0, w.base_x1(N)
    y0, y1 = w.BASE_Y0, w.RIB_Y1
    top_z = w.AXIS_Z + w.FIN_R
    dims, refs, notes = [], [], []

    # From above: x across, y up the page (cables at the top)
    top = View(base, (0, 0, 1), (0, 1, 0), (x0, y0), (22, 128))
    dims += [
        top.dim((x0, y1), (x1, y1), 14, x1 - x0),
        top.dim((w.fin_x(0), y1), (w.fin_x(1), y1), 6, w.PITCH),
        top.dim((x1, y0), (x1, y1), -8, y1 - y0),
        top.dim((x1, y0), (x1, w.BASE_Y1), -16, w.BASE_Y1 - y0),
    ]
    notes.append(note("FROM ABOVE, 1:1  (fingers below, cables above)", 22, 190))

    # From the front: x across, z up
    front = View(base, (0, -1, 0), (0, 0, 1), (x0, 0), (22, 52))
    dims += [
        front.dim((x1, 0), (x1, top_z), -8, top_z),
        front.dim((x1, 0), (x1, w.AXIS_Z), -16, w.AXIS_Z),
        front.dim((-w.FIN_T, top_z), (0, top_z), 5, w.FIN_T),
        front.dim((x0, 0), (x0, w.BASE_H), 6, w.BASE_H),
        front.dim((w.fin_x(3), top_z), (w.fin_x(4), top_z), 5, w.PITCH),
    ]
    notes.append(note("FROM THE FRONT, 1:1", 22, 104))

    # One fin from its motor side, looking back along the row: y across
    # (cables to the right), z up
    side = View(w.build_base(1), (1, 0, 0), (0, 0, 1), (y0, 0), (214, 52), scale=2.0)
    h = mj.STANDOFF_SQUARE / 2
    rib_face = w.RIB_Y1
    dims += [
        side.dim((y0, 0), (y0, w.AXIS_Z), 9, w.AXIS_Z),
        side.dim((-h, w.AXIS_Z + h), (h, w.AXIS_Z + h), 22, mj.STANDOFF_SQUARE),
        side.dim((rib_face, 0), (rib_face, w.WALL_H), -7, round(w.WALL_H, 2)),
        side.dim((rib_face, 0), (rib_face, w.RIB_H), -15, w.RIB_H),
        side.dim(
            (-w.FIN_R, w.AXIS_Z - w.POCKET_W / 2),
            (-w.FIN_R, w.AXIS_Z + w.POCKET_W / 2),
            5,
            w.POCKET_W,
        ),
        side.dim((w.WALL_Y0, 0), (w.WALL_Y1, 0), -6, w.WALL_T),
        side.dim((y0, 0), (w.BASE_Y1, 0), -14, w.BASE_Y1 - y0),
    ]
    refs += [
        side.circle(0, w.AXIS_Z, mj.MOTOR_D),
        side.circle(0, w.AXIS_Z, mj.ENC_PCB_D),
    ]
    notes += [
        note("ONE FIN FROM ITS MOTOR SIDE, 2:1", 214, 152),
        note("thin circles: rotor 34.5 and encoder board 30", 214, 147, 2.4),
        note("MOTOR WHEEL JIG V2", 214, 196, 5.0),
        note(
            f"{N} x FIT1034 at {w.PITCH:g} mm, fins {w.FIN_T:g} mm,"
            f" M2.5x{w.SCREW_L:g} into the motor's standoffs",
            214,
            190,
            2.4,
        ),
        note(
            f"connector pockets {w.POCKET_W:g} wide x {w.POCKET_DEPTH:g} deep,"
            f" board on {w.PAD_H:g} mm pads",
            214,
            185.5,
            2.4,
        ),
        note("drivers upright on the back ribs, M2x6 self-tapping", 214, 181, 2.4),
        note("all dimensions in mm", 214, 176.5, 2.4),
    ]

    svg = bd.ExportSVG(margin=0)
    svg.add_layer("page", line_color=bd.Color("white"), line_weight=0.01)
    svg.add_layer(
        "hidden",
        line_color=bd.Color(0.6, 0.6, 0.6),
        line_weight=0.13,
        line_type=bd.LineType.ISO_DASH,
    )
    svg.add_layer("visible", line_weight=0.3)
    svg.add_layer("ref", line_color=bd.Color(0.15, 0.45, 0.8), line_weight=0.15)
    svg.add_layer(
        "dims",
        fill_color=bd.Color(0.75, 0.15, 0.15),
        line_color=bd.Color(0.75, 0.15, 0.15),
        line_weight=0.1,
    )
    svg.add_layer("notes", fill_color=bd.Color(0, 0, 0), line_weight=0.01)
    # A frame the size of the page keeps the views where they were placed
    svg.add_shape(bd.Pos(PAGE[0] / 2, PAGE[1] / 2) * bd.Rectangle(*PAGE), layer="page")
    for view in (top, front, side):
        svg.add_shape(view.hidden, layer="hidden")
        svg.add_shape(view.visible, layer="visible")
    svg.add_shape(refs, layer="ref")
    svg.add_shape(dims, layer="dims")
    svg.add_shape(notes, layer="notes")
    svg.write("motor_wheel_jig_v2_drawing.svg")
    print("Exported: motor_wheel_jig_v2_drawing.svg")


if __name__ == "__main__":
    build()
