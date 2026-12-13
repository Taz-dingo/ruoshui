"""Generate the editable Changzhou library study in Blender 5.2, no external assets."""
import json
import math
from pathlib import Path

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Matrix, Vector  # pyright: ignore[reportMissingImports]

OUT = Path('outputs/library').resolve()
try:
    poses = json.loads((OUT / 'poses.json').read_text())
except (OSError, ValueError) as exc:
    raise RuntimeError('Run experiments/library/fit.py from the repository root first') from exc
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'


def material(name, color):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1)
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*color, 1)
    return m


chalk = material('Ivory plaster', (.86, .84, .78))
roof = material('Roof', (.49, .5, .51))
glass = material('Glazing proxy', (.105, .16, .2))
paving = material('Plaza', (.63, .62, .57))
ground = material('Site', (.36, .39, .4))


def prism(name, outline, base, top, mat=chalk):
    n = len(outline)
    mesh = bpy.data.meshes.new(name)
    verts = [(x, y, z) for z in (base, top) for x, y in outline]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n+j, n+i))
    mesh.from_pydata(verts, [], faces)
    if mesh.validate():
        raise ValueError(name)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    bevel = obj.modifiers.new('Soft edges', 'BEVEL')
    bevel.width = .045
    bevel.segments = 2
    return obj


def box(name, x, y, w, d, z, h, mat=chalk):
    return prism(name, [(x, y), (x+w, y), (x+w, y+d), (x, y+d)], z, z+h, mat)


def wing(name, x, y, w, d, floors, height, bays):
    box(name, x, y, w, d, 0, height)
    box(name + ' roof', x+.26, y+.26, w-.52, d-.52, height, .06, roof)
    for side in (y-.12, y+d):
        for floor in range(floors):
            for bay in range(bays):
                width = (w-1.2)/bays
                box(name + ' window', x+.9+bay*width, side, width-.6, .12,
                    .95+floor*height/floors, 1.85, glass)


def round_end(name, x, y, radius, height):
    pts = [(x+radius*math.cos(i*math.pi/24), y+radius*math.sin(i*math.pi/24)) for i in range(48)]
    prism(name, pts, 0, height)


# Dimensions rounded from the height-corrected DJI_0330 trace (fit.plan).
wing('South reading rooms', -40.8, -19.3, 43.4, 12.7, 5, 20, 9)
wing('North stacks', -18.8, 3, 21.2, 8.9, 6, 24, 4)
wing('North east', 2.4, 3, 21.1, 9.7, 4, 16, 4)
wing('East pavilion', 23.5, -7, 12.5, 16.8, 2, 9, 3)
round_end('East corner', 35.8, -5.5, 1.65, 9.15)
round_end('Stacks corner', -18.8, 10.6, 1.25, 24.12)
prism('West return', [(-56,-10.5),(-40.8,-16),(-40.8,-6.6),(-51,-1)], 0, 16)
box('West stair', -41.5, -19.7, 3.7, 5, 0, 21)
round_end('West stair nose', -39.65, -19.7, 1.85, 21.1)
box('Core', -3.1, -10.9, 7.8, 16.6, 0, 28)
box('Core roof', -2.8, -10.6, 7.2, 16, 28, .06, roof)
box('Tower', 4.5, -10.94, 3.1, 3.78, 0, 28.06)
round_end('Tower nose', 7.6, -9.05, 1.9, 28.12)
for i in range(6):
    box('Stair glazing', 2.5, -11.02, 1.65, .14, 6.5+i*3.45, 2.95, glass)
    box('Stair transom', 3.26, -11.06, .1, .16, 6.5+i*3.45, 2.95)
box('Link', -13, -6.6, 2.4, 9.6, 0, 16)
prism('Lobby', [(2,-19),(28,-6),(23,4),(2,4)], 0, 6)
prism('Atrium skylight', [(4.8,-12),(14,-12),(22,-7),(22,2),(4.8,2)], 6, 6.25, glass)
for i in range(1, 10):
    box('Skylight mullion', 5+1.7*i, -10 if i < 7 else -7, .09, 12 if i < 7 else 9, 6.25, .08)
prism('Entrance', [(2,-23),(29,-7),(29,-4),(2,-18)], 0, 5)
prism('Entry fascia', [(2,-23.2),(29,-7.2),(29,-6.8),(2,-22.8)], 4.5, 5.1)
prism('Canopy', [(9,-21),(17,-16.25),(15,-13),(7,-17.75)], 3.4, 3.8)
for i in range(5):
    x = 9.4 + i*1.42
    y = -23 + (x-2)*16/27 - .15
    prism('Entry doors', [(x,y),(x+1.3,y+.77),(x+1.3,y+1),(x,y+.23)], .1, 3.35, glass)
for i in range(3):
    prism('Tread', [(6+i*.15,-24+i*.45),(18+i*.15,-16.89+i*.45),(17,-14),(5,-21.11)], .04, .16+i*.12)
box('Site', -250, -250, 500, 500, -.4, .35, ground)
prism('Forecourt', [(0,-29),(25,-29),(34,-22),(34,0),(0,0)], -.05, .04, paving)
box('East walk', 39, -110, 14, 220, -.05, .06, paving)
box('Cross walk', -120, -43, 200, 12, -.05, .075, paving)
round_end('Tree island', 45, -37, 6, .35)
box('Adjacent hall', -45, 24, 34, 22, 0, 11, paving)
prism('Annex', [(-54,0),(-36,-2),(-36,15),(-47,15),(-54,11)], 0, 10, paving)

scene.render.engine = 'CYCLES'
scene.cycles.samples = 5
scene.cycles.max_bounces = 3
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1000, 750
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new('Daylight')
scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.72, .79, .9, 1)
bpy.ops.object.light_add(type='SUN')
sun = bpy.context.object
sun.rotation_euler = (.55, -.55, .15)
sun.data.energy = 2.6
sun.data.angle = .14
cameras = []
for name in ('south', 'north', 'entry'):
    data = bpy.data.cameras.new(name)
    camera = bpy.data.objects.new(name, data)
    scene.collection.objects.link(camera)
    data.lens = 694 * data.sensor_width / 1000
    if name in poses:
        camera.location = poses[name]['location']
        camera.rotation_euler = Matrix(poses[name]['rotation']).to_euler()
    else:
        camera.location = (43, -68, 13)
        camera.rotation_euler = (Vector((0, -5, 12)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
        data.lens = 30
    cameras.append(camera)
scene.camera = cameras[-1]
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces.active.region_3d.view_perspective = 'CAMERA'
        area.spaces.active.shading.color_type = 'MATERIAL'
        area.spaces.active.overlay.show_overlays = False
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'library.blend'))
for camera in cameras:
    scene.camera = camera
    scene.render.filepath = str(OUT / (camera.name + '.png'))
    bpy.ops.render.render(write_still=True)
