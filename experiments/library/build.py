"""Generate the editable Changzhou library study in Blender 5.2, no external assets."""
import json
import math
import sys
from pathlib import Path

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Euler, Matrix, Vector  # pyright: ignore[reportMissingImports]

sys.path.insert(0, str(Path(__file__).resolve().parent))
from landscape import plant, surface  # noqa: E402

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
    m.diffuse_color = (*color, 1)
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*color, 1)
    return m


chalk = material('Ivory plaster', (.86, .84, .78))
roof = material('Weathered roof', (.19, .17, .16))
glass = material('Smoked glass', (.045, .083, .12))
pane = glass.node_tree.nodes['Principled BSDF']
pane.inputs['Roughness'].default_value = .085
pane.inputs['Metallic'].default_value = .52
pane.inputs['Coat Weight'].default_value = .45
metal = material('Anodised mullions', (.24, .25, .26))
trim = material('Flashing', (.39, .38, .36))
paving = material('Plaza', (.63, .62, .57))
ground = material('Summer ground', (.12, .16, .065))
road = material('Asphalt', (.13,.13,.13))
surface(chalk, (.62,.64,.63), (.86,.86,.84), 1.3)
surface(ground, (.025,.045,.012), (.22,.27,.085), .7)
surface(road, (.04,.04,.043), (.19,.18,.17), .45)
surface(paving, (.15,.14,.13), (.52,.48,.42), .55, slabs=(1.1,.65))
surface(roof, (.04,.035,.034), (.24,.21,.19), .42, slabs=(.65,.65))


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
    bevel.width = min(.035, (top-base)*.15)
    bevel.segments = 2
    return obj


def box(name, x, y, w, d, z, h, mat=chalk):
    return prism(name, [(x, y), (x+w, y), (x+w, y+d), (x, y+d)], z, z+h, mat)


def wing(name, x, y, w, d, floors, height, bays):
    # A recessed backing volume and separate spandrels leave actual window reveals.
    pitch = height / floors
    width = (w-1.2)/bays
    box(name, x, y+.45, w, d-.9, 0, height-.5)
    box(name + ' roof', x+.2, y+.45, w-.4, d-.9, height-.51, .08, roof)
    for end in (x, x+w-.2):
        box(name + ' return', end, y+.45, .2, d-.9, height-.5, .5)
    for side, sign in ((y, 1), (y+d, -1)):
        def strip(label, start, span, inset, depth, z, h, mat=chalk, *, side=side, sign=sign):
            edge = side + sign*inset - (depth if sign < 0 else 0)
            box(name + ' ' + label, start, edge, span, depth, z, h, mat)

        strip('plinth', x, w, 0, .45, 0, 1.16)
        for floor in range(floors):
            sill = 1.16 + floor*pitch
            head = sill+1.68
            strip('band', x, w, 0, .45, head, min(pitch-1.68, height-head))
            for bay in range(bays):
                start = x+1.2+bay*width
                span = width-1.2
                strip('pier', start-1.2, 1.2, 0, .45, sill, 1.68)
                strip('window', start, span, .28, .08, sill, 1.68, glass)
                strip('sill', start, span, -.07, .48, sill, .085, trim)
                strip('transom', start, span, .19, .1, sill+1.21, .055, metal)
                for k in range(1, 4):
                    strip('mullion', start+span*k/4-.03, .06, .18, .12, sill, 1.68, metal)
            strip('end', x+w-1.2, 1.2, 0, .45, sill, 1.68)


def round_end(name, x, y, radius, height):
    pts = [(x+radius*math.cos(i*math.pi/24), y+radius*math.sin(i*math.pi/24)) for i in range(48)]
    prism(name, pts, 0, height)


# Dimensions rounded from the height-corrected DJI_0330 trace (fit.plan).
wing('South reading rooms', -40.8, -19.3, 43.4, 12.7, 5, 20, 8)
for row in range(4):
    for col in range(22):
        x = -39 + 1.86*col
        y = -18 + row*3.32
        if x > -4 and y > -11:
            continue
        box('Roof pedestal', x, y, .55, .49, 19.57, .27, trim)
        box('Pedestal cap', x-.04, y-.04, .63, .57, 19.84, .07)
