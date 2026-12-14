"""Assemble one editable campus. Start with campus-southeast-candidate.blend."""
import json
import sys
from pathlib import Path

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Vector  # pyright: ignore[reportMissingImports]

sys.path.insert(0,str(Path(__file__).resolve().parent))
from south_wings import block, build_wings

root = Path('outputs/campus').resolve()
out = root/'integrated'
source = root/'terrace-study/square-2023.blend'
scene = bpy.context.scene
expected = {'卓越楼 · 立面精修候选':1108,'厚德楼 · 立面精修候选':1419}
for label,count in expected.items():
    if len(scene.collection.children[label].all_objects)!=count:
        raise ValueError(label)
if Path(bpy.data.filepath).resolve()!=root/'houde-detail/campus-southeast-candidate.blend':
    raise ValueError('Expected the cumulative southeast source')
out.mkdir(exist_ok=True)
report = {'base':Path(bpy.data.filepath).name,'append':source.name,'retained':expected,
          'removed':[],'skipped':[],'trimmed':[],'bounds':{},'road_controls':[]}


def bounds(obj):
    pts = [obj.matrix_world @ Vector(v) for v in obj.bound_box]
    return [[round(f(p[i] for p in pts),3) for i in range(3)] for f in (min,max)]


def group(label):
    coll = bpy.data.collections.new(label)
    scene.collection.children.link(coll)
    return coll


def remove(obj):
    report['removed'].append(obj.name)
    bpy.data.objects.remove(obj,do_unlink=True)


def middle(obj):
    lo,hi = bounds(obj)
    return (Vector(lo)+Vector(hi))*.5


# Check the two proxy centres, not object origins (whitebox vertices are world-space).
anchor = middle(scene.objects['旗杆'])
dais = middle(scene.objects['升旗台'])
if (anchor.xy-dais.xy).length>.01:
    raise ValueError('Whitebox anchor disagreement')
for name in ('旗杆','升旗台','英才楼 · 982362790','工程训练中心 · 982362788'):
    report['bounds'][name] = bounds(scene.objects[name])
for i in (2,1,0):
    road = scene.objects[f'982362780-{i}']
    pts = [road.matrix_world@v.co for v in road.data.vertices[:4]]
    for p in ((pts[0]+pts[3])/2,(pts[1]+pts[2])/2):
        report['road_controls'].append([round(p.x,2),round(p.y,2),round(p.y-anchor.y,2)])

# The source terrace has partial proxy wings and a second ground. Never append them.
skip = ('Yingcai ','Tower glazing','Sun ledge','Window mullion','Low block opening',
        '工程训练中心 · ','Black roof','Ground','Air','South drive')
with bpy.data.libraries.load(str(source),link=False) as (src,dst):
    report['skipped'] = [n for n in src.objects if n.startswith(skip)]
    dst.objects = [n for n in src.objects if not n.startswith(skip)]
    dst.worlds = list(src.worlds)
imported = {obj.name:obj for obj in dst.objects if obj is not None}
if any(o.parent for o in imported.values()):
    raise ValueError('Review nested source transforms')
old = imported['Flagpole'].location.copy()
shift = Vector((anchor.x-old.x,anchor.y-old.y,0))
if (shift-Vector((3,-6,0))).length>.01:
    raise ValueError('Review terrace registration')
report['translation_m'] = list(shift)
report['road_bearing_deg_from_x'] = {'detail':0.0, 'whitebox':.47}
report['courtyard_retained'] = ['982362791','982362792']
report['old_flag_xy'] = list(old.xy)
report['new_flag_xy'] = list(anchor.xy)
report['alignment'] = 'One XY anchor only; no Z adjustment, no scale/rotation. Road controls: X, old road Y, old road Y minus avenue Y.'
report['limits'] = 'Candidate envelopes, no verified terrain or exact facade spacing. 2023 cross-year RMS 1.83 m fit / 2.17 m holdout.'

for name in ('旗杆','升旗台','若水广场 · 升旗区','东铺装','英才楼 · 982362790',
             '英才楼 · 屋顶突出部','工程训练中心 · 982362788','Sun'):
    remove(scene.objects[name])
for obj in list(scene.objects):
    if obj.name.startswith(('西踏砖','982362780-')):
        remove(obj)

# Connect north-south road proxies to the edge of the occupied footprint.
# Do not leave thin coplanar strips under the lawn or over a detailed street.
for name,edge,low in [('982362781-1',-70.15,False),('982362781-2',-13.875,True),
                      ('982362784-2',-36,True),('982362784-3',-48,False),('982362805-0',-48,False)]:
    obj = scene.objects[name]
    ys = [v.co.y for v in obj.data.vertices]
    midpoint = (min(ys)+max(ys))/2
    for v in obj.data.vertices:
        if (v.co.y<midpoint)==low:
            v.co.y = edge
    obj.data.update()
    report['trimmed'].append([name,edge])
# The candidate alignment grazes the retained courtyard block 792. Shift only
# the west curb clear at the south end, not the entire street or building.
curb = scene.objects['982362781-0']
for v in curb.data.vertices:
    v.co.x = max(170.45,v.co.x)
curb.data.update()
report['trimmed'].append([curb.name,'west edge x >= 170.45'])

