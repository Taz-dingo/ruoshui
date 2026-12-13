"""Blender 5.2: build a standalone, local-only sparse survey with camera plates."""
import json
import sys
from pathlib import Path

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Matrix  # pyright: ignore[reportMissingImports]

run = Path(sys.argv[sys.argv.index('--')+1]).resolve()
try:
    survey = json.loads((run/'cameras.json').read_text())
except (OSError, ValueError) as exc:
    raise RuntimeError('Run check_sfm.py first') from exc
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.render.resolution_x = 1280
scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
for name, pose in survey['poses'].items():
    data = bpy.data.cameras.new(name)
    data.lens = survey['focal_px']*data.sensor_width/1280
    data.display_size = 2
    data.show_background_images = True
    bg = data.background_images.new()
    bg.image = bpy.data.images.load(str(run/'plates'/name))
    bg.alpha = .85
    obj = bpy.data.objects.new(name, data)
    obj.location = pose['center']
    obj.rotation_euler = Matrix(pose['rotation']).to_euler()
    scene.collection.objects.link(obj)
scene.camera = scene.objects['101_0834.jpg']
mesh = bpy.data.meshes.new('Tracks')
with (run/'local.xyz').open() as stream:
    mesh.from_pydata([tuple(map(float, row.split())) for row in stream], [], [])
cloud = bpy.data.objects.new('Sparse tracks · edit mode', mesh)
scene.collection.objects.link(cloud)
bpy.context.view_layer.objects.active = cloud
cloud.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        view = area.spaces.active
        view.region_3d.view_perspective = 'CAMERA'
        view.overlay.show_floor = False
        view.overlay.show_extras = False
        view.overlay.show_axis_x = False
        view.overlay.show_axis_y = False
bpy.ops.wm.save_as_mainfile(filepath=str(run/'survey.blend'), relative_remap=True)
