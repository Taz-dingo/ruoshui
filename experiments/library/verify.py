"""Reopen v04 and verify the saved decks and Blender camera projection, not image accuracy."""
import csv
import json
from pathlib import Path

import bpy  # pyright: ignore[reportMissingImports]
from bpy_extras.object_utils import world_to_camera_view  # pyright: ignore[reportMissingImports]
from mathutils import Matrix, Vector  # pyright: ignore[reportMissingImports]

scene = bpy.context.scene
out = Path(bpy.data.filepath).parent
try:
    survey = json.loads((out.parent/'cameras.json').read_text())
    decks = json.loads((out/'decks.json').read_text())
except (OSError, ValueError) as exc:
    raise RuntimeError('Open the v04 library.blend in its original folder') from exc
with (out.parent/'roofs.csv').open() as stream:
    targets = {r['roof']: float(r['median_m']) for r in csv.DictReader(stream)}
for key, name in [('south','South reading rooms'), ('north','North stacks'),
                  ('north_east','North east'), ('east','East pavilion'), ('core','Core')]:
    deck = scene.objects[name+' roof']
    height = max((deck.matrix_world @ v.co).z for v in deck.data.vertices)
    if abs(height-targets[key]) > .001:
        raise ValueError(f'Roof elevation mismatch: {key}')

worst = 0
for name, pose in survey['poses'].items():
    camera = scene.objects[name]
    center = Vector(pose['center'])
    inverse = Matrix(pose['rotation']).transposed()
    for corners in decks.values():
        for point in corners:
            world = Vector(point)
            xyz = inverse @ (world-center)
            ref = Vector((640,480)) - xyz.xy * (survey['focal_px']/xyz.z)
            uv = world_to_camera_view(scene,camera,world)
            actual = Vector((1280*uv.x,960*uv.y))
            worst = max(worst, (actual-ref).length)
if not survey['poses'] or not decks or worst > .05:
    raise ValueError(f'Projection check failed: {worst} px')
print('Verified five roof elevations and',len(survey['poses']),'cameras; max projection discrepancy (px)',worst)
