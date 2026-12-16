"""Reopen verification: object inclusion and actual projected mesh vertices."""
import bpy,json,math,sys
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
d=Path(sys.argv[sys.argv.index('--')+1]);r=json.loads((d/'result.json').read_text());s=bpy.context.scene;cam=s.camera;w,h=r['camera']['size']
expected={g['name']+'-'+k:(g,k) for g in r['groups'] for k in ('free','shared') if g[k]['status']=='candidate_only'}
actual={o.name:o for o in s.objects if o.type=='MESH'};assert set(actual)==set(expected),(set(actual),set(expected))
report=[]
for n,(g,k) in expected.items():
    o=actual[n];a=g[k];assert len(o.data.vertices)==len(a['xyz'])
    uv=[]
    for v,x in zip(o.data.vertices,a['xyz']):
        world=o.matrix_world@v.co;assert math.dist(world,x)<.001
        q=world_to_camera_view(s,cam,world);uv.append([q.x*w,(1-q.y)*h])
    err=[math.dist(x,y) for x,y in zip(uv,a['predicted_undistorted'])];assert max(err)<.02
    hold=[math.dist(x,y) for x,y in zip(uv,g['observed_undistorted'])]
    report.append({'object':n,'projected_undistorted':uv,'bridge_max_px':max(err),'holdout_rms_undistorted_px':math.sqrt(sum(e*e for e in hold)/len(hold))})
(d/'verification.json').write_text(json.dumps({'reopened':True,'objects':report,'scope':'landmark diagnostic only, not source scene or surveyed precision'},indent=2))
