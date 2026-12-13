"""Blender: open the v03 blend and generate a separate SfM-frame review model."""
import csv
import json
import sys
from pathlib import Path

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Matrix  # pyright: ignore[reportMissingImports]

run = Path(sys.argv[sys.argv.index('--')+1]).resolve()
out = run/'v04'
out.mkdir(exist_ok=True)
scene = bpy.context.scene
try:
    survey = json.loads((run/'cameras.json').read_text())
except (OSError, ValueError) as exc:
    raise RuntimeError('Run check_sfm.py first') from exc
with (run/'roofs.csv').open() as stream:
    heights = {r['roof']: float(r['median_m']) for r in csv.DictReader(stream)}
if 'South reading rooms roof' not in scene.objects or '101_0330.jpg' in scene.objects:
    raise ValueError('Open the original v03 library.blend')


def remap(source, target):
    """x0, y0, width, depth, roof deck elevation (not parapet)."""
    x, y, w, d, h = source
    X, Y, W, D, H = target
    return Matrix.Translation((X,Y,0)) @ Matrix.Diagonal((W/w,D/d,H/h,1)) @ Matrix.Translation((-x,-y,0))


# Plan envelopes traced at the individual roof elevations in the undistorted
# 0330 view and checked against accepted corners. Preserve the common ground.
south = remap((-40.8,-19.3,43.4,12.7,19.57), (-45.3,-22.5,46.8,13.9,heights['south']))
north = remap((-18.8,3,21.2,8.9,23.57), (-21,1.9,22.3,9.65,heights['north']))
ne = remap((2.4,3,21.1,9.7,15.57), (1.3,2.25,21.8,9.45,heights['north_east']))
east = remap((23.5,-7,12.5,16.8,8.57), (23.1,-8.9,12.65,17.45,heights['east']))
core = remap((-3.1,-10.9,7.8,16.6,28.06), (-4.4,-12.65,8.2,17.1,heights['core']))
west = remap((-56,-16,15.2,15,16), (-60.7,-19,15.4,16,15.6))
link = remap((-13,-6.6,2.4,9.6,16), (-15.5,-8.6,2.5,10.5,18.4))
lobby = remap((2,-19,26,23,6.25), (1.5,-23,26.5,25.5,8.2))
entry = Matrix.Translation((1,-2,0)) @ Matrix.Diagonal((1,1,1.31,1))
steps = Matrix.Translation((1,-2,0))
groups = [
    (south, ('South reading rooms','Roof pedestal','Pedestal cap','West stair')),
    (north, ('North stacks','Stacks corner')), (ne, ('North east','Vent ')),
    (east, ('East pavilion','East corner','Pavilion ')),
    (core, ('Core','Tower','Roof conduit','Conduit bracket')),
    (west, ('West return','West rooftop')), (link, ('Link',)),
    (lobby, ('Lobby','Atrium','Skylight')),
    (entry, ('Entrance','Entry fascia','Inscription')),
    (steps, ('Vestibule','Canopy','Entry doors','Door rail','Tread')),
]

# The south face is rebuilt separately; the upper row is level but the
# intermediate windows step down in groups (101_0833). Keep the rear wall.
for obj in list(scene.objects):
    if (obj.name.startswith('South reading rooms ')
            and not obj.name.startswith('South reading rooms roof')
            and max(v.co.y for v in obj.data.vertices) <= -18.84):
        bpy.data.objects.remove(obj, do_unlink=True)
        continue
    for transform, prefixes in groups:
        if obj.name.startswith(prefixes):
            obj.matrix_world = transform @ obj.matrix_world
            break


def panel(name, x, z, width, height, mat='Ivory plaster', inset=0., depth=.52):
    mesh = bpy.data.meshes.new(name)
    pts = [(x,-22.5+inset,z), (x+width,-22.5+inset,z),
           (x+width,-22.5+inset+depth,z), (x,-22.5+inset+depth,z)]
    mesh.from_pydata(pts+[(a,b,c+height) for a,b,c in pts], [],
                     [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    obj = bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(bpy.data.materials[mat])
    edge = obj.modifiers.new('Reveal bevel','BEVEL')
    edge.width = .015
    edge.segments = 2


def facade():
    top = heights['south'] * 20 / 19.57
    last = -45.3
    for bay in range(8):
        x = -41.55 + 5.45*bay
        panel('Reading pier',last,0,x-last,top)
        last = x+4.04
        sills = [1.1,4.65,8.2,11.75,15.3]
        if bay in (1,2,3):
            sills = [2.88,6.43,9.98,15.3]
        elif bay in (4,5):
            sills = [2.88,6.43,11.75,15.3]
        base = 0
        for z in sills:
            panel('Reading band',x,base,4.04,z-base)
            panel('Reading glass',x,z,4.04,1.55,'Smoked glass',.24,.08)
            panel('Reading sill',x,z,4.04,.075,'Flashing',-.06,.48)
            panel('Reading transom',x,z+1.18,4.04,.055,'Anodised mullions',.18,.08)
            for k in range(1,4):
                panel('Reading mullion',x+k*1.01-.03,z,.06,1.55,'Anodised mullions',.17,.09)
            base = z+1.55
        panel('Reading parapet',x,base,4.04,top-base)
    panel('Reading end',last,0,1.5-last,top)


facade()
for name, pose in survey['poses'].items():
    data = bpy.data.cameras.new(name)
    data.lens = survey['focal_px'] * data.sensor_width / 1280
    data.display_size = 1
    camera = bpy.data.objects.new(name, data)
    camera.location = pose['center']
    camera.rotation_euler = Matrix(pose['rotation']).to_euler()
    scene.collection.objects.link(camera)
for name in ('north','south'):
    bpy.data.objects.remove(scene.objects[name], do_unlink=True)
scene.render.resolution_x, scene.render.resolution_y = 1280,960
scene.render.filepath = str(out/'entry.png')
scene.camera = scene.objects['entry']
bpy.context.view_layer.update()
# Export actual deck outlines (including object transforms) for the photo check.
outlines = {}
for name in ('South reading rooms roof','North stacks roof','North east roof',
             'East pavilion roof','Core roof','Entrance roof','Atrium skylight'):
    obj = scene.objects[name]
    vertices = list(obj.data.vertices)
    outlines[name] = [list(obj.matrix_world @ v.co) for v in vertices[len(vertices)//2:]]
(out/'decks.json').write_text(json.dumps(outlines))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'library.blend'))
for name in ('101_0330','101_0834','102_0279','102_0007','102_0566','entry','forecourt'):
    scene.camera = scene.objects[name if name in ('entry','forecourt') else name+'.jpg']
    scene.render.filepath = str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
