import math

import build123d as bd

# Drafting helpers for the stonemason's drawings: an SVG sheet in paper mm
# with dimension lines, arrowheads and tables, numbers with decimal commas.

PAGE_W, PAGE_H = 210.0, 297.0  # A4 portrait: the office Brother crops landscape


def loop(face):
    """The face's outline corners in order round it."""
    return [
        bd.Vector(e.start_point().X, e.start_point().Y)
        for e in face.outer_wire().order_edges()
    ]


def num(v, digits=1):
    return f"{v:.{digits}f}".replace(".", ",")


def xy(v):
    return (v.X, v.Y)


class Sheet:
    """SVG in paper mm with the few drafting marks the drawing needs."""

    def __init__(self):
        self.out = []

    def path(self, d, w=0.18, dash=None, color="black", fill="none"):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.out.append(
            f'<path d="{d}" fill="{fill}" stroke="{color}" stroke-width="{w}"{da}/>'
        )

    def poly(self, pts, **kw):
        self.path("M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in pts) + "Z", **kw)

    def line(self, a, b, **kw):
        self.path(f"M{a[0]:.3f} {a[1]:.3f}L{b[0]:.3f} {b[1]:.3f}", **kw)

    def circle(self, c, r, w=0.18, dash=None):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.out.append(
            f'<circle cx="{c[0]:.3f}" cy="{c[1]:.3f}" r="{r:.3f}" fill="none" '
            f'stroke="black" stroke-width="{w}"{da}/>'
        )

    def text(self, p, s, size=2.6, anchor="middle", angle=0.0, bold=False):
        if angle > 90:
            angle -= 180
        elif angle < -90:
            angle += 180
        b = ' font-weight="bold"' if bold else ""
        self.out.append(
            f'<text x="{p[0]:.2f}" y="{p[1]:.2f}" font-size="{size}" '
            f'text-anchor="{anchor}" dominant-baseline="middle"{b} '
            f'transform="rotate({angle:.2f} {p[0]:.2f} {p[1]:.2f})">{s}</text>'
        )

    def arrow(self, tip, toward):
        d = (bd.Vector(*tip) - bd.Vector(*toward)).normalized()
        n = bd.Vector(-d.Y, d.X)
        base = bd.Vector(*tip) - d * 2.0
        a, b = base + n * 0.5, base - n * 0.5
        self.out.append(
            f'<path d="M{tip[0]:.3f} {tip[1]:.3f}L{a.X:.3f} {a.Y:.3f}'
            f'L{b.X:.3f} {b.Y:.3f}Z" fill="black"/>'
        )

    def dim(self, a, b, off, label):
        """Dimension between paper points a and b; its line off mm to the
        right of a->b as seen on the page (negative: to the left)."""
        a, b = bd.Vector(*a), bd.Vector(*b)
        t = (b - a).normalized()
        n = bd.Vector(-t.Y, t.X) * (1 if off >= 0 else -1)
        da, db = a + n * abs(off), b + n * abs(off)
        if abs(off) > 0.01:
            for p, q in ((a, da), (b, db)):
                self.line(xy(p + n * 1.0), xy(q + n * 1.5), w=0.13)
        self.line(xy(da), xy(db), w=0.13)
        self.arrow(xy(da), xy(db))
        self.arrow(xy(db), xy(da))
        m = (da + db) * 0.5 + n * 1.8
        self.text(xy(m), label, angle=math.degrees(math.atan2(t.Y, t.X)))

    def table(self, x, y, title, head, rows, widths):
        """Rows of text from (x, y) down, lines between them; returns the
        y under it."""
        h = 4.2
        self.text((x, y), title, 2.8, anchor="start", bold=True)
        y += 3.0
        total = sum(widths)
        for i, row in enumerate([head, *rows]):
            self.line((x, y), (x + total, y), w=0.25 if i < 2 else 0.1)
            cx = x
            for j, (cell, wd) in enumerate(zip(row, widths)):
                at = (cx + wd - 1.5, y + h / 2) if j else (cx + 1.0, y + h / 2)
                self.text(at, cell, 2.6, anchor="end" if j else "start", bold=i == 0)
                cx += wd
            y += h
        self.line((x, y), (x + total, y), w=0.25)
        return y

    def svg(self, viewbox=(0.0, 0.0, PAGE_W, PAGE_H)):
        """The sheet, or the part of it in viewbox (x, y, w, h)."""
        x, y, w, h = viewbox
        return "\n".join(
            [
                (
                    f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" '
                    f'height="{h}mm" viewBox="{x} {y} {w} {h}" '
                    'font-family="Helvetica, Arial, sans-serif">'
                ),
                f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="white"/>',
                *self.out,
                "</svg>",
            ]
        )
