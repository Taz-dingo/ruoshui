"""Reopen the saved mother scene and verify the selected hard joins in world space."""
import hashlib
import json
from pathlib import Path

import bpy  # pyright: ignore[reportMissingImports]
from bpy_extras.object_utils import world_to_camera_view  # pyright: ignore[reportMissingImports]
from mathutils import Vector  # pyright: ignore[reportMissingImports]

out = Path('outputs/campus/integrated').resolve()
base = out.parent/'houde-detail/campus-southeast-candidate.blend'
terrace = out.parent/'terrace-study/square-2023.blend'
scene = bpy.context.scene
path = Path(bpy.data.filepath).resolve()
if path not in (out/'campus.blend',out/'campus-12.blend'):
    raise ValueError('Expected integrated campus revision')
try:
    report = json.loads((out/'integration.json').read_text())
    sports = json.loads((out/'campus-12.json').read_text()) if path.stem=='campus-12' else None
except (OSError,ValueError) as exc:
    raise RuntimeError('Missing build manifest') from exc


def require(valid,label):
    if not valid:
        raise ValueError(label)


def bounds(name):
    obj = scene.objects[name]
    points = [obj.matrix_world@Vector(v) for v in obj.bound_box]
    return [[fn(p[i] for p in points) for i in range(3)] for fn in (min,max)]


def check_join(left,right,axis):
    end = bounds(left)[1][axis]
    start = bounds(right)[0][axis]
    require(abs(end-start)<.002,(left,right,end,start))


def signature(coll):
    # Check actual editable geometry and placement, not just counts.
    # Unlinked comparison collections have no evaluated matrix_world in Blender.
    require(all(o.parent is None and not o.constraints for o in coll.all_objects),'Expected direct transforms')
    return sorted((o.type,tuple(round(x,4) for row in o.matrix_basis for x in row),
                   tuple(tuple(round(x,4) for x in v.co) for v in o.data.vertices) if o.type=='MESH' else ())
                  for o in coll.all_objects)


for name,count in report['retained'].items():
    coll = scene.collection.children[name]
    require(len(coll.all_objects)==count,name)
    with bpy.data.libraries.load(str(base),link=False) as (_,dst):
        dst.collections = [name]
    original = dst.collections[0]
    require(signature(coll)==signature(original),name+' geometry changed')

require(sum(o.type=='LIGHT' for o in scene.objects)==1,'Duplicate lights')
require(len([o for o in scene.objects if o.name.startswith('Flagpole')])==1,'Flagpole count')
require(not any(o.name.startswith(('西踏砖','旗杆','升旗台','Ground','982362780-',
                                  'Yingcai wing','Yingcai rooftop','Low block','Black roof'))
                for o in scene.objects),'Duplicate proxies')
require(all(name not in scene.objects for name in report['removed']), 'Removed object survived')
require(len([o for o in scene.objects if o.get('osm_way') and '栋 ·' in o.name])==12,'Dormitory count')
require(not any(i.filepath for i in bpy.data.images if i.source=='FILE'),'Unexpected external images')
require(not any(o.library for o in scene.objects),'Linked source objects')
for name in ('Dais','Flagpole','Plaza paving'):
    lo,hi = bounds(name)
    require(max(abs((lo[i]+hi[i])*.5-v) for i,v in enumerate((150,-42)))<.002,name)
for left,right in [('Plaza paving','East lawn path'),('East lawn path','Opening'),('Opening','Avenue')]:
    check_join(left,right,0)
for arm in ('982362784-3','982362805-0'):
    check_join(arm,'Avenue',1)
check_join('Avenue','982362784-2',1)
require(bounds('Opening')[0][1]>bounds('工程训练中心 · small')[1][1],'Forecourt under workshop')
require(bounds('英才楼 · 北翼')[1][0]<bounds('工程训练中心 · 西连体')[0][0],'Wings intersect')
require(bounds('英才楼 · 西端塔体')[1][2]<bounds('英才楼 · 通信塔轮廓（估）')[0][2],'Mast base')
for label in ('Campus aerial','Plaza and Yingcai','Plaza approach'):
    p = world_to_camera_view(scene,scene.objects[label],Vector((150,-42,1.7)))
    require(p.z>0 and .02<p.x<.98 and .02<p.y<.98,label+' outside framing')
if sports:
    require(len(scene.objects)==sports['objects'],'Campus object count')
    require(all(n not in scene.objects for n in sports['removed']),'Sports proxy still present')
    group = scene.collection.children[sports['added']]
    require(len(group.objects)==668,'Sports object count')
    for prefix,count in [('篮球场 · ',10),('排球比赛面',6),('网球场 · ',3),('泳池水面',1)]:
        require(sum(o.name.startswith(prefix) for o in group.objects)==count,prefix)
    require(sum(o.get('历史别名')=='一教' for o in scene.objects)==8,'Teaching group alias')
    require(scene.collection.children['厚德楼 · 立面精修候选']['历史别名']=='二教','Houde alias')
    for label in ('一食堂','二食堂'):
        require(any(o.get('历史别名')==label for o in scene.objects),label)
    report['sports'] = sports
    report['collections'] = {c.name:len(c.objects) for c in scene.collection.children}
report['source_sha256'] = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (base,terrace)}
report['verified'] = 'Reopened; original southeast meshes and transforms, selected joins, anchors and framing checked.'
target = out/('verification-12.json' if sports else 'verification.json')
target.write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(report['verified'],len(scene.objects),'objects')