plaza = group('06 · 若水广场')
avenue = group('07 · 若水路东段')
planting = group('08 · 行道树与草坪')
views = group('09 · 摄影机与日照')
wing = group('10 · 英才楼')
training = group('11 · 工程训练中心')
anchor_obj = bpy.data.objects.new('局部锚点 · 仅 XY 配准',None)
plaza.objects.link(anchor_obj)
anchor_obj.location = shift
scene.world = dst.worlds[0]
# Share the one campus board, lowering its drawing surface to match the local turf.
board = scene.objects['Site extent · not cadastral']
board.location.z -= .03
board_mat = bpy.data.materials.new('Drawing datum · campus')
board_mat.diffuse_color = (.235,.291,.206,1)
board_mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = board_mat.diffuse_color
board.data.materials[0] = board_mat


def tree_conflict(obj):
    # Only trim conflicting contextual plant instances; keep every shared source mesh.
    x,y,_ = obj.location+shift
    clearance = 1.2 if obj.name.startswith(('Hedge','Lower screen')) else 3.5
    for left,right,bottom,top in [(55,170,-183,-102),(178,244,-144,-65),(336,436,-100,-60),
                    (376,440,-178,-138),(45,315,30,140)]:
        if left-clearance<x<right+clearance and bottom-clearance<y<top+clearance:
            return True
    return (abs(x-323)<4 or abs(x-445)<4) and abs(y+42)<35


for name,obj in imported.items():
    if obj.type in ('CAMERA','LIGHT'):
        dest = views
    elif obj.type=='MESH' and obj.data.name.startswith('Avenue tree'):
        if tree_conflict(obj):
            report['skipped'].append(name)
            bpy.data.objects.remove(obj,do_unlink=True)
            continue
        dest = planting
    elif name.startswith(('Trimmed lawn','Joint grass','Kerb grasses')):
        dest = planting
    elif name.startswith(('Avenue','Opening','Kerb','Lamp ','Pole','Blue base','Vertical banner',
                          'Inspection cover','Cast ridge','Paving joint','Sign ','Text')):
        dest = avenue
    else:
        dest = plaza
    dest.objects.link(obj)
    obj.parent = anchor_obj

# Butt the main asphalt against the cross-street opening, continue to the east gate.
for v in scene.objects['Avenue'].data.vertices:
    v.co.x = (197.5 if v.co.x<0 else 491.5)-331
scene.objects['Avenue'].data.update()
# The local forecourt originally crossed the training centre by nearly 4 m.
# Keep the lane clear, with the cross street skirting the grass, not crossing it.
for name,edge in [('Opening',-65.35),('East lawn path',183.5),('Lawn border',179.4)]:
    obj = scene.objects[name]
    index = 1 if name=='Opening' else 0
    local = edge-shift[index]-obj.location[index]
    for v in obj.data.vertices:
        v.co[index] = max(v.co[index],local) if index else min(v.co[index],local)
    obj.data.update()
    report['trimmed'].append([name,edge])
# Short link at the south lawn edge, not a measured route.
block(avenue,'South verge link',142,-74.1,-.04,74,7.9,.05,bpy.data.materials['Warm asphalt'])
# Cut kerbs back at the two transverse road crossings.
for obj in list(avenue.objects)+list(planting.objects):
    if obj.name.startswith('Kerb') and min(abs(obj.location.x+shift.x-x) for x in (323,445))<3.6:
        remove(obj)

scene.frame_set(49)
bpy.context.view_layer.update()
build_wings(wing,training)
bpy.context.view_layer.update()
for name in ('Flagpole','Dais','Avenue','Opening','Plaza paving','East lawn path'):
    report['bounds'][name] = bounds(scene.objects[name])
if (middle(scene.objects['Dais']).xy-anchor.xy).length>.01:
    raise ValueError('Terrace did not align')
for name,offset,target,lens in [('Plaza and Yingcai',(185,-23,1.64),(154,-50,6.8),26),
                                ('Campus aerial',(296,-896,730),(90,-8,0),40),
                                ('South precinct',(234,84,140),(157,-85,6),42)]:
    cam = bpy.data.objects.new(name,bpy.data.cameras.new(name))
    views.objects.link(cam)
    cam.location = offset
    cam.rotation_euler = (Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens = lens
    cam.data.clip_end = 4000
scene.camera = scene.objects['Campus aerial']
# Reference IDs describe groups, not one-to-one surveyed footprints.
wing['source_footprint'] = '982362790'
training['source_footprint'] = '982362788'
training['landmarks'] = 'small_far_A, small_far_B, small_near_A, large_far_A, large_near_A'
# Keep any inherited inspection views usable at campus distances.
for obj in scene.objects:
    if obj.type=='CAMERA':
        obj.data.clip_end = max(1500,obj.data.clip_end)
scene.render.resolution_x,scene.render.resolution_y = 1440,900
scene.render.resolution_percentage = 100
scene.render.filepath = str(out/'aerial.png')
scene.view_settings.exposure = .2
scene.view_settings.look = 'AgX - Base Contrast'
scene['alignment'] = report['alignment']
for coll in (wing,training):
    boxes = [bounds(obj) for obj in coll.objects]
    report['bounds'][coll.name] = [[f(b[j][i] for b in boxes) for i in range(3)] for j,f in enumerate((min,max))]
report['collections'] = {c.name:len(c.objects) for c in scene.collection.children}
(out/'integration.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'campus.blend'))
