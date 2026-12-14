"""Advance the verified integrated scene using only the independent sports collection."""
import hashlib
import json
from pathlib import Path

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Vector  # pyright: ignore[reportMissingImports]

root = Path('outputs/campus').resolve()
folder = root/'integrated'
source = folder/'campus.blend'
asset = root/'sports-detail/sports-collection.blend'
target = folder/'campus-12.blend'
scene = bpy.context.scene
if Path(bpy.data.filepath).resolve()!=source or target.exists():
    raise ValueError('Use the verified campus.blend and a fresh revision target')
try:
    manifest = json.loads((asset.parent/'replacement.json').read_text())
    baseline = json.loads((folder/'verification.json').read_text())
except (OSError,ValueError) as exc:
    raise RuntimeError('Missing integration inputs') from exc


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def append():
    expected = {'track · 982362737','运动场 · 内场','swimming_pool · 982362746','未核名 · 982362738'}
    expected.update(f'pitch · {key}' for key in (*range(982362733,982362736),*range(982362740,982362746)))
    if set(manifest['replace_objects'])!=expected or not all(n in scene.objects for n in expected):
        raise ValueError('Unexpected proxy list or changed campus')
    for name,count in baseline['collections'].items():
        if len(scene.collection.children[name].objects)!=count:
            raise ValueError(f'Unexpected source collection: {name}')
    label = manifest['collection']
    if label in bpy.data.collections or label!='12 · 西北运动区':
        raise ValueError(label)
    with bpy.data.libraries.load(str(asset),link=False) as (src,dst):
        if label not in src.collections:
            raise ValueError('Missing sports collection')
        dst.collections = [label]
    group = bpy.data.collections[label]
    if len(group.objects)!=manifest['objects'] or len(group.objects)!=668:
        raise ValueError('Unexpected sports asset revision')
    scene.collection.children.link(group)
    # The previous sports export embeds copies of the avenue trees. Only reuse
    # the existing datablock after comparing vertices, topology and material IDs.
    cache = {}
    reused = 0
    for obj in group.objects:
        if not obj.name.startswith('运动区外围树带'):
            continue
        mesh = obj.data
        if mesh not in cache:
            original = bpy.data.meshes.get(mesh.name.split('.')[0])
            if original is None or original==mesh:
                raise ValueError(mesh.name)
            def signature(m):
                return (tuple(tuple(v.co) for v in m.vertices),
                        tuple((tuple(p.vertices),p.material_index) for p in m.polygons))
            if signature(mesh)!=signature(original):
                raise ValueError('Tree source changed: '+mesh.name)
            cache[mesh] = original
        obj.data = cache[mesh]
        reused += 1
    for name in expected:
        bpy.data.objects.remove(scene.objects[name],do_unlink=True)
    return reused


def aliases():
    # Historic names are search metadata; do not rename numerical IDs or claim
    # a correspondence between the drawn letter labels and individual footprints.
    for obj in scene.objects:
        if obj.name.startswith('为学楼 · '):
            obj['历史别名'] = '一教'
            obj['楼组分区（未定位到单体）'] = 'A/B/C/D'
        elif obj.name.startswith('河苑餐厅 · '):
            obj['历史别名'] = '一食堂'
        elif obj.name.startswith('海苑餐厅 · '):
            obj['历史别名'] = '二食堂'
    scene.collection.children['厚德楼 · 立面精修候选']['历史别名'] = '二教'
    scene.collection.children['10 · 英才楼']['楼组分区（未定位到单体）'] = 'A/B'


before = len(scene.objects)
base_hash = digest(source)
reused = append()
aliases()
cam = bpy.data.objects.new('Northwest context',bpy.data.cameras.new('Northwest context'))
scene.collection.children['09 · 摄影机与日照'].objects.link(cam)
cam.location = (-355,-105,258)
cam.rotation_euler = (Vector((-176,63,0))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens = 35
scene.camera = scene.objects['Campus aerial']
scene.render.filepath = str(folder/'campus-12-aerial.png')
bpy.context.view_layer.update()
if len(scene.objects)!=before-13+668+1 or digest(source)!=base_hash:
    raise ValueError('Unexpected object delta or source changed during append')
report = {'base_sha256':base_hash,'asset_sha256':digest(asset),'base_count':before,'objects':len(scene.objects),
          'removed':manifest['replace_objects'],'added':manifest['collection'],'tree_mesh_reuses':reused,
          'limits':manifest['limits']}
bpy.ops.wm.save_as_mainfile(filepath=str(target))
(folder/'campus-12.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(report)
