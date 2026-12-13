"""Blender 5.2 · Ruoshui Road, looking west from the east side."""
import math
from pathlib import Path
from random import Random

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Vector  # pyright: ignore[reportMissingImports]

out = Path('outputs/campus/avenue').resolve()
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
rng = Random(604)


def material(name, color, light=None, scale: float = 1.0, bark=False):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color,1)
    tree = mat.node_tree
    shader = tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (*color,1)
    shader.inputs['Roughness'].default_value = .76
    if light:
        pos = tree.nodes.new('ShaderNodeNewGeometry')
        pos.location = (-1100,0)
        noise = tree.nodes.new('ShaderNodeTexNoise')
        noise.location = (-900,0)
        noise.inputs['Scale'].default_value = scale
        noise.inputs['Detail'].default_value = 5
        tree.links.new(pos.outputs['Position'],noise.inputs['Vector'])
        ramp = tree.nodes.new('ShaderNodeValToRGB')
        ramp.location = (-680,0)
        for stop, c, v in zip(ramp.color_ramp.elements,(color,light),(.28,.72),strict=True):
            stop.position = v
            stop.color = (*c,1)
        if bark:
            ramp.color_ramp.interpolation = 'CONSTANT'
            for v,c in [(.41,(.19,.16,.11,1)),(.51,(.36,.32,.24,1)),(.59,(.52,.48,.38,1))]:
                ramp.color_ramp.elements.new(v).color = c
        tree.links.new(noise.outputs['Fac'],ramp.inputs['Fac'])
        tree.links.new(ramp.outputs[0],shader.inputs['Base Color'])
        bump = tree.nodes.new('ShaderNodeBump')
        bump.location = (-340,-200)
        bump.inputs['Distance'].default_value = .018 if bark else .004
        tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
        tree.links.new(bump.outputs[0],shader.inputs['Normal'])
    return mat


paint = material('Limewash',(.48,.46,.4),(.88,.87,.79),7)
bark = material('Peeling bark',(.087,.071,.05),(.62,.58,.47),3.5,True)
leaf = [material('Leaf',c) for c in [(.035,.093,.012),(.082,.19,.019),(.16,.29,.036),(.26,.38,.065)]]
for mat in leaf:
    tree = mat.node_tree
    shader = tree.nodes['Principled BSDF']
    trans = tree.nodes.new('ShaderNodeBsdfTranslucent')
    trans.inputs[0].default_value = mat.diffuse_color
    mix = tree.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = .32
    tree.links.new(shader.outputs[0],mix.inputs[1])
    tree.links.new(trans.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],tree.nodes['Material Output'].inputs[0])


