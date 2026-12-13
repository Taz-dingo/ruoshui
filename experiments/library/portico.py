"""Blender 5.2: ground-level entry study from v04. No photo textures."""
from pathlib import Path

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Vector  # pyright: ignore[reportMissingImports]

scene = bpy.context.scene
out = Path(bpy.data.filepath).parent.parent/'v05'
if 'Vestibule' not in scene.objects or '101_0832.jpg' not in scene.objects:
    raise ValueError('Open the calibrated v04 library.blend')
out.mkdir(exist_ok=True)
for obj in list(scene.objects):
    if obj.name.startswith(('Vestibule','Canopy','Entry doors','Door rail','Tread','Entry fascia')) or obj.name == 'Entrance':
        bpy.data.objects.remove(obj, do_unlink=True)
    elif obj.name.startswith('Inscription'):
        obj.location.z = 5.88
        obj.scale.y *= .68

# Along the oblique facade, v is positive into the hall. Local metres.
wall = 'Ivory plaster'
metal = 'Anodised mullions'
glass = 'Smoked glass'
stone = 'Plaza'


def point(u,v,z):
    return Vector((5+.8*u-.6*v, -27+.6*u+.8*v, z))


def slab(name, outline, z, h, mat):
    n = len(outline)
    mesh = bpy.data.meshes.new(name)
    verts = [point(x,y,t) for t in (z,z+h) for x,y in outline]
    sides = [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    mesh.from_pydata(verts, [], [tuple(reversed(range(n))),tuple(range(n,2*n)),*sides])
    if mesh.validate():
        raise ValueError(name)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(bpy.data.materials[mat])
    edge = obj.modifiers.new('Edge relief','BEVEL')
    edge.width = min(.025,h*.18)
    edge.segments = 2


def part(name,u,v,z,w,d,h,mat=wall):
    slab(name, [(u,v),(u+w,v),(u+w,v+d),(u,v+d)],z,h,mat)


# The sign is on the projecting upper band. DJI_0832 shows four slots at left.
part('Sign wall',0,0,3.65,30,5.6,4.02)
part('Left return',0,.1,0,12,5.5,3.65)
part('Right return',26.5,.1,0,3.5,5.5,3.65)
part('Lobby backing',12,1.6,0,14.5,4,3.65)
for u in (1.2,2.7,4.2,7.0):
    part('Slot',u,-.045,4.85,.73,.065,.44,glass)
for z in (3.68,7.63):
    part('Edge channel',0,-.045,z,30,.07,.055,metal)
for i in range(1,20):
    part('Tile course',0,-.009,3.68+i*.195,30,.012,.009,'Flashing')

# The recessed glazed entrance is visible in the 2023 ground photo, but
# the 2025 aerial overhang hides the exact door divisions.
part('Glass lobby',12,1.43,.5,14.5,.14,3.15,glass)
for i in range(13):
    part('Door stile',12+i*1.2,1.34,.5,.072,.12,3.15,metal)
for z in (.54,2.94,3.47):
    part('Door rail',12,1.32,z,14.5,.14,.08,metal)
for u in (16.7,16.96,21.5,21.76):
    part('Pull',u,1.21,1.32,.048,.125,.71,'Flashing')

# Four barred windows and a dark, framed roof panel, not a second door.
part('Low wing',-2.4,-4,0,13.5,5.7,3.67)
part('Low deck',-2.35,-3.98,3.67,13.4,5.5,.09,'Weathered roof')
part('Panel surround',5,-3.71,3.76,5.1,.92,2.13)
part('Dark panel',5.12,-3.75,3.84,4.86,.07,1.94,glass)
for u in (-.85,2.15,5.15,8.15):
    part('Grille window',u,-4.06,1.21,1.7,.09,1.38,glass)
    for i in range(10):
        part('Grille bar',u+.07+i*.17,-4.12,1.21,.028,.06,1.38,metal)
    part('Grille rail',u,-4.13,1.87,1.7,.06,.045,metal)

# Clipped stair corners follow the fan-shaped forecourt in DJI_0832.
for i in range(3):
    v = -5.7+i*.38
    slab('Landing',[(12,v),(24,v),(29,v+2.1),(29,1.65),(11.1,1.65),(11.1,v+.8)],
         .04,.16*(i+1),stone)
for u in (5,7,9,11):
    part('Rail post',u,-4.94,.04,.055,.055,.81+(u-5)*.08,metal)
rail = bpy.data.curves.new('Ramp handrail','CURVE')
rail.dimensions = '3D'
rail.bevel_depth = .035
line = rail.splines.new('POLY')
line.points.add(1)
for i,u in enumerate((5,11)):
    line.points[i].co = (*point(u,-4.91,.85+(u-5)*.08),1)
scene.collection.objects.link(bpy.data.objects.new('Handrail',rail))
rail.materials.append(bpy.data.materials[metal])
# Ramp rises along the low wing to meet the landing.
mesh = bpy.data.meshes.new('Ramp')
corners = [(5,-5),(11.2,-5),(11.2,-4),(5,-4)]
verts = [point(u,v,-.05) for u,v in corners] + [point(u,v,.06+(u-5)*.075) for u,v in corners]
mesh.from_pydata(verts,[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
ramp = bpy.data.objects.new('Ramp', mesh)
scene.collection.objects.link(ramp)
mesh.materials.append(bpy.data.materials[stone])
ramp.modifiers.new('Ramp edge','BEVEL').width = .012

# Editorial path, not a recovered 2023 camera. Keep the calibrated cameras intact.
walk = bpy.data.objects.new('Approach',bpy.data.cameras.new('Approach'))
scene.collection.objects.link(walk)
walk.data.lens = 24
scene.frame_start, scene.frame_end = 1, 288
scene.render.fps = 24
for frame,u,v,aim,z in [(1,0,-19,14,5),(96,9,-17,18,5),(192,18,-11,19,4),(288,19,-6.5,19,2.4)]:
    walk.location = point(u,v,1.65)
    walk.rotation_euler = (point(aim,0,z)-walk.location).to_track_quat('-Z','Y').to_euler()
    walk.keyframe_insert('location', frame=frame)
    walk.keyframe_insert('rotation_euler', frame=frame)
scene.frame_set(96)
scene.camera = walk
scene.render.filepath = str(out/'walk-')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'library.blend'))
for frame in (1,96,192,288):
    scene.frame_set(frame)
    scene.render.filepath = str(out/f'walk-{frame}.png')
    bpy.ops.render.render(write_still=True)
for name in ('forecourt','101_0832.jpg'):
    scene.camera = scene.objects[name]
    scene.render.filepath = str(out/(name.split('.')[0]+'.png'))
    bpy.ops.render.render(write_still=True)
