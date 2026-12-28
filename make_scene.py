"""Scene uji prosedural: mobil low-poly bergerak, tanpa aset luar.

Jalankan: blender --background --python make_scene.py -- scene.blend
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

FRAMES = 48
FPS = 24


def material(name, color, roughness=0.6, metallic=0.0, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def box(name, location, scale, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = obj.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    if mat:
        obj.data.materials.append(mat)
    return obj


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out_blend = os.path.abspath(argv[0]) if argv else os.path.abspath("scene.blend")

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = FRAMES
    scene.render.fps = FPS
    scene.render.resolution_x = 720
    scene.render.resolution_y = 1280
    scene.render.resolution_percentage = 100
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.use_adaptive_sampling = True
    # Scene flat/low-poly: bounce rendah cukup, jauh lebih cepat di CPU.
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 0
    scene.cycles.volume_bounces = 0
    scene.cycles.transparent_max_bounces = 2
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.blur_glossy = 2.0
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False

    world = bpy.data.worlds["World"] if "World" in bpy.data.worlds else bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.35, 0.55, 0.85, 1.0)
    bg.inputs[1].default_value = 0.7

    asphalt = material("asphalt", (0.08, 0.08, 0.09), 0.95)
    grass = material("grass", (0.12, 0.35, 0.12), 0.9)
    white = material("white", (0.95, 0.95, 0.92), 0.5)
    car_paint = material("car_paint", (0.55, 0.05, 0.05), 0.25, metallic=0.4)
    glass = material("glass", (0.05, 0.12, 0.2), 0.1, metallic=0.6)
    tire = material("tire", (0.02, 0.02, 0.02), 0.9)
    hub = material("hub", (0.7, 0.7, 0.72), 0.3, metallic=0.8)
    headlight = material("headlight", (1.0, 0.9, 0.6), 0.2,
                          emission=(1.0, 0.85, 0.5), emission_strength=2.0)
    trunk = material("trunk", (0.3, 0.18, 0.08), 0.9)
    leaf = material("leaf", (0.08, 0.4, 0.1), 0.9)
    sign_mat = material("sign", (0.05, 0.2, 0.45), 0.5)

    # Tanah + jalan
    box("ground", (0, 4, -0.06), (60, 30, 0.1), grass)
    box("road", (0, 0, 0.0), (60, 4.6, 0.08), asphalt)
    for i in range(-14, 15):
        box(f"lane_{i}", (i * 2.0, 0, 0.055), (1.1, 0.14, 0.02), white)
    box("edge_near", (0, -2.15, 0.055), (60, 0.12, 0.02), white)
    box("edge_far", (0, 2.15, 0.055), (60, 0.12, 0.02), white)

    # Gedung latar + pohon (deterministik)
    rng = random.Random(20261228)
    for i in range(14):
        x = -26 + i * 4.0 + rng.uniform(-0.8, 0.8)
        h = rng.uniform(3.0, 8.0)
        shade = rng.uniform(0.35, 0.7)
        mat = material(f"building_{i}", (shade * 0.8, shade * 0.85, shade), 0.8)
        box(f"building_{i}", (x, 10.5, h / 2), (2.6, 2.6, h), mat)
    for i in range(10):
        x = -22 + i * 4.8
        bpy.ops.mesh.primitive_cylinder_add(radius=0.09, depth=0.9, location=(x, 3.4, 0.45))
        t = bpy.context.active_object
        t.name = f"trunk_{i}"
        t.data.materials.append(trunk)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=0.65, location=(x, 3.4, 1.35))
        c = bpy.context.active_object
        c.name = f"canopy_{i}"
        c.data.materials.append(leaf)

    # Papan teks W202
    box("sign_post", (3.6, 3.0, 0.9), (0.09, 0.09, 1.8), hub)
    box("sign_board", (3.6, 3.0, 2.0), (2.4, 0.08, 0.95), sign_mat, bevel=0.03)
    bpy.ops.object.text_add(location=(3.6, 2.94, 2.0), rotation=(math.radians(90), 0, 0))
    text = bpy.context.active_object
    text.name = "text_W202"
    text.data.body = "W202"
    text.data.align_x = "CENTER"
    text.data.align_y = "CENTER"
    text.data.size = 0.62
    text.data.extrude = 0.02
    text.data.materials.append(white)

    # Mobil low-poly (parent kosong untuk animasi)
    car = bpy.data.objects.new("car_root", None)
    scene.collection.objects.link(car)

    def car_part(obj):
        obj.parent = car
        return obj

    car_part(box("car_body", (0, 0, 0.52), (2.6, 1.15, 0.55), car_paint, bevel=0.09))
    car_part(box("car_cabin", (-0.15, 0, 0.98), (1.35, 1.02, 0.48), glass, bevel=0.08))
    car_part(box("car_hood_line", (0.95, 0, 0.82), (0.7, 1.05, 0.06), car_paint, bevel=0.02))
    car_part(box("bumper_f", (1.36, 0, 0.38), (0.16, 1.18, 0.3), hub, bevel=0.04))
    car_part(box("bumper_r", (-1.36, 0, 0.38), (0.16, 1.18, 0.3), hub, bevel=0.04))
    for sy in (-0.42, 0.42):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(1.32, sy, 0.62))
        lamp = bpy.context.active_object
        lamp.name = "headlight"
        lamp.data.materials.append(headlight)
        car_part(lamp)

    wheels = []
    for wx in (-0.88, 0.88):
        for wy in (-0.58, 0.58):
            bpy.ops.mesh.primitive_cylinder_add(
                radius=0.34, depth=0.24, location=(wx, wy, 0.34),
                rotation=(math.radians(90), 0, 0))
            wheel = bpy.context.active_object
            wheel.name = "wheel"
            wheel.data.materials.append(tire)
            car_part(wheel)
            wheels.append(wheel)
            bpy.ops.mesh.primitive_cylinder_add(
                radius=0.17, depth=0.26, location=(wx, wy, 0.34),
                rotation=(math.radians(90), 0, 0))
            cap = bpy.context.active_object
            cap.name = "hubcap"
            cap.data.materials.append(hub)
            car_part(cap)
            wheels.append(cap)

    # Animasi mobil: x -4.5 -> 4.5, roda berputar
    car.location = (-4.5, -0.55, 0)
    car.keyframe_insert("location", frame=1)
    car.location = (4.5, -0.55, 0)
    car.keyframe_insert("location", frame=FRAMES)
    travel = 9.0
    spin = travel / 0.34  # radian
    for wheel in wheels:
        base = wheel.rotation_euler.y
        wheel.rotation_euler.y = base
        wheel.keyframe_insert("rotation_euler", frame=1)
        wheel.rotation_euler.y = base - spin
        wheel.keyframe_insert("rotation_euler", frame=FRAMES)

    # Matahari
    bpy.ops.object.light_add(type="SUN", location=(6, -4, 10))
    sun = bpy.context.active_object
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(35))

    # Kamera mengikuti mobil (vertikal)
    bpy.ops.object.camera_add()
    cam = bpy.context.active_object
    cam.data.lens = 42
    scene.camera = cam
    for frame, cx in ((1, -4.5), (FRAMES, 4.5)):
        cam.location = (cx * 0.72, -8.6, 2.9)
        look_at(cam, (cx, 0.4, 0.7))
        cam.keyframe_insert("location", frame=frame)
        cam.keyframe_insert("rotation_euler", frame=frame)

    # Interpolasi linear agar kecepatan konstan (API berubah di 4.4+: slotted actions)
    def all_fcurves(action):
        if hasattr(action, "fcurves"):
            yield from action.fcurves
            return
        for layer in getattr(action, "layers", []):
            for strip in layer.strips:
                channelbag = getattr(strip, "channelbag", None)
                if channelbag is not None:
                    yield from channelbag.fcurves

    for obj in [car, cam] + wheels:
        if obj.animation_data and obj.animation_data.action:
            for fcurve in all_fcurves(obj.animation_data.action):
                for kp in fcurve.keyframe_points:
                    kp.interpolation = "LINEAR"

    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    print(f"SCENE_SAVED {out_blend} frames=1-{FRAMES} fps={FPS} res=720x1280")


if __name__ == "__main__":
    main()