def crown(seed):
    """Local +Y points across the road. White trunk bases, pruned forks and leaf sprays."""
    rand = Random(seed)
    uniform = rand.uniform
    verts, faces, indices = [], [], []

    def tube(start, end, r, tip, index):
        axis = (end-start).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        steps = 10 if r > .08 else 5
        ring = [math.cos(i*math.tau/steps)*u+math.sin(i*math.tau/steps)*v for i in range(steps)]
        n = len(verts)
        verts.extend(start+p*r for p in ring)
        verts.extend(end+p*tip for p in ring)
        for i in range(steps):
            j = (i+1)%steps
            faces.append((n+i,n+j,n+j+steps,n+i+steps))
            indices.append(index)

    def spray(center):
        tone = rand.randrange(2,5)
        for _ in range(54):
            p = center+Vector((uniform(-.82,.82),uniform(-.96,.96),uniform(-.65,.65)))
            a = uniform(0,math.tau)
            length = uniform(.085,.17)
            u = Vector((math.cos(a),math.sin(a),uniform(-.85,.6)))*length
            v = Vector((-u.y,u.x,uniform(-.075,.075)))*.82
            n = len(verts)
            verts.extend((p-u,p+v,p+.32*u+.48*v,p+u,p+.32*u-.48*v,p-v))
            faces.append(tuple(range(n,n+6)))
            indices.append(tone+rand.randrange(2))

    def limb(base, delta, radius, depth):
        elbow = base+delta*.49+Vector((uniform(-.22,.22),uniform(-.24,.24),uniform(-.16,.24)))
        end = base+delta
        tube(base,elbow,radius,.84*radius,1)
        tube(elbow-delta*.028,end,.85*radius,.62*radius,1)
        if depth == 0:
            spray(end)
            return
        for i in range(3):
            angle = i*math.tau/3 + uniform(-.95,.95)
            drift = Vector((math.cos(angle),1.32*math.sin(angle),uniform(-.32,.94)))
            limb(end-delta*uniform(0,.12),delta*.58+drift*(.61+depth*.23),radius*.57,depth-1)

    root = Vector((0,0,-.12))
    foot = Vector((.03,.02,uniform(.8,1.08)))
    fork = Vector((uniform(-.26,.26),uniform(-.2,.27),uniform(2.1,2.8)))
    tube(root,foot,.347,.29,0)
    tube(foot,fork,.29,.245,1)
    for i in range(7):
        a = math.tau*i/7+uniform(-.48,.48)
        delta = Vector((2.4*math.sin(a),uniform(2.4,3.2)*math.cos(a)+.55,uniform(1.38,3.85)))
        limb(fork-Vector((0,0,uniform(.04,.45))),delta,.165,3)
    mesh = bpy.data.meshes.new(f'Avenue tree {seed}')
    mesh.from_pydata(verts,[],faces)
    for mat in (paint,bark,*leaf):
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',indices)
    mesh.polygons.foreach_set('use_smooth',[i<2 for i in indices])
    return mesh


# Approximate local centreline transferred from the nadir mosaic, not surveyed stems.
def place(name, mesh, x,y,z: float = 0.0):
    obj = bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    obj.location = (x,y-36,z)
    return obj