wing('North stacks', -18.8, 3, 21.2, 8.9, 6, 24, 4)
wing('North east', 2.4, 3, 21.1, 9.7, 4, 16, 4)
wing('East pavilion', 23.5, -7, 12.5, 16.8, 2, 9, 3)
round_end('East corner', 35.8, -5.5, 1.65, 9.15)
round_end('Stacks corner', -18.8, 10.6, 1.25, 24.12)
west = [(-56,-10.5),(-40.8,-16),(-40.8,-6.6),(-51,-1)]
prism('West return', west, 0, 16)
prism('West rooftop', [(-48+.95*(x+48), -8+.95*(y+8)) for x,y in west], 16, 16.08, roof)
box('West stair', -41.5, -19.7, 3.7, 5, 0, 21)
round_end('West stair nose', -39.65, -19.7, 1.85, 21.1)
box('Core', -3.1, -10.9, 7.8, 16.6, 0, 28)
box('Core roof', -2.8, -10.6, 7.2, 16, 28, .06, roof)
for x in (-3.1, 4.45):
    box('Core parapet', x, -10.9, .25, 16.6, 28, .47)
for y in (-10.9, 5.45):
    box('Core parapet', -2.85, y, 7.3, .25, 28, .47)
for x in (-1.5, 1.4):
    box('Roof conduit', x, -8, .18, 12, 28.24, .15, trim)
    for y in (-7,-4,-1,2):
        box('Conduit bracket', x-.11, y, .4, .32, 28.06, .18, roof)
for x in (6,11,16,21):
    for y in (5,10):
        box('Vent curb', x, y, .86, .86, 15.57, .2, trim)
        box('Vent hood', x-.06, y-.06, .98, .98, 15.77, .12, metal)
box('Tower', 4.5, -10.94, 3.1, 3.78, 0, 28.06)
round_end('Tower nose', 7.6, -9.05, 1.9, 28.12)
for i in range(6):
    for y in (-5.5, -1.4):
        box('Core east window', 4.68, y, .07, 3.4, 7+i*3.45, 1.75, glass)
        box('Core east mullion', 4.74, y+1.67, .06, .06, 7+i*3.45, 1.75, metal)
for i in range(3):
    box('Pavilion east window', 35.97, -3.8+i*4.45, .1, 3.7, 5.1, 1.65, glass)
box('Pavilion shade', 36, -4, 1.4, 13.2, 3.5, .22, trim)
box('Link', -13, -6.6, 2.4, 9.6, 0, 16)
prism('Lobby', [(2,-19),(28,-6),(23,4),(2,4)], 0, 6)
prism('Atrium skylight', [(4.8,-12),(14,-12),(22,-7),(22,2),(4.8,2)], 6, 6.25, glass)
for i in range(1, 18):
    x = 4.8+i*.95
    low = -12+max(0, x-14)*5/8
    box('Skylight grid', x, low, .055, 2-low, 6.25, .08, metal)
for i in range(1, 14):
    y = -12+i
    box('Skylight crossbar', 4.8, y, min(17.2, 9.2+(12+y)*1.6), .055, 6.25, .07, metal)


# The entry runs diagonally across the forecourt. Distances along and into its face.
def entry(name, u, v, w, d, z, h, mat=chalk):
    def point(s, t):
        return (4+.8*s-.6*t, -25+.6*s+.8*t)
    outline = [point(u,v), point(u+w,v), point(u+w,v+d), point(u,v+d)]
    return prism(name, outline, z, z+h, mat)


entry('Entrance', 0, 0, 30, 5.6, 0, 5.85)
entry('Entrance roof', .24, .24, 29.52, 5.1, 5.85, .08, roof)
entry('Entry fascia', 0, -.08, 30, .32, 5.6, .6)
entry('Vestibule', 1, -2, 10, 2, 0, 3.65)
entry('Canopy', .75, -2.6, 10.5, 2.8, 3.65, .28)
for i in range(6):
    entry('Entry doors', 1.8+i*1.42, -2.07, 1.32, .12, .55, 2.9, glass)
    entry('Door rail', 1.8+i*1.42, -2.11, 1.32, .06, 2.95, .06, metal)
for i in range(4):
    entry('Tread', -.5, -4.6+i*.42, 13, 2.65-i*.42, .04, .14+i*.14, paving)
