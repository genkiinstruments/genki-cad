# Studio render of Katla with its lava side panels, for judging how the
# stones look on the enclosure.
#
# Meshes come from katla_stone_jig.export_render_meshes(). Run:
#   Blender -b -P katla_render_blender.py -- <mesh dir> <out dir>

import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector

mesh_dir, out_dir = (Path(p) for p in sys.argv[sys.argv.index("--") + 1 :][:2])
out_dir.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def node_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    return (
        mat,
        mat.node_tree.nodes,
        mat.node_tree.links,
        mat.node_tree.nodes["Principled BSDF"],
    )


def powder_coat(name, shade):
    """Fine-textured matte black powder coat."""
    mat, nodes, links, bsdf = node_material(name)
    bsdf.inputs["Base Color"].default_value = (shade, shade, shade * 1.05, 1)
    bsdf.inputs["Roughness"].default_value = 0.55
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4000.0
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.05
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def lava():
    """Dark porous basalt: mottled grey-brown, pitted with small pores."""
    mat, nodes, links, bsdf = node_material("lava")
    coords = nodes.new("ShaderNodeTexCoord")
    mottle = nodes.new("ShaderNodeTexNoise")
    mottle.inputs["Scale"].default_value = 60.0
    mottle.inputs["Detail"].default_value = 8.0
    pores = nodes.new("ShaderNodeTexVoronoi")
    pores.inputs["Scale"].default_value = 260.0
    # 1 inside a pore, 0 on the stone around it
    pore_mask = nodes.new("ShaderNodeValToRGB")
    pore_mask.color_ramp.elements[0].position = 0.2
    pore_mask.color_ramp.elements[0].color = (1, 1, 1, 1)
    pore_mask.color_ramp.elements[1].position = 0.32
    pore_mask.color_ramp.elements[1].color = (0, 0, 0, 1)
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 1500.0
    for tex in (mottle, pores, grain):
        links.new(coords.outputs["Object"], tex.inputs["Vector"])
    links.new(pores.outputs["Distance"], pore_mask.inputs["Fac"])

    tone = nodes.new("ShaderNodeValToRGB")
    tone.color_ramp.elements[0].color = (0.07, 0.064, 0.058, 1)
    tone.color_ramp.elements[1].color = (0.2, 0.185, 0.17, 1)
    links.new(mottle.outputs["Fac"], tone.inputs["Fac"])
    # The Mix node has float, vector and colour sockets under the same
    # names; pick the colour ones by identifier
    darken = nodes.new("ShaderNodeMix")
    darken.data_type = "RGBA"
    socket = {s.identifier: s for s in (*darken.inputs, *darken.outputs)}
    links.new(pore_mask.outputs["Color"], socket["Factor_Float"])
    links.new(tone.outputs["Color"], socket["A_Color"])
    socket["B_Color"].default_value = (0.012, 0.011, 0.01, 1)
    links.new(socket["Result_Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.92

    # Pores sink in, the grain roughens the rest
    height = nodes.new("ShaderNodeMath")
    height.operation = "SUBTRACT"
    links.new(grain.outputs["Fac"], height.inputs[0])
    links.new(pore_mask.outputs["Color"], height.inputs[1])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.6
    bump.inputs["Distance"].default_value = 0.0008
    links.new(height.outputs["Value"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def steel():
    mat, _, _, bsdf = node_material("steel")
    bsdf.inputs["Base Color"].default_value = (0.75, 0.75, 0.77, 1)
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.28
    return mat


materials = {
    "back": powder_coat("powder_back", 0.018),
    "front": powder_coat("powder_front", 0.022),
    "stone": lava(),
    "screw": steel(),
}

lowest = math.inf
for stl in sorted(mesh_dir.glob("*.stl")):
    bpy.ops.wm.stl_import(filepath=str(stl), global_scale=0.001)
    obj = bpy.context.selected_objects[0]
    obj.name = stl.stem
    obj.data.materials.append(materials[stl.stem.split("_")[0]])
    bpy.context.view_layer.objects.active = obj
    # The importer puts the mm-to-m factor on the object; bake it into the
    # mesh so procedural textures work in metres
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(30))
    lowest = min(lowest, min((obj.matrix_world @ v.co).z for v in obj.data.vertices))

# Floor, a seamless light grey studio sweep
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, lowest))
floor = bpy.context.active_object
fmat, _, _, fbsdf = node_material("floor")
fbsdf.inputs["Base Color"].default_value = (0.4, 0.4, 0.41, 1)
fbsdf.inputs["Roughness"].default_value = 0.7
floor.data.materials.append(fmat)

world = bpy.data.worlds.new("studio")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.6, 0.62, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.08
scene.world = world


def area_light(name, location, power, size):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.active_object
    light.name = name
    light.data.energy = power
    light.data.size = size
    light.rotation_euler = (
        (Vector((0, -0.07, 0.07)) - Vector(location))
        .to_track_quat("-Z", "Y")
        .to_euler()
    )


area_light("key", (-0.7, -0.6, 0.8), 60, 0.8)
area_light("fill", (0.8, -0.5, 0.4), 12, 1.0)
area_light("rim", (0.1, 0.7, 0.6), 25, 0.6)

bpy.ops.object.empty_add(location=(0, -0.07, 0.06))
target = bpy.context.active_object
bpy.ops.object.camera_add()
camera = bpy.context.active_object
camera.data.lens = 60
track = camera.constraints.new("TRACK_TO")
track.target = target
track.track_axis = "TRACK_NEGATIVE_Z"
track.up_axis = "UP_Y"
scene.camera = camera

scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL"
prefs.get_devices()
for device in prefs.devices:
    device.use = True
scene.cycles.device = "GPU"
scene.cycles.samples = int(os.environ.get("KATLA_SAMPLES", "256"))
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 2400, 1500
scene.render.resolution_percentage = int(os.environ.get("KATLA_SCALE", "100"))
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = float(os.environ.get("KATLA_EXPOSURE", "-1.5"))

# Three-quarter from front left, a low look along the left stone, and the
# left stone's front-bottom corner up close
views = {
    "three_quarter": ((-0.62, -0.78, 0.42), (0, -0.07, 0.06), 60),
    "side": ((-0.75, -0.22, 0.16), (-0.22, -0.07, 0.07), 50),
    "corner": ((-0.36, -0.30, 0.09), (-0.225, -0.135, 0.02), 85),
}
only = os.environ.get("KATLA_VIEWS")
for name, (location, look_at, lens) in views.items():
    if only and name not in only.split(","):
        continue
    camera.location = location
    target.location = look_at
    camera.data.lens = lens
    scene.render.filepath = str(out_dir / f"katla_render_{name}.png")
    bpy.ops.render.render(write_still=True)

bpy.ops.wm.save_as_mainfile(filepath=str(out_dir / "katla_render.blend"))
