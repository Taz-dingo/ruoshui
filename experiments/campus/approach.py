"""Open avenue.blend. Build a separate continuous canopy-to-square camera study."""
import math
import sys
from pathlib import Path
from random import Random

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Vector  # pyright: ignore[reportMissingImports]

scene = bpy.context.scene
if 'Under the canopy' not in scene.objects or 'Exit walk' in scene.objects:
    raise ValueError('Start with avenue.blend')
out = Path(bpy.data.filepath).parent/'approach'
out.mkdir(exist_ok=True)
rng = Random(5854)
axis = scene.objects['Flagpole'].location.y


def pavement():
    # Horizontal pavers in world coordinates, so joints continue across adjacent meshes.
    tree = bpy.data.materials['Rose pavers'].node_tree
    shader = tree.nodes['Principled BSDF']
    pos = next(n for n in tree.nodes if n.type == 'NEW_GEOMETRY')
    uv = tree.nodes.new('ShaderNodeTexBrick')
    uv.location = (-405,420)
    uv.offset = 0
    uv.inputs['Scale'].default_value = 1
    uv.inputs['Brick Width'].default_value = .4
    uv.inputs['Row Height'].default_value = .4
    uv.inputs['Mortar Size'].default_value = .005
    uv.inputs['Mortar Smooth'].default_value = .4
    uv.inputs['Color2'].default_value = (.27,.116,.095,1)
    uv.inputs['Mortar'].default_value = (.084,.067,.059,1)
    tree.links.new(pos.outputs['Position'],uv.inputs['Vector'])
    tree.links.new(shader.inputs['Base Color'].links[0].from_socket,uv.inputs['Color1'])
    tree.links.new(uv.outputs['Color'],shader.inputs['Base Color'])
    bump = next(n for n in tree.nodes if n.type == 'BUMP')
    bump.invert = True
    tree.links.new(uv.outputs['Fac'],bump.inputs['Height'])


def lawn():
    # At eye level the lawn is mostly blades seen edge-on, not shiny flat soil.
    for name in ('Verge','Rose pavers','Warm asphalt'):
        shader = bpy.data.materials[name].node_tree.nodes['Principled BSDF']
        shader.inputs['Specular IOR Level'].default_value = .08
    swatches = []
    for color in ((.058,.104,.012,1),(.13,.175,.025,1),(.18,.22,.048,1)):
        mat = bpy.data.materials.new('July grass')
        mat.diffuse_color = color
        shader = mat.node_tree.nodes['Principled BSDF']
        shader.inputs['Base Color'].default_value = color
        shader.inputs['Specular IOR Level'].default_value = .02
        swatches.append(mat)
    blades = Random(271)
    tiles = []
    for _ in range(4):
        verts,faces,tones = [],[],[]
        for _ in range(4800):
            x,y = blades.uniform(-1,1),blades.uniform(-1,1)
            a = blades.random()*math.tau
            dx,dy = .012*math.cos(a),.012*math.sin(a)
            n = len(verts)
            verts.extend([(x+dx,y+dy,0),(x-dx,y-dy,0),(x-2*dy,y+2*dx,blades.uniform(.048,.135))])
            faces.append((n,n+1,n+2))
            tones.append(blades.randrange(3))
        mesh = bpy.data.meshes.new('Mown turf')
        mesh.from_pydata(verts,[],faces)
        for mat in swatches:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',tones)
        tiles.append(mesh)
    for x in range(131,181,2):
        for y in range(-27,28,2):
            if abs(y) < 2 or (abs(x-147) <= 8 and abs(y) < 8):
                continue
            obj = bpy.data.objects.new('Turf',blades.choice(tiles))
            obj.location = (x,axis+y,-.035)
            obj.rotation_euler.z = blades.randrange(4)*math.pi/2
            obj.scale.z = blades.uniform(.75,1.32)
            scene.collection.objects.link(obj)


def planting():
    trees = [mesh for mesh in bpy.data.meshes if mesh.name.startswith('Avenue tree')]
    for sign in (-1,1):
        for x in range(102,186,8):
            obj = bpy.data.objects.new('Lawn perimeter',rng.choice(trees))
            obj.location = (x,axis+sign*rng.uniform(29,37),0)
            obj.scale = (1.32,1.21,rng.uniform(1.07,1.64))
            obj.rotation_euler.z = rng.random()*math.tau
            scene.collection.objects.link(obj)
    # Use low tussocks to break the very straight lawn boundary.
    patches = [mesh for mesh in bpy.data.meshes if mesh.name.startswith('Groundcover')]
    for sign in (-1,1):
        for i in range(48):
            obj = bpy.data.objects.new('Grass fringe',rng.choice(patches))
            obj.location = (155.25+i*.52,axis+sign*2.12,-.04)
            obj.scale = (.29,.26,rng.uniform(.23,.52))
            scene.collection.objects.link(obj)


def terrace():
    for obj in list(scene.objects):
        if obj.name.startswith(('Stone step','Stone newel','Raking rail','Corner parapet','Parapet cap')):
            edge = obj.modifiers.new('Stone arris','BEVEL')
            edge.width = .018
            edge.segments = 2
        if obj.name.startswith('Lamp top'):
            for height in (.635,.83):
                rim = obj.copy()
                rim.name = 'Lamp rim'
                rim.data = obj.data.copy()
                rim.data.materials[0] = bpy.data.materials['Pole metal']
                rim.location.z = height
                rim.scale = (1.08,1.08,.14)
                scene.collection.objects.link(rim)
    # Flanking stone panels between newels; the original sketch left open air.
    for i in range(4):
        for side in (-1,1):
            verts = []
            for y in (-.08,.08):
                for x,z in [(2.6,0),(4.68,0),(4.68,.69),(2.6,2.21)]:
                    verts.append((x,side*1.12+y,z))
            mesh = bpy.data.meshes.new('Ramp panel')
            mesh.from_pydata(verts,[],[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)])
            mesh.materials.append(bpy.data.materials['Platform granite'])
            obj = bpy.data.objects.new('Stone balustrade',mesh)
            obj.location = (147,axis,.035)
            obj.rotation_euler.z = i*math.pi/2
            scene.collection.objects.link(obj)


pavement()
lawn()
planting()
terrace()
cam = bpy.data.objects.new('Exit walk',bpy.data.cameras.new('Exit walk'))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.lens = 39
scene.render.fps = 24
scene.frame_start, scene.frame_end = 1, 384
scene.render.use_persistent_data = True
scene.render.filepath = str(out/'walk-')
# Sample the motion at every source frame, avoiding bezier ease at either end.
for frame in range(1,scene.frame_end+1):
    t = (frame-1)/scene.render.fps
    stride = t*math.tau*.89
    cam.location = (230-1.5*t,axis+.045*math.sin(stride),1.62+.019*math.sin(2*stride))
    cam.rotation_euler = Vector((-1,0,.045+.107*(t/16)**2)).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert('location',frame=frame)
    cam.keyframe_insert('rotation_euler',frame=frame)
for frame,ev in [(1,1.5),(96,1.06),(192,.65),(288,.31),(384,.2)]:
    scene.view_settings.exposure = ev
    scene.view_settings.keyframe_insert('exposure', frame=frame)
scene.frame_set(1)
if '--scout' not in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'approach.blend'))
else:
    scene.cycles.samples = 5
    scene.render.resolution_percentage = 45
for frame in (1,128,256,384):
    scene.frame_set(frame)
    scene.render.filepath = str(out/f'view-{frame}.png')
    bpy.ops.render.render(write_still=True)
