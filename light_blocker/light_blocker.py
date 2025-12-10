from ocp_vscode import show_all
import build123d as bd


# Light blocker dimensions (rectangular outer)
OUTER_SIZE = 3.75  # mm (square outer dimension)
HEIGHT = 10.5  # mm (0.5mm longer to compress between enclosure and PCB)

# Dual light blocker dimensions
DUAL_LENGTH = 7.0  # mm (slightly under 2 * OUTER_SIZE to avoid hitting buttons)
DUAL_WIDTH = 3.75  # mm (same as single)
HOLE_SPACING = 4.0  # mm (center-to-center between light guides)

# Inner hole dimensions
HOLE_DIAMETER_LIGHTGUIDE = 1.8  # mm (exact fit for 1.8mm light guide)
HOLE_DIAMETER_LED = 3.0  # mm (clears 2mm x 2mm LED diagonal of 2.83mm)
FLARE_HEIGHT = 2.5  # mm (height of flared section at bottom for LED)


def build_light_blocker():
    """Build a light blocker with tight hole that flares at bottom for LED."""
    with bd.BuildPart() as part:
        # Main body - rectangular
        with bd.BuildSketch():
            bd.Rectangle(OUTER_SIZE, OUTER_SIZE)
        bd.extrude(amount=HEIGHT)

        # Tight hole for light guide (from flare height to top)
        with bd.Locations([(0, 0, FLARE_HEIGHT)]):
            bd.Cylinder(
                radius=HOLE_DIAMETER_LIGHTGUIDE / 2,
                height=HEIGHT - FLARE_HEIGHT,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                mode=bd.Mode.SUBTRACT
            )

        # Flared cone at bottom for LED clearance
        bd.Cone(
            bottom_radius=HOLE_DIAMETER_LED / 2,
            top_radius=HOLE_DIAMETER_LIGHTGUIDE / 2,
            height=FLARE_HEIGHT,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            mode=bd.Mode.SUBTRACT
        )

    return part


def build_dual_light_blocker():
    """Build a dual light blocker for two light guides."""
    with bd.BuildPart() as part:
        # Main body - rectangular
        with bd.BuildSketch():
            bd.Rectangle(DUAL_LENGTH, DUAL_WIDTH)
        bd.extrude(amount=HEIGHT)

        # Two holes spaced HOLE_SPACING apart
        hole_positions = [(-HOLE_SPACING / 2, 0), (HOLE_SPACING / 2, 0)]

        for x, y in hole_positions:
            # Tight hole for light guide (from flare height to top)
            with bd.Locations([(x, y, FLARE_HEIGHT)]):
                bd.Cylinder(
                    radius=HOLE_DIAMETER_LIGHTGUIDE / 2,
                    height=HEIGHT - FLARE_HEIGHT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    mode=bd.Mode.SUBTRACT
                )

            # Flared cone at bottom for LED clearance
            with bd.Locations([(x, y, 0)]):
                bd.Cone(
                    bottom_radius=HOLE_DIAMETER_LED / 2,
                    top_radius=HOLE_DIAMETER_LIGHTGUIDE / 2,
                    height=FLARE_HEIGHT,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    mode=bd.Mode.SUBTRACT
                )

    return part


def run():
    """Preview the light blocker."""
    part = build_dual_light_blocker()
    show_all()


def export():
    """Export the light blockers for 3D printing."""
    # Single light blocker
    part = build_light_blocker()
    assert part.part is not None
    filename = f"light_blocker_{OUTER_SIZE}x{OUTER_SIZE}_h{HEIGHT}"
    bd.export_step(part.part, f"{filename}.step")
    bd.export_stl(part.part, f"{filename}.stl")
    print(f"Exported: {filename}.step, {filename}.stl")

    # Dual light blocker
    dual_part = build_dual_light_blocker()
    assert dual_part.part is not None
    dual_filename = f"light_blocker_dual_{DUAL_LENGTH}x{DUAL_WIDTH}_h{HEIGHT}"
    bd.export_step(dual_part.part, f"{dual_filename}.step")
    bd.export_stl(dual_part.part, f"{dual_filename}.stl")
    print(f"Exported: {dual_filename}.step, {dual_filename}.stl")


if __name__ == "__main__":
    export()
