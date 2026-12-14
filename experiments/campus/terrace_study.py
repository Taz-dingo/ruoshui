"""Local 2023 plaza study. No external photography is loaded into the Blender file."""
import math
from pathlib import Path
from random import Random

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Vector  # pyright: ignore[reportMissingImports]

scene = bpy.context.scene
if 'East lawn path' not in scene.objects or 'Square oblique' in scene.objects:
    raise ValueError('Open maintained.blend')
output = Path('outputs/campus/terrace-study').resolve()
output.mkdir(parents=True,exist_ok=True)
center = scene.objects['Flagpole'].location.copy()
center.z = 0
stone = bpy.data.materials['Platform granite']
metal = bpy.data.materials['Pole metal']


def part(name, x, y, z, w, d, h, mat=stone):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(i*w/2,j*d/2,k*h) for k in (0,1) for i,j in
                      ((-1,-1),(1,-1),(1,1),(-1,1))],[],
                     [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    obj.location = center+Vector((x,y,z))
    bevel = obj.modifiers.new('Cut stone','BEVEL')
    bevel.width = min(.012,min(w,d,h)/5)
    bevel.segments = 2
    return obj


def railing():
    # In the oblique photograph the sloping stone sides are solid, with an
    # open rail above, not a triangular gap or a full-height solid parapet.
    for obj in list(scene.objects):
        if obj.name.startswith(('Stone balustrade','Stair cheek','Corner parapet','Parapet cap')):
            bpy.data.objects.remove(obj,do_unlink=True)
    for quadrant in range(4):
        turn = quadrant*math.pi/2
        for sign in (-1,1):
            def local(name,x,y,z,w,d,h,turn=turn,sign=sign):
                obj = part(name,0,0,z,w,d,h)
                obj.rotation_euler.z = turn
                obj.location.x += x*math.cos(turn)-sign*y*math.sin(turn)
                obj.location.y += x*math.sin(turn)+sign*y*math.cos(turn)
                return obj

            local('Deck string course',2.61,1.85,1.35,.19,1.53,.16)
            local('Stone panel',2.49,1.84,1.68,.17,1.28,.49)
            local('Stone lintel',2.49,1.84,2.30,.2,1.39,.135)
            # The corner post is shared between adjacent rails.
            if sign == 1:
                local('Corner pier',2.49,2.49,1.68,.245,.245,1.02)
                local('Pier coping',2.49,2.49,2.69,.265,.265,.065)
            for i in range(9):
                # Follow the nine existing treads up to the projecting stone cap.
                local('Step cheek',2.72+.24*i,1.12,.035,.241,.19,1.99-.169*i)
            rail = local('Cheek coping',3.67,1.12,1.30,2.51,.203,.1)
            rail.rotation_euler.y = math.atan(.76/1.04)
    part('Flag socket',0,0,1.69,.74,.74,.49)
    part('Socket coping',0,0,2.18,.79,.79,.1)


def west_path():
    # The stepping stones are set flush into the sward, with grass in both joints.
    rng = Random(2018)
    blades = [m for m in bpy.data.meshes if m.name.startswith('Mown turf')]
    for i in range(18):
        obj = bpy.data.objects.new('Joint grass',rng.choice(blades))
        scene.collection.objects.link(obj)
        obj.location = center+Vector((-9-2*i,0,-.035))
        obj.scale = (1,.71,.61)
    for slab in scene.objects:
        if slab.name.startswith('West stepping stone'):
            slab.location.z = -.009
            slab.scale.x = .93
            slab.scale.y = .89
    # Small low path lights in both the 2012 fountain view and the 2023 front view.
    for x in (-13,-19,-25,-31):
        for y in (-2.45,2.45):
            for z,r,h,mat in ((.06,.068,.17,metal),(.19,.079,.10,bpy.data.materials['Amber lens']),
                              (.26,.096,.045,metal)):
                bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=r,depth=h,location=center+Vector((x,y,z)))
                lamp = bpy.context.object
                lamp.name = 'Short path light'
                lamp.data.materials.append(mat)


def sightlines():
    # The square is open in the foreground of the 2023 photos. The base study
    # used repeated canopy meshes as generic screens; keep them off the lawn.
    for obj in scene.objects:
        if obj.name.startswith('Perimeter screen'):
            obj.location.y = center.y + (46 if obj.location.y>center.y else -56)
            obj.scale.z *= .66
        if obj.name.startswith(('Distant canopy','Lawn perimeter')):
            if obj.location.y < center.y:
                obj.location.y = center.y-49 if obj.name.startswith('Distant') else center.y-39
                obj.scale *= .57 if obj.name.startswith('Distant') else .49
            else:
                obj.location.y = center.y+43
                obj.scale *= .8
        if obj.name.startswith('Plaza west hedge') and abs(obj.location.y-center.y)<15:
            obj.scale.z *= .62
        if obj.name.startswith('West backdrop') and abs(obj.location.y-center.y)<13:
            obj.scale.z *= .71
        if obj.name.startswith('Plane study') and 199<obj.location.x<205:
            obj.scale.z *= 1.65
            obj.scale.x *= 1.22
            obj.scale.y *= 1.18
            obj.location.y += math.copysign(2.4,obj.location.y-center.y)
    # Give the sky its own background exposure without relighting the lawn.
    tree = scene.world.node_tree
    bg = tree.nodes['Background']
    output_node = tree.nodes['World Output']
    path = tree.nodes.new('ShaderNodeLightPath')
    sky = tree.nodes.new('ShaderNodeBackground')
    sky.inputs['Color'].default_value = (.15,.39,.98,1)
    mix = tree.nodes.new('ShaderNodeMixShader')
    tree.links.new(path.outputs['Is Camera Ray'],mix.inputs[0])
    tree.links.new(bg.outputs[0],mix.inputs[1])
    tree.links.new(sky.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],output_node.inputs['Surface'])


