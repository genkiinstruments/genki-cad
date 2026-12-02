# Short Blender clip of the hand-shaped motor jig in use, to judge how it
# might look and feel before printing: the tilted jig on its stand, a
# stylised clay hand resting a fingertip on each rotor, and the rotors
# stepping back and forth the way the haptic detents would move them.
#
# Scene from motor_hand_jig.export_render_scene(). Run:
#   Blender -b -P motor_hand_jig_video.py -- <scene dir> <out dir>
# KATLA-style overrides: HAND_FRAMES=1 renders one still for a quick look.

import json
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

scene_dir, out_dir = (Path(p) for p in sys.argv[sys.argv.index("--") + 1 :][:2])
out_dir.mkdir(parents=True, exist_ok=True)
data = json.loads((scene_dir / "scene.json").read_text())
MM = 0.001

FPS = 24
FRAMES = int(os.environ.get("HAND_FRAMES", "240"))
FINGER_R = 8.5 * MM

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def material(name, color, roughness=0.5, metallic=0.0, subsurface=0.0):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if subsurface:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.4, 0.25)
        bsdf.inputs["Subsurface Scale"].default_value = 0.004
    return mat


MATERIALS = {
    "plate": material("pla_plate", (0.75, 0.74, 0.7), 0.6),
    "stand": material("pla_stand", (0.06, 0.06, 0.065), 0.55),
    "boards": material("pcb_blue", (0.02, 0.05, 0.25), 0.4),
    "encoders": material("pcb_green", (0.02, 0.15, 0.05), 0.4),
    "brass": material("brass", (0.8, 0.6, 0.25), 0.3, 1.0),
    "stators": material("stator", (0.1, 0.1, 0.11), 0.35, 1.0),
    "rotor": material("rotor", (0.03, 0.03, 0.035), 0.3, 0.8),
    "skin": material("clay_skin", (0.78, 0.55, 0.45), 0.55, subsurface=0.3),
}


def import_stl(name):
    bpy.ops.wm.stl_import(filepath=str(scene_dir / f"{name}.stl"), global_scale=MM)
    obj = bpy.context.selected_objects[0]
    obj.name = name
    bpy.context.view_layer.objects.active = obj
    # The importer puts the mm-to-m factor on the object; bake it in
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(30))
    return obj


for name in ("plate", "stand", "boards", "encoders", "brass", "stators"):
    import_stl(name).data.materials.append(MATERIALS[name])

# Rotors: one mesh, placed on a pivot per motor so each turns about its axis
rotor_mesh = import_stl("rotor")
rotor_mesh.data.materials.append(MATERIALS["rotor"])
rotors = []
for i, m in enumerate(data["motors"]):
    pivot = bpy.data.objects.new(f"pivot_{m['name']}", None)
    scene.collection.objects.link(pivot)
    mat = Matrix(m["matrix"])
    mat.translation = mat.translation * MM
    pivot.matrix_world = mat
    rotor = rotor_mesh if i == 0 else rotor_mesh.copy()
    if i:
        scene.collection.objects.link(rotor)
    rotor.name = f"rotor_{m['name']}"
    rotor.parent = pivot
    rotor.matrix_parent_inverse = Matrix.Identity(4)
    rotor.location = (0, 0, 0)
    rotors.append(rotor)

# Haptic detents: each rotor clicks a few 15 degree steps one way and back,
# fingers out of step with each other
STEP, HOLD, MOVE = math.radians(15), 10, 3
for i, rotor in enumerate(rotors):
    angle, frame, direction = 0.0, 1 + i * 7, 1
    rotor.rotation_euler = (0, 0, 0)
    rotor.keyframe_insert("rotation_euler", index=2, frame=1)
    step = 0
    while frame < FRAMES:
        rotor.rotation_euler[2] = angle
        rotor.keyframe_insert("rotation_euler", index=2, frame=frame + HOLD)
        angle += direction * STEP
        rotor.rotation_euler[2] = angle
        rotor.keyframe_insert("rotation_euler", index=2, frame=frame + HOLD + MOVE)
        frame += HOLD + MOVE
        step += 1
        if step % (3 + i % 2) == 0:
            direction = -direction

