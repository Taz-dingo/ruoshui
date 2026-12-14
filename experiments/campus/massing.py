"""Independent city-block scale Blender proof. Local OSM-derived output, not a survey."""
import json
import math
from pathlib import Path

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Vector  # pyright: ignore[reportMissingImports]

out = Path('outputs/campus/massing-227').resolve()
try:
    data = json.loads((out/'footprints.json').read_text())
except (OSError,ValueError) as exc:
    raise RuntimeError('Run massing_data.py first') from exc
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene['source'] = data['attribution']
scene['datum'] = 'Joint local metres; flat z=0 is a drawing plane, NOT measured ground'
scene['gps_rms_m'] = data['gps_rms']


def collection(label):
    group = bpy.data.collections.new(label)
    scene.collection.children.link(group)
    return group


named = collection('01 · 已核名 / 轮廓候选')
unknown = collection('02 · 未核名')
site = collection('03 · 场地示意')
accents = collection('04 · 局部标高参考')


def material(label,rgb):
    mat = bpy.data.materials.new(label)
    mat.diffuse_color = (*rgb,1)
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = mat.diffuse_color
    return mat


white = material('Plaster',(.88,.88,.85))
proxy = material('No band · placeholder',(.73,.64,.51))
roads = material('Road alignment',(.21,.24,.26))
base = material('Diagram board only',(.46,.49,.48))
field = material('Play area',(.45,.55,.51))
track = material('Track',(.62,.42,.34))
pool = material('Water',(.35,.52,.6))


def extrude(group,name,points,lower,upper,mat):
    n = len(points)
    area = sum(x*points[(i+1)%n][1]-y*points[(i+1)%n][0] for i,(x,y) in enumerate(points))
    if abs(area)<.01 or upper<=lower:
        raise ValueError(name)
    if area<0:
        points = points[::-1]
    mesh = bpy.data.meshes.new(name)
    edges = [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    mesh.from_pydata([(x,y,z) for z in (lower,upper) for x,y in points],[],
                     [tuple(reversed(range(n))),tuple(range(n,2*n)),*edges])
    if mesh.validate():
        raise ValueError(f'Invalid polygon {name}')
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name,mesh)
    group.objects.link(obj)
    if upper>1:
        mod = obj.modifiers.new('Study edge','BEVEL')
        mod.width = .12
        mod.segments = 2
    return obj


