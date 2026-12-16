"""Export only validated landmark triangles, no source model loaded."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Matrix
from bpy_extras.object_utils import world_to_camera_view
d=Path(sys.argv[sys.argv.index('--')+1]);r=json.loads((d/'result.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;c=r['camera'];w,h=c['size'];K=c['K']
assert abs(K[0][0]-K[1][1])<1e-8 and abs(K[0][2]-w/2)<1e-8 and abs(K[1][2]-h/2)<1e-8,'centered square-pixel cameras only'
cam=bpy.data.objects.new('Holdout camera',bpy.data.cameras.new('Holdout camera'));s.collection.objects.link(cam);s.camera=cam;cam.location=c['center'];cam.rotation_euler=Matrix(c['rotation']).to_euler();cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36;cam.data.lens=36*K[0][0]/w;cam.data.clip_end=10000
s.render.resolution_x=w;s.render.resolution_y=h;s.render.resolution_percentage=100;s.render.pixel_aspect_x=s.render.pixel_aspect_y=1
s.render.engine='BLENDER_WORKBENCH';s.view_settings.view_transform='Standard';s.display.shading.color_type='MATERIAL';s.display.shading.light='FLAT';s.render.film_transparent=True
for row in r['groups']:
    for k in ('free','shared'):
        a=row[k]
        if a['status']!='candidate_only':continue
        X=a['xyz']
        # Three points define diagnostic triangle, larger groups are editable points only.
        mesh=bpy.data.meshes.new(row['name']+'-'+k);mesh.from_pydata(X,[],[(0,1,2)] if len(X)==3 else []);mesh.update()
        o=bpy.data.objects.new(row['name']+'-'+k,mesh);s.collection.objects.link(o);assert o.name==row['name']+'-'+k
        m=bpy.data.materials.new(k);m.diffuse_color=(.9,.45,.13,1) if k=='free' else (.1,.75,.45,1);mesh.materials.append(m)
        o['evidence_status']='diagnostic landmarks only';o['fit_views']=','.join(r['fit_views']);o['holdout_view']=r['holdout_view']
bpy.context.view_layer.update()
for k in ('free','shared'):
    for o in s.objects:
        if o.type=='MESH':o.hide_render=not o.name.endswith('-'+k)
    if any(o.type=='MESH' and not o.hide_render for o in s.objects):
        s.render.filepath=str(d/(k+'.png'));bpy.ops.render.render(write_still=True)
s.render.filepath='//preview.png';bpy.ops.wm.save_as_mainfile(filepath=str(d/'patch.blend'))
