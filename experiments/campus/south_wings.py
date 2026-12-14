"""Editable visual envelopes, in joint XY. No wall-plane or terrain fit."""
import math
from pathlib import Path

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Vector  # pyright: ignore[reportMissingImports]


def finish(label,color,rough=.7):
    material = bpy.data.materials.new('South · '+label)
    material.diffuse_color = (*color,1)
    surface = material.node_tree.nodes['Principled BSDF']
    surface.inputs['Base Color'].default_value = material.diffuse_color
    surface.inputs['Roughness'].default_value = rough
    return material


def block(group,name,x,y,z,w,d,h,material):
    mesh = bpy.data.meshes.new(name)
    verts = [(i*w/2,j*d/2,k*h) for k in (0,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    mesh.from_pydata(verts,[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name,mesh)
    group.objects.link(obj)
    obj.location = x,y,z
    if min(w,d)>.15:
        bevel = obj.modifiers.new('Edge','BEVEL')
        bevel.width = min(.045,h/5)
        bevel.segments = 2
    return obj


def wing(group,label,rect,height,floors,bays,materials,*,across=False,hall=False):
    wall,glass,roof,trim,metal = materials
    x0,x1,y0,y1 = rect
    x,y = (x0+x1)/2,(y0+y1)/2
    w,d = x1-x0,y1-y0
    span = d if across else w
    pitch = (height-.7)/floors
    body = block(group,label,x,y,0,w,d,height-.32,wall)
    body['local_z_candidate'] = height
    block(group,label+' · 屋面',x,y,height-.32,w,d,.1,roof)
    for sign in (-1,1):
        block(group,'屋檐',x+sign*(w/2-.1),y,height-.23,.2,d,.23,trim)
        block(group,'女儿墙',x,y+sign*(d/2-.1),height-.23,w-.4,.2,.23,trim)
        def panel(name,u,z,width,h,depth,mat,side=sign):
            if across:
                return block(group,name,x+side*w/2,y+u,z,depth,width,h,mat)
            return block(group,name,x+u,y+side*d/2,z,width,depth,h,mat)
        unit = (span-1.8)/bays
        for floor in range(floors):
            sill = floor*pitch+pitch*.33
            panel('窗下挑沿',0,sill-.14,span,.14,.5,trim)
            for bay in range(bays):
                u = (bay+.5-bays/2)*unit
                width = unit*(.71 if hall else .91)
                panel('钢窗' if hall else '条窗',u,sill,width,pitch*.48,.12,glass)
                for i in (-1,0,1):
                    panel('竖梃',u+i*width/4,sill,.055,pitch*.48,.18,metal)
                panel('横梃',u,sill+.33*pitch,width,.055,.18,metal)
        if not hall:
            for i in range(1,bays):
                panel('竖向分隔',(i-bays/2)*unit,0,.22,height-.28,.48,trim)
    if not hall:
        for i in range(1,max(2,int(span/4))):
            u = -span/2+i*4
            if across:
                block(group,'屋面接缝',x,y+u,height-.22,w-.4,.07,.016,metal)
            else:
                block(group,'屋面接缝',x+u,y,height-.22,.07,d-.4,.016,metal)


def tower(group,mats):
    wall,glass,roof,trim,metal = mats
    block(group,'英才楼 · 西端塔体',81,-116,0,10,10,33.6,wall)
    block(group,'塔顶',81,-116,33.6,9.6,9.6,.14,roof)
    for side in (-1,1):
        block(group,'竖窗',81+side*3.2,-110.94,2,3.1,.17,28,glass)
        for level in range(8):
            block(group,'层间框',81+side*3.2,-110.83,2+level*3.5,3.14,.1,.09,metal)
        block(group,'侧窗',81+side*5,-116,5, .14,6,24,glass)
        beam = block(group,'塔侧斜梁',91,-116+side*4.4,27.9,15.8,.35,.54,trim)
        beam.rotation_euler.y = .78
        block(group,'塔侧边框',96.4,-116+side*4.4,22.36,.35,.35,.44,trim)
        block(group,'塔顶边框',81,-116+side*4.88,33.6,10,.24,.42,trim)
        block(group,'塔顶侧缘',81+side*4.88,-116,33.6,.24,9.52,.42,trim)
    blue = finish('楼名蓝',(.032,.18,.38))
    path = '/System/Library/Fonts/Supplemental/Songti.ttc'
    if Path(path).is_file():
        font = bpy.data.fonts.load(path)
        for i,glyph in enumerate('英才楼'):
            bpy.ops.object.text_add(location=(81,-110.82,28-i*2.5),rotation=(math.pi/2,0,math.pi))
            obj = bpy.context.object
            obj.data.font = font
            obj.data.body = glyph
            obj.data.align_x = 'CENTER'
            obj.data.size = 1.65
            obj.data.extrude = .04
            obj.data.materials.append(blue)
            bpy.ops.object.convert(target='MESH')
            for owner in list(obj.users_collection):
                owner.objects.unlink(obj)
            group.objects.link(obj)
            obj.name = '英才楼 · '+glyph
        bpy.data.fonts.remove(font)
    lattice = bpy.data.curves.new('屋顶轮廓','CURVE')
    lattice.dimensions = '3D'
    lattice.bevel_depth = .06
    lattice.bevel_resolution = 1
    lattice.materials.append(metal)

    def rod(a,b):
        line = lattice.splines.new('POLY')
        line.points.add(1)
        line.points[0].co = (*a,1)
        line.points[1].co = (*b,1)

    def corner(i,k):
        radius = 1.95-.27*k
        return (radius*math.cos(i*math.pi/2),radius*math.sin(i*math.pi/2),2*k)
    for i in range(4):
        for k in range(5):
            rod(corner(i,k),corner(i,k+1))
            rod(corner(i,k),corner(i+1,k))
            rod(corner(i,k),corner(i+1,k+1))
        rod(corner(i,5),corner(i+1,5))
        p = Vector(corner(i,5))
        rod(p,p+Vector((0,0,1.6)))
    for side in (-1,1):
        rod((side*.6,0,10),(0,0,10))
    rod((0,0,10),(0,0,14.2))
    obj = bpy.data.objects.new('英才楼 · 通信塔轮廓（估）',lattice)
    group.objects.link(obj)
    obj.location = 81,-116,33.75


def courtyard(group,materials):
    # Keep the original, unnamed OSM inserts. Dress just the visible roofs and
    # long outside faces without placing a second solid over either footprint.
    wall,glass,_,_,metal = materials
    membrane = finish('庭院屋面',(.14,.125,.11))
    for key in ('982362791','982362792'):
        old = bpy.context.scene.objects['未核名 · '+key]
        old.data.materials[0] = wall
        old.data.materials.append(membrane)
        upper = max(v.co.z for v in old.data.vertices)
        for face in old.data.polygons:
            if face.normal.z>.99:
                face.material_index = len(old.data.materials)-1
        points = [v.co.copy() for v in list(old.data.vertices)[:len(old.data.vertices)//2]]
        for a,b in zip(points,points[1:]+points[:1],strict=True):
            length = (b-a).length
            mid = (a+b)*.5
            angle = math.atan2(b.y-a.y,b.x-a.x)
            rail = block(group,'庭院女儿墙',mid.x,mid.y,upper-.05,length,.21,.46,wall)
            rail.rotation_euler.z = angle
            if length<12 or mid.y<-152:
                continue
            for z in range(1,round(upper)-1,4):
                for i in range(4):
                    pos = a.lerp(b,(i+.5)/4)
                    pane = block(group,'庭院带窗',pos.x,pos.y,z,length/4-.4,.15,1.82,glass)
                    pane.rotation_euler.z = angle
                    mullion = block(group,'庭院中梃',pos.x,pos.y,z,.065,.2,1.82,metal)
                    mullion.rotation_euler.z = angle


def build_wings(yingcai,training):
    wall = finish('浅色外墙',(.68,.69,.66))
    glass = finish('深色玻璃',(.061,.099,.139),.23)
    roof = finish('灰屋顶',(.29,.26,.23))
    trim = finish('混凝土',(.82,.8,.74))
    metal = finish('窗框',(.21,.24,.27),.4)
    mats = wall,glass,roof,trim,metal
    # U-shaped outline of 790. Courtyard components 791/792 stay distinct.
    wing(yingcai,'英才楼 · 北翼',(85,168,-121.4,-106),22.64,6,13,mats)
    wing(yingcai,'英才楼 · 西翼',(59,85,-163,-97),8.8,2,12,mats,across=True)
    wing(yingcai,'英才楼 · 南翼',(85,155,-178,-154.2),19.2,5,12,mats)
    wing(yingcai,'英才楼 · 南端',(155,183,-181,-157),13.4,3,5,mats)
    block(yingcai,'西南接廊',80,-166,0,10,6,8.6,wall)
    courtyard(yingcai,mats)
    # The south aerial shows a short roof run and repeated external units on the court side.
    for x in (111,114,117,120):
        block(yingcai,'屋面机位',x,-114,22.41,1,.78,.72,trim)
        block(yingcai,'机位百叶',x,-114.4,22.53,.81,.05,.46,metal)
    for level in (1,2,3,4):
        for x in (103,115,129,148):
            block(yingcai,'外机',x,-121.75,level*3.66,.86,.54,.62,trim)
            block(yingcai,'外机格栅',x,-122.04,level*3.66+.08,.7,.04,.49,metal)
    block(yingcai,'北翼楼梯间',140,-113,22.3,9.5,12,4.2,wall)
    block(yingcai,'楼梯间压顶',140,-113,26.5,9.6,12.1,.16,trim)
    tower(yingcai,mats)
    dark = finish('工程训练中心 · 暗色屋面',(.085,.072,.071))
    for key,low,high,z in [('small',-81.2,-65.8,11.7),('large',-119.4,-95.6,13.4)]:
        wing(training,'工程训练中心 · '+key,(191.3,233.7,low,high),z,2,7,(wall,glass,dark,trim,metal),hall=True)
    wing(training,'工程训练中心 · 西连体',(180,190.9,-119.4,-65.8),13,3,11,mats,across=True)
    for i in range(1,4):
        block(training,'连体屋面纵缝',180+i*2.7,-92.6,12.78,.07,53,.025,metal)
    for y in (-74,-107):
        block(training,'连接段',191.1,y,0,.4,6,8,wall)