def box(name,x,y,z,w,d,h,mat):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(a*w/2,b*d/2,c*h) for c in (0,1) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]],[],
                     [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    mesh.materials.append(mat)
    return place(name,mesh,x,y,z)


asphalt = material('Warm asphalt',(.12,.115,.102),(.25,.24,.225),.4)
stone = material('Kerb',(.24,.22,.18),(.46,.43,.38),4)
grass = material('Verge',(.033,.073,.01),(.19,.27,.042),1.7)
blue = material('Blue enamel',(.018,.052,.16))
red = material('Banner colour study',(.41,.024,.012))
box('Ground',300,0,-.21,600,500,.18,grass)
box('Avenue',331,0,-.12,298,12,.12,asphalt)
box('Opening',189,0,-.15,17,55,.145,asphalt)
trees = [crown(seed) for seed in range(9)]
for sign in (-1,1):
    for x in range(198,466,2):
        box('Kerb',x,6.11*sign,-.04,1.98,.22,.18,stone)
    for x in range(202,465,8):
        obj = place('Plane study',rng.choice(trees),x+rng.uniform(-.7,.7),sign*rng.uniform(7,7.6))
        obj.rotation_euler.z = (math.pi if sign>0 else 0)+rng.uniform(-.28,.28)
        obj.scale = (rng.uniform(.9,1.28),rng.uniform(.84,1.13),rng.uniform(.96,1.35))
    for x in range(205,466,12):
        obj = place('Shelter belt',rng.choice(trees),x,sign*rng.uniform(16,23))
        obj.scale = (1.28,1.25,1.34)
    for x in range(215,466,24):
        y = 6.65*sign
        box('Blue base',x,y,0,.15,.15,1,blue)
        box('Pole',x,y,1,.12,.12,4.6,paint)
        for offset in (-.37,.37):
            box('Vertical banner',x,y+offset,2.45,.032,.56,1.8,red)

# Keep the avenue random stream stable when modifying the plaza.
plaza_rng = Random(147)
for x in (145,162):
    for y in range(-48,49,9):
        mesh = rng.choice(trees)
        height = rng.uniform(.9,1.65)
        if abs(y) > 29:
            obj = place('Distant canopy',mesh,x,y)
            obj.scale = (1.4,1.45,height)
for x in (75,88):
    for y in range(-49,50,7):
        obj = place('West backdrop',plaza_rng.choice(trees),x,y)
        obj.scale = (1.5,1.6,plaza_rng.uniform(1.1,1.9))


def flag_terrace():
    # Centre of the cross in survey.jpg, snapped to the remembered view axis.
    cx = 147
    tile = material('Rose pavers',(.21,.096,.075),(.47,.29,.24),2)
    granite = material('Platform granite',(.29,.26,.25),(.61,.55,.47),4)
    steel = material('Pole metal',(.28,.28,.27))
    box('Plaza paving',cx,0,-.055,16,16,.09,tile)
    box('Approach path',167.8,0,-.04,25.6,4,.06,tile)
    # DJI_0297/0298: roughly 120 px central square, 210 px including stairs.
    box('Dais',cx,0,.035,5.2,5.2,1.65,granite)
    for x in (-1,1):
        for y in (-1,1):
            for offset in (0,1):
                px = cx+x*(2.5 if offset else 1.8)
                py = y*(1.8 if offset else 2.5)
                w,d = (.22,1.6) if offset else (1.6,.22)
                box('Corner parapet',px,py,1.68,w,d,.64,granite)
                box('Parapet cap',px,py,2.32,w+.04,d+.04,.12,paint)
    for side in (-1,1):
        for axis in (0,1):
            def element(label, along, across, z, length, width, h, axis=axis, side=side):
                x,y,w,d = (along,across,length,width) if axis == 0 else (across,along,width,length)
                return box(label,cx+side*x,side*y,z,w,d,h,granite)

            for i in range(9):
                element('Stone step',2.72+i*.24,0,.035,.24,2.08,1.65*(9-i)/9)
            for edge in (-1,1):
                for i in range(3):
                    element('Stone newel',2.6+1.04*i,edge*1.12,.035,.23,.24,2.64-.76*i)
                    if i < 2:
                        rail = element('Raking rail',3.12+1.04*i,edge*1.12,2.11-.76*i,1.29,.19,.17)
                        rail.rotation_euler[1-axis] = side*(1-2*axis)*math.atan(.76/1.04)
                element('Stair cheek',3.65,edge*1.12,.035,2.1,.19,.62)
    for side in (-1,1):
        for x in (139,147,155,164):
            box('Lawn lamp',x,side*6,.035,.36,.36,.61,stone)
            box('Lamp top',x,side*6,.645,.42,.42,.19,paint)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=.105,depth=19,location=(cx,-36,11.18))
    pole = bpy.context.object
    pole.name = 'Flagpole'
    pole.data.materials.append(steel)


flag_terrace()
for y in range(-40,41,5):
    obj = place('Plaza west hedge',plaza_rng.choice(trees),95,y,-1.7)
    obj.scale = (1,.8,plaza_rng.uniform(.55,.95))
for sign in (-1,1):
    for x in range(199,463,5):
        obj = place('Hedge',rng.choice(trees),x,sign*rng.uniform(11.5,14),-.8)
        obj.scale = (.68,.54,rng.uniform(.2,.44))
    for x in range(190,462,11):
        obj = place('Back grove',rng.choice(trees),x,sign*rng.uniform(29,34),-2.1)
        obj.scale = (1.62,1.35,rng.uniform(.8,1.45))

# P1033141 shows the blue-bordered road sign on a grass verge.
box('Sign post',349.5,6.95,0,.095,.095,2.25,blue)
box('Sign rim',349.5,6.95,2.12,.085,1.64,.58,blue)
box('Sign face',349.548,6.95,2.15,.02,1.58,.52,paint)
font_path = Path('/System/Library/Fonts/Supplemental/Songti.ttc')
if font_path.is_file():
    font = bpy.data.fonts.load(str(font_path))
    bpy.ops.object.text_add(location=(349.57,6.95-36,2.41),rotation=(math.pi/2,0,math.pi/2))
    text = bpy.context.object.data
    text.font = font
    text.body = '若 水 路'
    text.align_x = 'CENTER'
    text.align_y = 'CENTER'
    text.size = .32
    text.materials.append(blue)
    bpy.ops.object.convert(target='MESH')
    bpy.data.fonts.remove(font)

