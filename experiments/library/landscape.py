"""Metric surface textures and linked summer trees for the library study."""
import math
from random import Random

import bpy  # pyright: ignore[reportMissingImports]
from mathutils import Vector  # pyright: ignore[reportMissingImports]


def surface(mat, dark, light, scale, *, slabs=None):
    tree = mat.node_tree
    link = tree.links.new
    shader = tree.nodes['Principled BSDF']
    xyz = tree.nodes.new('ShaderNodeNewGeometry')
    noise = tree.nodes.new('ShaderNodeTexNoise')
    link(xyz.outputs['Position'], noise.inputs['Vector'])
    noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = 6
    noise.inputs['Roughness'].default_value = .67
    ramp = tree.nodes.new('ShaderNodeValToRGB')
    for stop, color, pos in zip(ramp.color_ramp.elements, (dark, light), (.26, .75), strict=True):
        stop.position = pos
        stop.color = (*color, 1)
    link(noise.outputs['Fac'], ramp.inputs['Fac'])
    color = ramp.outputs['Color']
    relief = noise.outputs['Fac']
    if slabs:
        brick = tree.nodes.new('ShaderNodeTexBrick')
        brick.location = -440, 300
        brick.offset = 0
        link(xyz.outputs['Position'], brick.inputs['Vector'])
        for key, value in [('Scale', 1), ('Brick Width', slabs[0]), ('Row Height', slabs[1]),
                           ('Mortar Size', .009), ('Mortar Smooth', .45)]:
            brick.inputs[key].default_value = value
        link(color, brick.inputs['Color1'])
        brick.inputs['Color2'].default_value = (*light, 1)
        brick.inputs['Mortar'].default_value = (*dark, 1)
        color = brick.outputs['Color']
        relief = brick.outputs['Fac']
    bump = tree.nodes.new('ShaderNodeBump')
    bump.invert = bool(slabs)
    bump.inputs['Distance'].default_value = .012
    bump.inputs['Strength'].default_value = .35
    link(relief, bump.inputs['Height'])
    link(bump.outputs['Normal'], shader.inputs['Normal'])
    link(color, shader.inputs['Base Color'])
    for node, x, y in [(xyz,-1200,300), (noise,-980,300), (ramp,-760,300), (bump,-190,-250)]:
        node.location = x, y


def tree_mesh(seed, palette):
    rng = Random(seed)
    verts, faces, indices = [], [], []

    def face(points, index):
        faces.append(tuple(range(len(verts), len(verts)+len(points))))
        verts.extend(points)
        indices.append(index)

    def spread(width):
        return rng.uniform(-width, width)

    def branch(start, delta, radius, level):
        end = start + delta
        axis = delta.normalized()
        a = axis.orthogonal().normalized()*radius
        b = axis.cross(a)
        ring = [a*math.cos(i*math.pi/3)+b*math.sin(i*math.pi/3) for i in range(6)]
        for i, p in enumerate(ring):
            q = ring[(i+1)%6]
            face([start+p, start+q, end+.68*q, end+.68*p], 0)
        if level:
            angle = rng.random()*math.tau
            for _ in range(4):
                angle += math.pi/2 + spread(.38)
                length = .55*level*rng.uniform(.55, 1.2)
                shoot = Vector((math.cos(angle), math.sin(angle), rng.uniform(.15, 1.25)))
                branch(end, delta*.27+length*shoot, radius*.53, level-1)
            return
        hue = rng.randint(1, 3)
        for _ in range(72):
            center = end + Vector((spread(.88), spread(.88), spread(.65)))
            angle = rng.random()*math.tau
            tip = Vector((math.cos(angle), math.sin(angle), spread(.85)))*rng.uniform(.13,.27)
            side = Vector((-tip.y, tip.x, spread(.12)))*.56
            face([center-tip, center+side, center+tip, center-side], hue)

    branch(Vector((0,0,0)), Vector((spread(.25),spread(.25),3.3)), .29, 4)
    mesh = bpy.data.meshes.new(f'Summer crown {seed}')
    mesh.from_pydata(verts, [], faces)
    for mat in palette:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index', indices)
    return mesh


def plant(material):
    palette = [material('Bark', (.095,.061,.04)), material('Shade', (.041,.105,.025)),
               material('Leaves', (.095,.18,.035)), material('New growth', (.22,.29,.052))]
    meshes = [tree_mesh(i, palette) for i in range(4)]
    rng = Random(20250705)
    grove = bpy.data.collections.new('Summer canopy · approximate')
    bpy.context.scene.collection.children.link(grove)
    # Canopy bands visible in DJI_0330 and 0834, not surveyed individual trunks.
    sites = [(45,-37,.35), (-49,-23,0), (-55,-17,0)]
    for y in (-26,-47):
        sites.extend((x,y+rng.uniform(-1,1),0) for x in range(-59,-3,8))
    for x in (59,69,-67):
        sites.extend((x+rng.uniform(-2,2),y,0) for y in range(-57,67,8))
    for y in (19,30,41,53):
        sites.extend((x,y+rng.uniform(-2,2),0) for x in range(-4,39,8))
    sites.extend([(-31,5,0), (-31,13,0), (-23,9,0), (33,16,0), (38,23,0)])
    for x,y,z in sites:
        obj = bpy.data.objects.new('Broadleaf', rng.choice(meshes))
        obj.location = (x,y,z)
        obj.rotation_euler.z = rng.random()*math.tau
        obj.scale = (rng.uniform(.9,1.3), rng.uniform(.9,1.3), rng.uniform(.95,1.55))
        grove.objects.link(obj)
