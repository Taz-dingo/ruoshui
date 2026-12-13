"""Separate July plaza alignment study. Start with approach.blend, not the library."""
import json
import math
import sys
from pathlib import Path
from random import Random

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Matrix, Vector  # pyright: ignore[reportMissingImports]

run = Path(sys.argv[sys.argv.index('--')+1]).resolve()
try:
    survey = json.loads((run/'cameras.json').read_text())
except (OSError,ValueError) as exc:
    raise RuntimeError('Prepare the joint reconstruction first') from exc
scene = bpy.context.scene
if 'Exit walk' not in scene.objects or 'Square alignment' in scene.objects:
    raise ValueError('Open approach.blend')
scene.frame_set(384)
scene.animation_data_clear()
scene.view_settings.exposure = .18
rng = Random(729)
# Only the flagpole centre is tied to the joint frame. Do not infer a measured
# orientation or height for the rest of the avenue from this single anchor.
root = bpy.data.objects.new('Square alignment',None)
scene.collection.objects.link(root)
for obj in list(scene.objects):
    if obj != root:
        obj.parent = root
root.location = (3,-6,-.27)
for obj in scene.objects:
    if obj.name.startswith(('Dais','Corner parapet','Parapet cap','Stone step','Stone newel',
                            'Raking rail','Stair cheek','Stone balustrade')):
        obj.location.z = .035+(obj.location.z-.035)*.875
        obj.scale.z *= .875
    elif obj.name == 'Approach path':
        obj.location.x = 160.25
        obj.scale.x = 9.54/25.6
    elif obj.name.startswith(('Turf','Grass fringe')):
        # In 0795 the narrow path flares into a forecourt at joint x≈168.
        if obj.location.x >= 165 and abs(obj.location.y+36)<10:
            obj.hide_render = True
            obj.hide_viewport = True
    elif obj.name == 'Flagpole':
        obj.location.z -= .20625
    elif obj.name == 'Plaza paving':
        obj.scale.x = obj.scale.y = 1.06
    elif obj.name.startswith(('Lawn lamp','Lamp top','Lamp rim')):
        obj.location.y = -36+math.copysign(8.8,obj.location.y+36)

# The open apron joins the cross street. Approximate flared sides, not a surveyed curb.
apron = bpy.data.meshes.new('Apron')
apron.from_pydata([(168,-51,-.245),(184,-49,-.245),(184,-35,-.245),(168,-33,-.245)],[],[(0,1,2,3)])
apron.materials.append(bpy.data.materials['Warm asphalt'])
scene.collection.objects.link(bpy.data.objects.new('Plaza apron',apron))

# Vegetation breaks visible in 0795 and 0329. Approximate clumps, not a species survey.
trees = [m for m in bpy.data.meshes if m.name.startswith('Avenue tree')]
for dx,dy,h in [(-2,3.5,.18),(2,3.6,.14),(3.6,-1.8,.14),(8.7,-2.6,.12),
                (8.8,2.8,.16),(-1,-8.3,.27),(-3,-8.7,.23),(5,-9.2,.17)]:
    obj = bpy.data.objects.new('Plaza scrub',rng.choice(trees))
    scene.collection.objects.link(obj)
    obj.location = (150+dx,-42+dy,-.27-h*4.5)
    obj.scale = (h,h,h)
    obj.rotation_euler.z = rng.random()*math.tau

for x in range(132,181,4):
    for y in (-57,-27):
        if x<155 and y==-27:
            continue
        obj = bpy.data.objects.new('Lawn edge scrub',rng.choice(trees))
        scene.collection.objects.link(obj)
        obj.location = (x,y+rng.uniform(-3,3),-1.3)
        obj.scale = (.4,.37,rng.uniform(.24,.62))

# Camera matches the undistorted ground reference, keeping the entire frame for overlay.
pose = survey['poses']['101_0795.jpg']
cam = bpy.data.objects.new('0795',bpy.data.cameras.new('0795'))
scene.collection.objects.link(cam)
cam.data.lens = survey['focal_px']*cam.data.sensor_width/1280
cam.location = pose['center']
cam.rotation_euler = Matrix(pose['rotation']).to_euler()
cam.data.show_background_images = True
plate = cam.data.background_images.new()
plate.image = bpy.data.images.load(str(run/'plates/101_0795.jpg'))
plate.alpha = .5
near = bpy.data.objects.new('From lawn',bpy.data.cameras.new('From lawn'))
scene.collection.objects.link(near)
near.location = (172,-46,1.35)
near.rotation_euler = (Vector((150,-42,1.45))-near.location).to_track_quat('-Z','Y').to_euler()
near.data.lens = 46
scene.camera = cam
scene.render.resolution_x,scene.render.resolution_y = 1280,960
scene.render.filepath = str(run/'0795.png')
bpy.ops.wm.save_as_mainfile(filepath=str(run/'square.blend'),relative_remap=True)
for view in (cam,near):
    scene.camera = view
    scene.render.filepath = str(run/('0795.png' if view == cam else 'lawn.png'))
    bpy.ops.render.render(write_still=True)