def backdrop():
    # Joint-frame roof envelopes rounded relative to flag XY (150,-42).
    # No absolute Z correction from the 2023 video: the ground samples disagree.
    wall = bpy.data.materials.new('South masonry')
    wall.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.66,.66,.61,1)
    glass = bpy.data.materials.new('Distant panes')
    glass.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.045,.072,.096,1)
    dark = bpy.data.materials.new('Dark roofing')
    dark.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.083,.071,.068,1)
    # Cross-avenue visible on the south lawn boundary, not the curved 2008 proposal.
    part('South drive',-2,-34,-.08,86,8,.085,bpy.data.materials['Warm asphalt'])
    part('Lawn border',-2,-28.05,-.04,86,.15,.11)
    part('Near verge',20,28.1,-.04,40,.17,.10)
    part('Near walk',20,30,-.06,40,3.75,.065,bpy.data.materials['Warm asphalt'])
    for x,width in ((-28,34),(5,24)):
        part('Yingcai wing',x,-73,0,width,18,22.5,wall)
        part('Yingcai roof',x,-73,22.5,width-.6,17.4,.18,dark)
        bays = round(width/6)
        for level in range(6):
            z = 1.1+3.61*level
            for i in range(bays):
                span = (width-1.2)/bays
                bx = x-width/2+.6+(i+.5)*span
                part('Yingcai ribbon',bx,-63.96,z,span-.5,.12,1.84,glass)
                for divider in (-1,0,1):
                    part('Window mullion',bx+divider*span*.22,-63.86,z,.07,.09,1.84,metal)
            part('Sun ledge',x,-63.86,z-.16,width,.42,.13,wall)
    part('Yingcai tower',-10,-71,0,10,14.3,26.5,wall)
    for i in range(6):
        part('Tower glazing',-7.5,-63.77,3.9+i*3.45,3.1,.16,2.25,glass)
    # Engineering training centre: alumni maps identify the group, not individual functions.
    for y,depth,h in ((-31.5,15.5,11.7),(-65.5,23,13.4)):
        part('工程训练中心 · ' + ('small' if depth<20 else 'large'),62,y,0,42,depth,h,wall)
        part('Black roof',62,y,h,42.4,depth+.4,.18,dark)
        for i in range(4):
            part('Low block opening',40.96,y+(i-1.5)*depth/4,3.3,.12,depth/4-.8,3,glass)
    rods = bpy.data.curves.new('Mast members','CURVE')
    rods.dimensions = '3D'
    rods.bevel_depth = .062
    rods.bevel_resolution = 1
    rods.materials.append(metal)

    def rod(a,b):
        line = rods.splines.new('POLY')
        line.points.add(1)
        line.points[0].co = (*a,1)
        line.points[1].co = (*b,1)

    for side in (-1,1):
        rod((side*1.4,0,0),(side*.35,0,8))
        rod((0,side*1.4,0),(0,side*.35,8))
        for level in range(4):
            radius = 1.4-level*.2625
            rod((side*radius,0,2*level),(-side*(radius-.2625),0,2*level+2))
        rod((side*.38,0,8),(side*.38,0,11))
    rod((0,0,7),(0,0,14))
    mast = bpy.data.objects.new('Yingcai rooftop silhouette',rods)
    mast.location = center + Vector((-10,-71,26.5))
    scene.collection.objects.link(mast)


def frame_views():
    # Match the 2023 front photo in 3:2. The 2018 wide crop is a silhouette check only.
    west = scene.objects['West lawn']
    west.location = center+Vector((-43,.26,1.1))
    west.rotation_euler = Vector((1,-.011,.289)).to_track_quat('-Z','Y').to_euler()
    west.data.lens = 31
    oblique = bpy.data.objects.new('Square oblique',bpy.data.cameras.new('Cross view'))
    scene.collection.objects.link(oblique)
    oblique.location = center+Vector((21,31,1.63))
    oblique.rotation_euler = Vector((-14,-35,4.2)).to_track_quat('-Z','Y').to_euler()
    oblique.data.lens = 24
    scene.camera = west
    scene.render.resolution_x,scene.render.resolution_y = 1500,1000
    scene.animation_data_clear()
    scene.view_settings.exposure = .25
    scene.render.filepath = str(output/'front.png')


railing()
west_path()
sightlines()
backdrop()
frame_views()
bpy.ops.wm.save_as_mainfile(filepath=str(output/'square-2023.blend'))