# Stylised clay hand: a flattened palm and a rounded tube from the knuckles
# to each fingertip, the tip resting on its rotor
up = Vector(data["up"]).normalized()
# The palm hovers about 20 mm over the plate, not at the exported height
palm = Vector(data["palm"]) * MM - up * 0.025
hand = bpy.data.objects.new("hand", None)
scene.collection.objects.link(hand)

bpy.ops.mesh.primitive_uv_sphere_add(
    radius=1, location=palm, segments=48, ring_count=24
)
palm_obj = bpy.context.active_object
palm_obj.scale = (0.038, 0.042, 0.013)
palm_obj.rotation_euler = up.to_track_quat("Z", "Y").to_euler()
bpy.ops.object.shade_smooth()
palm_obj.data.materials.append(MATERIALS["skin"])
palm_obj.parent = hand

for m in data["motors"]:
    tip = Vector(m["top"]) * MM + up * FINGER_R
    towards_palm = (palm - tip).normalized()
    is_thumb = m["name"] == "THUMB"
    knuckle = palm + (tip - palm).normalized() * (0.03 if is_thumb else 0.036)
    # The finger arches up between knuckle and tip
    mid = (tip + knuckle) / 2 + up * (0.006 if is_thumb else 0.011)
    curve = bpy.data.curves.new(f"finger_{m['name']}", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = FINGER_R * (1.15 if is_thumb else 1.0)
    curve.bevel_resolution = 8
    curve.use_fill_caps = True
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(2)
    for bp, co in zip(
        spline.bezier_points, (tip + towards_palm * FINGER_R, mid, knuckle)
    ):
        bp.co = co
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    finger = bpy.data.objects.new(f"finger_{m['name']}", curve)
    scene.collection.objects.link(finger)
    finger.data.materials.append(MATERIALS["skin"])
    finger.parent = hand
    # Round fingertip resting on the rotor
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=curve.bevel_depth, location=tip, segments=32, ring_count=16
    )
    tip_obj = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    tip_obj.data.materials.append(MATERIALS["skin"])
    tip_obj.parent = hand

# The hand breathes a little, pressing down and lifting
for frame, dz in ((1, 0.0), (FRAMES // 2, -0.0008), (FRAMES, 0.0)):
    hand.location = up * dz
    hand.keyframe_insert("location", frame=frame)

# Floor and studio light
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
bpy.context.active_object.data.materials.append(
    material("floor", (0.42, 0.42, 0.43), 0.7)
)
world = bpy.data.worlds.new("studio")
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.6, 0.62, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.15
scene.world = world
centre = Vector((0, 0.02, 0.03))


def area_light(name, location, power, size):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.active_object
    light.name = name
    light.data.energy = power
    light.data.size = size
    light.rotation_euler = (
        (centre - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    )


area_light("key", (-0.5, -0.6, 0.7), 60, 0.8)
area_light("fill", (0.7, -0.4, 0.35), 18, 1.0)
area_light("rim", (0.1, 0.6, 0.5), 35, 0.6)

# Camera on a slow orbit from the user's side
orbit = bpy.data.objects.new("orbit", None)
scene.collection.objects.link(orbit)
orbit.location = centre
bpy.ops.object.camera_add(location=centre + Vector((0, -0.34, 0.2)))
camera = bpy.context.active_object
camera.data.lens = 42
camera.parent = orbit
track = camera.constraints.new("TRACK_TO")
target = bpy.data.objects.new("target", None)
scene.collection.objects.link(target)
target.location = centre
track.target = target
track.track_axis = "TRACK_NEGATIVE_Z"
track.up_axis = "UP_Y"
scene.camera = camera
for frame, angle in ((1, -35), (FRAMES, 35)):
    orbit.rotation_euler = (0, 0, math.radians(angle))
    orbit.keyframe_insert("rotation_euler", index=2, frame=frame)

scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 32
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 1, FRAMES
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = float(os.environ.get("HAND_EXPOSURE", "-1.5"))
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(out_dir / "frame_")
bpy.ops.render.render(animation=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out_dir / "motor_hand_jig.blend"))
