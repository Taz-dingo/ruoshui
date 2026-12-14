"""Non-destructive normal-use study of the old campus, based on approach.blend."""
import math
from pathlib import Path
from random import Random

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Vector  # pyright: ignore[reportMissingImports]

scene = bpy.context.scene
if 'Exit walk' not in scene.objects or 'East lawn path' in scene.objects:
    raise ValueError('Open the original approach.blend')
out = Path('outputs/campus/maintained').resolve()
out.mkdir(parents=True,exist_ok=True)
axis = scene.objects['Flagpole'].location.y
cx = scene.objects['Flagpole'].location.x


def material(name, rgb, rough=.75):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb,1)
    bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*rgb,1)
    bs.inputs['Roughness'].default_value = rough
    return m


def mesh_object(name, verts, faces, mat):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    return obj


def block(name,x,y,z,w,d,h,mat,edge=.01):
    verts = [(i*w/2,j*d/2,k*h) for k in (0,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    obj = mesh_object(name,verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
    obj.location = (x,axis+y,z)
    if edge:
        bevel = obj.modifiers.new('Worn edge','BEVEL')
        bevel.width = edge
        bevel.segments = 2
    return obj


def aggregate(mat, scale, amplitude):
    tree = mat.node_tree
    bs = tree.nodes['Principled BSDF']
    source = tree.nodes.new('ShaderNodeNewGeometry')
    source.location = (-940,-630)
    noise = tree.nodes.new('ShaderNodeTexNoise')
    noise.location = (-710,-630)
    noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = 4
    tree.links.new(source.outputs['Position'],noise.inputs['Vector'])
    bump = tree.nodes.new('ShaderNodeBump')
    bump.location = (-220,-480)
    bump.inputs['Distance'].default_value = amplitude
    bump.inputs['Strength'].default_value = .46
    tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
    if bs.inputs['Normal'].is_linked:
        tree.links.new(bs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
    tree.links.new(bump.outputs[0],bs.inputs['Normal'])
    ramp = tree.nodes.new('ShaderNodeValToRGB')
    ramp.location = (-460,-750)
    for stop,v in zip(ramp.color_ramp.elements,(.45,.9),strict=True):
        stop.color = (v,v,v,1)
    tree.links.new(noise.outputs['Fac'],ramp.inputs[0])
    tree.links.new(ramp.outputs[0],bs.inputs['Roughness'])


def road():
    # The centre is an asphalt construction joint (P1033696), not a painted line.
    asphalt = bpy.data.materials['Warm asphalt']
    aggregate(asphalt,85,.003)
    ramp = next(n for n in asphalt.node_tree.nodes if n.type=='VALTORGB' and n.location.y > -500)
    for stop,value in zip(ramp.color_ramp.elements,(.072,.145),strict=True):
        stop.color = (value,value*.98,value*.93,1)
    joint = material('Seam',(.066,.062,.055))
    iron = material('Cast iron',(.055,.052,.049),.58)
    rng = Random(3696)
    for x in range(198,395,4):
        block('Paving joint',x+2,rng.uniform(-.014,.014),.0002,3.98,rng.uniform(.013,.042),.001,joint,0)
    # Only one cover, visible offset to the right in the April photo. Position estimated.
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.325,depth=.006,location=(241,axis+1.65,.001))
    obj = bpy.context.object
    obj.name = 'Inspection cover'
    obj.data.materials.append(iron)
    for i in range(-6,7):
        block('Cast ridge',241+.04*i,1.65,.004,.013,2*math.sqrt(.29**2-(.04*i)**2),.002,iron,0)


def paths():
    granite = bpy.data.materials['Platform granite']
    aggregate(granite,32,.003)
    brick = bpy.data.materials['Rose pavers']
    aggregate(brick,58,.002)
    # East: continuous paving; west: discontinuous paired slabs in short grass.
    scene.objects['Approach path'].name = 'East lawn path'
    for obj in list(scene.objects):
        x,y,_ = obj.location
        if obj.name.startswith('Turf') and x < cx-8 and abs(y-axis) < 2:
            raise ValueError('Unexpected grass strip')
        if obj.name.startswith('Grass fringe'):
            bpy.data.objects.remove(obj,do_unlink=True)
    slab = material('Pale stepping stone',(.42,.4,.34))
    aggregate(slab,42,.002)
    for i in range(68):
        x = cx-8.34-.54*i
        for sign in (-1,1):
            block('West stepping stone',x,.37*sign,.002,.39,.66,.052,slab,.012)
    turf()
    for name in ('July grass','July grass.001','July grass.002'):
        mat = bpy.data.materials[name]
        bs = mat.node_tree.nodes['Principled BSDF']
        r,g,b,_ = mat.diffuse_color
        bs.inputs['Base Color'].default_value = (1.3*r,1.42*g,1.35*b,1)
        bs.inputs['Sheen Weight'].default_value = .18


def turf():
    for obj in list(scene.objects):
        if obj.name.startswith('Turf'):
            bpy.data.objects.remove(obj,do_unlink=True)
    tiles = [m for m in bpy.data.meshes if m.name.startswith('Mown turf')]
    rng = Random(5849)
    # Three contiguous bands; each starts exactly at the corresponding path edge.
    for left,right,edge in ((102,139,.71),(139,155,8),(155,180.5,2)):
        nx,ny = round((right-left)/2),round((28-edge)/2)
        dx,dy = (right-left)/nx,(28-edge)/ny
        for sign in (-1,1):
            for i in range(nx):
                for j in range(ny):
                    obj = bpy.data.objects.new('Trimmed lawn',rng.choice(tiles))
                    obj.location = (left+(i+.5)*dx,axis+sign*(edge+(j+.5)*dy),-.035)
                    obj.scale = (dx/2,dy/2,rng.uniform(.74,.9))
                    scene.collection.objects.link(obj)


def lamps():
    # The May 23 lawn photo resolves square amber panes with a diamond motif.
    slate = material('Slate green',(.089,.136,.126))
    pane = material('Amber lens',(.65,.49,.22),.34)
    for obj in list(scene.objects):
        if obj.name.startswith(('Lawn lamp','Lamp top','Lamp rim')):
            bpy.data.objects.remove(obj,do_unlink=True)
    for sign in (-1,1):
        for x in (139,147,155,164):
            y = 8.8*sign
            block('Lawn light stem',x,y,-.03,.24,.24,.52,slate)
            block('Lawn light glass',x,y,.49,.38,.38,.34,pane)
            for z in (.47,.82):
                block('Lawn light cap',x,y,z,.43,.43,.045,slate)
            for dx in (-.19,.19):
                for dy in (-.19,.19):
                    block('Lawn light corner',x+dx,y+dy,.49,.026,.026,.34,slate)
            for side in (-1,1):
                for i in (-1,1):
                    for j in (-1,1):
                        bar = block('Lens fret',x+.194*side,y+i*.07,.66+j*.07,.016,.206,.018,slate,0)
                        bar.rotation_euler.x = -i*j*math.pi/4


def canopy():
    # Keep the tree lines; vary crown reach and branching height per trunk.
    rand = Random(5853)
    for o in scene.objects:
        if o.name.startswith('Plane study') and 199 < o.location.x < 252:
            o.scale.y *= rand.uniform(1.08,1.18)
            o.scale.x *= rand.uniform(1.03,1.18)
            o.rotation_euler.y += rand.uniform(-.1,.1)
        if o.name.startswith('West backdrop'):
            o.scale.z *= rand.uniform(.85,1.42)
    # The exit has a low spreading fork on both sides in P1045853. Make the
    # paired crowns unequal and keep light between the two rows beyond them.
    for obj in scene.objects:
        if obj.name.startswith('Plane study') and 199<obj.location.x<212:
            obj.scale.z *= .88 if obj.location.y < axis else .93
            obj.rotation_euler.z += .19 if obj.location.y < axis else -.13
    # Darker, less glossy bark, more light through the leaves than off their faces.
    bark = bpy.data.materials['Peeling bark']
    aggregate(bark,26,.007)
    for mat in bpy.data.materials:
        if mat.name.startswith('Leaf'):
            shader = mat.node_tree.nodes['Principled BSDF']
            shader.inputs['Specular IOR Level'].default_value = .22
            shader.inputs['Roughness'].default_value = .57
            aggregate(mat,105,.00065)
    # Rear understory closes low gaps between the tall trunks seen from the east.
    for y_offset in range(-58,59,3):
        obj = scene.objects['Plaza west hedge'].copy()
        obj.location = (rand.uniform(86,98),axis+y_offset,-1.9)
        obj.scale = (.82,1.14,rand.uniform(.29,.46))
        scene.collection.objects.link(obj)
    for y in (-1,1):
        for i in range(12):
            obj = scene.objects['West backdrop'].copy()
            obj.name = 'Perimeter crown'
            obj.location = (rand.uniform(88,106),axis+y*(20+4*i),-.4)
            obj.scale = (.93,1.05,rand.uniform(1.1,1.9))
            scene.collection.objects.link(obj)


def flag():
    # Approximate a single fold seen from the west. 30x20 construction grid.
    red = material('Flag cloth',(.62,.008,.012))
    gold = material('Embroidered stars',(.95,.66,.012))

    def cloth(u,v,offset: float = 0.0):
        x = cx+.16*math.sin(u*.31+v*.12)*min(1,u/5)+offset
        return (x,axis-.11-.097*u,20.53-.099*v-.014*u+.048*math.sin(u*.38))

    vertices = [cloth(u,v) for u in range(31) for v in range(21)]
    quads = [(n,n+21,n+22,n+1) for n in range(630) if n%21<20]
    obj = mesh_object('Red flag',vertices,quads,red)
    for p in obj.data.polygons:
        p.use_smooth = True
    for x,y,r in [(5,5,3),(10,2,1),(12,4,1),(12,7,1),(10,9,1)]:
        angle = -math.pi/2 if r==3 else math.atan2(5-y,5-x)
        for offset in (-.016,.016):
            pts = [cloth(x,y,offset)]
            for i in range(10):
                a = angle+i*math.pi/5
                radius = r if i%2==0 else r*.382
                pts.append(cloth(x+radius*math.cos(a),y+radius*math.sin(a),offset))
            mesh_object('Star',pts,[(0,i+1,(i+1)%10+1) for i in range(10)],gold)


def terrace():
    # Nosing reveals, panel joints and a darker plinth distinguish the steps in frontal light.
    trim = material('Grey nosing',(.165,.148,.132))
    for obj in list(scene.objects):
        if obj.name.startswith('Stone step'):
            x,y,z = obj.location
            w,d,h = obj.dimensions
            block('Tread lip',x,y-axis,z+h-.031,w+.014,d+.014,.032,trim,.005)
    for sign in (-1,1):
        for side in (-1,1):
            for h in (.2,1.55):
                block('Facing joint',cx+sign*2.605,side*1.8,h,.022,1.54,.026,trim,.003)
                block('Facing joint',cx+side*1.8,sign*2.605,h,1.54,.022,.026,trim,.003)
    rng = Random(410)
    for sign in (-1,1):
        for x in range(107,190,4):
            obj = scene.objects['Plaza west hedge'].copy()
            obj.name = 'Perimeter screen'
            obj.location = (x,axis+sign*rng.uniform(25,29),-1.65)
            obj.scale = (.96,.74,rng.uniform(.32,.57))
            scene.collection.objects.link(obj)


def plaza_camera():
    # Look back along the stepping stones from the west lawn, as in the alumni view.
    cam = bpy.data.objects.new('West lawn',bpy.data.cameras.new('West lawn'))
    scene.collection.objects.link(cam)
    cam.location = (108,axis-.42,.77)
    cam.rotation_euler = Vector((1,.011,.181)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens = 33
    # The graduation video has a tighter horizontal crop than the stills.
    front = scene.objects['Plaza approach']
    front.location = (246,axis-.12,.83)
    front.data.lens = 66
    front.rotation_euler = Vector((-1,-.009,.053)).to_track_quat('-Z','Y').to_euler()


def lighting():
    sky = next(n for n in scene.world.node_tree.nodes if n.type=='TEX_SKY')
    sky.sun_direction = Vector((-.77,-.12,.66)).normalized()
    sun = next(o for o in scene.objects if o.type=='LIGHT')
    sun.rotation_euler = (-sky.sun_direction).to_track_quat('-Z','Y').to_euler()
    sun.data.angle = .021
    sun.data.energy = 6.1
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 6.2
    volume = bpy.data.materials['Haze'].node_tree
    next(n for n in volume.nodes if n.type=='VOLUME_SCATTER').inputs['Density'].default_value = .00028
    scene.view_settings.look = 'AgX - Base Contrast'


road()
paths()
lamps()
canopy()
flag()
terrace()
plaza_camera()
lighting()
scene.frame_set(49)
scene.render.filepath = str(out/'frame-')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'maintained.blend'))