# DJI_0834 resolves the three characters, not the original calligraphy.
font_path = Path('/System/Library/Fonts/Supplemental/Songti.ttc')
if font_path.is_file():
    font = bpy.data.fonts.load(str(font_path))
    for i, glyph in enumerate('图书馆'):
        u = 15.7+3.35*i
        bpy.ops.object.text_add(location=(4+.8*u+.06, -25+.6*u-.08, 3.4),
                                rotation=(math.pi/2, 0, math.atan2(.6, .8)))
        letter = bpy.context.object
        letter.name = 'Inscription ' + glyph
        letter.data.font = font
        letter.data.body = glyph
        letter.data.align_x = 'CENTER'
        letter.data.align_y = 'CENTER'
        letter.data.size = 2.3
        letter.data.extrude = .055
        letter.data.materials.append(metal)
        bpy.ops.object.convert(target='MESH')
    bpy.data.fonts.remove(font)

box('Site', -250, -250, 500, 500, -.4, .35, ground)
prism('Forecourt', [(0,-29),(25,-29),(34,-22),(34,0),(0,0)], -.05, .04, paving)
box('East walk', 39, -110, 14, 220, -.05, .06, road)
box('Cross walk', -120, -43, 200, 12, -.05, .075, road)
prism('Forecourt apron', [(-1,-31),(39,-31),(39,-4),(34,-4),(34,-22),(25,-29),(0,-29)], -.05, .035, road)
box('East approach', 36.1, -4, 2.9, 26, -.05, .07, road)
box('West path', -61, -31, 5, 55, -.05, .07, road)
for y in (-43.2, -31):
    for x in (-118, 53):
        box('Kerb', x, y, 118 if x < 0 else 26, .2, -.05, .2, trim)
round_end('Tree island', 45, -37, 5, .35)
plant(material)
box('Adjacent hall', -45, 24, 34, 22, 0, 11)
blue = material('Blue metal roof', (.15,.43,.61))
box('Hall roof', -45.5, 23.5, 35, 23, 11, .22, blue)
for x in range(-45,-10):
    box('Standing seam', x, 23.5, .065, 23, 11.22, .08, blue)
annex = [(-54,0),(-36,-2),(-36,15),(-47,15),(-54,11)]
prism('Annex', annex, 0, 10)
rust = material('Oxide red', (.23,.077,.046))
surface(rust, (.105,.038,.028), (.35,.155,.09), 1.6)
prism('Annex roof', annex, 10, 10.25, rust)
for x in range(-53,-36):
    box('Annex rib', x, .1, .08, min(14.8, 11+(x+54)*.55), 10.25, .07, rust)

scene.render.engine = 'CYCLES'
scene.cycles.samples = 12
scene.cycles.max_bounces = 3
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1000, 750
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new('Daylight')
world = scene.world.node_tree
sky = world.nodes.new('ShaderNodeTexSky')
sky.sky_type = 'HOSEK_WILKIE'
sky.turbidity = 3.4
sky.location = (-550, 0)
world.links.new(sky.outputs['Color'], world.nodes['Background'].inputs['Color'])
world.nodes['Background'].inputs['Strength'].default_value = 3.6
bpy.ops.object.light_add(type='SUN')
sun = bpy.context.object
sun.rotation_euler = Euler((.84, -.62, .25))
sky.sun_direction = sun.rotation_euler.to_matrix() @ Vector((0,0,1))
sun.data.energy = 3.5
sun.data.color = (1, .91, .8)
sun.data.angle = .045
cameras = []
for name in ('south', 'north', 'forecourt', 'entry'):
    data = bpy.data.cameras.new(name)
    camera = bpy.data.objects.new(name, data)
    scene.collection.objects.link(camera)
    data.lens = 694 * data.sensor_width / 1000
    if name in poses:
        camera.location = poses[name]['location']
        camera.rotation_euler = Matrix(poses[name]['rotation']).to_euler()
    elif name == 'forecourt':
        camera.location = (29, -40, 2)
        camera.rotation_euler = (Vector((12, -16, 9)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
        data.lens = 21
    else:
        camera.location = (43, -68, 13)
        camera.rotation_euler = (Vector((0, -5, 12)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
        data.lens = 30
    cameras.append(camera)
scene.camera = cameras[-1]
scene.render.filepath = str(OUT / 'entry.png')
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