scene.render.engine = 'CYCLES'
scene.cycles.samples = 16
scene.view_settings.exposure = 2.15
scene.cycles.max_bounces = 4
scene.cycles.use_denoising = True
scene.render.resolution_x,scene.render.resolution_y = 1152,648
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new('July')
world = scene.world.node_tree
sky = world.nodes.new('ShaderNodeTexSky')
sky.sky_type = 'HOSEK_WILKIE'
sky.sun_direction = Vector((-.28,.5,.82)).normalized()
world.links.new(sky.outputs[0],world.nodes['Background'].inputs[0])
world.nodes['Background'].inputs['Strength'].default_value = 6.8
# Mild distance haze for the long July view.
# A bounded volume avoids scattering rays all the way to infinity.
haze = bpy.data.materials.new('Haze')
nt = haze.node_tree
nt.nodes.remove(nt.nodes['Principled BSDF'])
scatter = nt.nodes.new('ShaderNodeVolumeScatter')
scatter.inputs['Density'].default_value = .0013
scatter.inputs['Color'].default_value = (.86,.94,1,1)
nt.links.new(scatter.outputs[0],nt.nodes['Material Output'].inputs['Volume'])
box('Air',275,0,-1,445,120,30,haze).display_type = 'WIRE'
bpy.ops.object.light_add(type='SUN')
sun = bpy.context.object
sun.rotation_euler = (-sky.sun_direction).to_track_quat('-Z','Y').to_euler()
sun.data.energy = 3.8
sun.data.angle = .024
sun.data.color = (1,.89,.69)
scene.camera = place('Under the canopy',bpy.data.cameras.new('Walk'),380,0,1.62)
cam = scene.camera
cam.data.lens = 47
sign_view = place('Road sign',bpy.data.cameras.new('Verge'),359,1,1.62)
sign_view.rotation_euler = Vector((-9.5,5.95,.62)).to_track_quat('-Z','Y').to_euler()
sign_view.data.lens = 46
# P1045853 movie and P1045854 still have different crops. Low eye points
# are estimated independently. Only the still lens is known from EXIF.
approach = place('Plaza approach',bpy.data.cameras.new('Plaza'),224,0,.52)
approach.rotation_euler = Vector((-1,0,.068)).to_track_quat('-Z','Y').to_euler()
approach.data.lens = 50
still = place('May still',bpy.data.cameras.new('P1045854'),276,0,.55)
still.rotation_euler = Vector((-1,0,.128)).to_track_quat('-Z','Y').to_euler()
still.data.lens = 50
overhead = place('Plaza plan',bpy.data.cameras.new('Dais'),147,0,55)
overhead.data.lens = 45
scene.render.fps = 24
scene.frame_end = 288
for frame,x in [(1,380),(288,363)]:
    cam.location.x = x
    cam.rotation_euler = Vector((-1,0,.063)).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert('location',frame=frame)
scene.frame_set(1)
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces.active.region_3d.view_perspective = 'CAMERA'
        area.spaces.active.overlay.show_overlays = False
scene.render.filepath = str(out/'walk-')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'avenue.blend'))
for frame in (1,288):
    scene.frame_set(frame)
    scene.render.filepath = str(out/f'walk-{frame}.png')
    bpy.ops.render.render(write_still=True)
for camera, label in ((sign_view,'sign'),(approach,'plaza'),(overhead,'plan'),(still,'may')):
    if camera == still:
        scene.render.resolution_y = 768
    scene.camera = camera
    scene.render.filepath = str(out/f'{label}.png')
    bpy.ops.render.render(write_still=True)