def block(name,x,y,w,d,h,mat=white,z: float=0.0):
    pts = [(x+i*w/2,y+j*d/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    return extrude(accents,name,pts,z,h,mat)


def road(way,index):
    # These are width proxies around recorded centre lines. No interpolation
    # across the gap between the east and west parts of Ruoshui Road.
    width = 11 if way['id'] in ('982362727','982362780') else 5
    for i,(x,y) in enumerate(way['xy'][:-1]):
        X,Y = way['xy'][i+1]
        dx,dy = X-x,Y-y
        scale = .5*width/math.hypot(dx,dy)
        u,v = -dy*scale,dx*scale
        pts = [(x-u,y-v),(X-u,Y-v),(X+u,Y+v),(x+u,y+v)]
        extrude(site,way['id']+f'-{i}',pts,-.02,.02+index*.0005+i*.0007,roads)


def building(w):
    key = w['id']
    label = w['label'] or '未核名'
    z = w['band']
    # Wall skirts terminate below the diagram board, not at an inferred ground plane.
    outline = w['xy']
    if key=='982362804':
        # The north projection is an oval in opposing aerial views, not a faceted polygon.
        outline = [(355.6+12.3*math.cos(i*math.pi/24),-71.8+10.9*math.sin(i*math.pi/24))
                   for i in range(48)]
    obj = extrude(named if w['label'] else unknown, label+' · '+key,outline,-3,
                  z if z else 8,white if z else proxy)
    obj['osm_way'] = key
    obj['name_status'] = 'confirmed group' if w['label'] else 'unknown'
    obj['z_evidence'] = w['source'] if z else '8 m drawing placeholder'
    obj['local_z'] = z if z else 'unknown'
    obj['band_samples'] = w['support']
    ground = w.get('ground_reference')
    obj['ground_z_IDW'] = ground if ground is not None else 'unsupported'
    if w.get('bands'):
        obj['local_z_bands'] = ', '.join(str(b['median_z_m']) for b in w['bands'])


def reference_surface():
    # Preserve unsupported holes exactly. A separate toggle avoids presenting
    # the orthographic display board as a terrain reconstruction.
    vertices,faces = [],[]
    with (out.parent/'terrain-survey/terrain-reference.obj').open() as stream:
        for line in stream:
            if line.startswith('v '):
                vertices.append(tuple(map(float,line.split()[1:])))
            elif line.startswith('f '):
                faces.append(tuple(int(i)-1 for i in line.split()[1:]))
    mesh = bpy.data.meshes.new('Supported IDW only')
    mesh.from_pydata(vertices,[],faces)
    if not faces or mesh.validate():
        raise ValueError('Invalid support mesh')
    group = collection('05 · 局部地面参考 / 无外推')
    group.objects.link(bpy.data.objects.new('IDW · supported only',mesh))
    group.hide_render = True
    group.hide_viewport = True


reference_surface()
board = block('Site extent · not cadastral',92,-7,830,405,0,base,-4)
board['usage'] = 'Hide board to inspect the optional partial IDW reference. Not terrain.'
for index,w in enumerate(data['ways']):
    if w['kind']=='building':
        building(w)
    elif w['kind']=='road':
        road(w,index)
    else:
        mat = {'track':track,'pitch':field,'swimming_pool':pool}[w['kind']]
        extrude(site,w['kind']+' · '+w['id'],w['xy'],-.01,.09,mat)

# Rounded envelopes rather than extra inferred floors. The library roof is
# too complex for a single footprint; mark the previously fitted major tiers.
block('图书馆 · 塔',-.3,-4,8.2,17,29.51,z=18.5)
block('图书馆 · 北',-10,6.7,22,9.6,25.53,z=0)
block('英才楼 · 屋顶突出部',139.8,-113,9.5,12.2,26.5,z=22.5)
block('厚德楼 · 中段',390,-87.5,38,15,24.38,z=20)
block('卓越楼 · 屋面候选区',414,-163.5,39,10,48.21,z=43.4)
block('若水广场 · 升旗区',150,-42,16,16,.11,track)
block('升旗台',150,-42,5.2,5.2,1.68)
block('旗杆',150,-42,.29,.29,20.68)
block('东铺装',165,-42,14,4,.12,track)
for i in range(59):
    for side in (-1,1):
        block('西踏砖',141.5-i*.54,-42+.37*side,.39,.66,.07)
# The aerial mosaic confirms the field and runout, not lane-level dimensions.
block('运动场 · 内场',-230,70,62,106,.11,field)

scene.render.engine = 'CYCLES'
scene.cycles.samples = 8
scene.cycles.use_denoising = True
scene.render.resolution_x,scene.render.resolution_y = 1440,900
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new('Softbox')
scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.34,.39,.47,1)
scene.view_settings.look = 'AgX - Medium High Contrast'
bpy.ops.object.light_add(type='SUN')
sun = bpy.context.object
sun.rotation_euler = (.89,-.55,-.22)
sun.data.energy = 3.2
sun.data.angle = .1
sun.data.color = (1,.94,.85)
views = []
for label,offset,scale in [('overview',(330,-985,995),962),('plan',(0,0,1200),890)]:
    cam = bpy.data.objects.new(label,bpy.data.cameras.new(label))
    scene.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    cam.data.clip_end = 3000
    cam.data.ortho_scale = scale
    cam.location = Vector((92,-7,0))+Vector(offset)
    if label!='plan':
        cam.rotation_euler = (-Vector(offset)).to_track_quat('-Z','Y').to_euler()
    views.append(cam)
scene.camera = views[0]
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space = area.spaces.active
        space.clip_end = 4000
        space.region_3d.view_perspective = 'CAMERA'
        space.shading.color_type = 'MATERIAL'
        space.overlay.show_overlays = False
scene.render.filepath = str(out/'overview.png')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'campus.blend'))
for cam in views:
    scene.camera = cam
    scene.render.filepath = str(out/(cam.name+'.png'))
    bpy.ops.render.render(write_still=True)
