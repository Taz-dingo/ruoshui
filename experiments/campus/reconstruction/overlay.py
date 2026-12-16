"""Overlay reopened Blender projections and recorded observations, not full building silhouettes."""
import json,cv2,numpy as np,hashlib
from pathlib import Path
def make_overlay(source,d):
    r=json.loads((d/'result.json').read_text());v=json.loads((d/'verification.json').read_text());c=r['camera'];im=cv2.imread(str(source))
    if im is None or list(im.shape[1::-1])!=c['size']:raise ValueError('reference size mismatch')
    im=cv2.undistort(im,np.array(c['K'],float),np.array(c['D'],float));groups={g['name']+'-'+k:g for g in r['groups'] for k in ('free','shared')}
    for k in ('free','shared'):
        canvas=im.copy()
        for o in v['objects']:
            if not o['object'].endswith('-'+k):continue
            for a,b in zip(groups[o['object']]['observed_undistorted'],o['projected_undistorted']):
                A=tuple(np.rint(a).astype(int));B=tuple(np.rint(b).astype(int));cv2.circle(canvas,A,5,(0,200,255),2,cv2.LINE_AA);cv2.circle(canvas,B,2,(60,230,60),-1,cv2.LINE_AA);cv2.line(canvas,A,B,(0,50,255),1,cv2.LINE_AA)
        cv2.putText(canvas,k+' | observed yellow / reopened Blender green',(12,26),cv2.FONT_HERSHEY_SIMPLEX,.55,(255,255,255),1,cv2.LINE_AA)
        if not cv2.imwrite(str(d/(k+'-overlay.jpg')),canvas):raise OSError('overlay write failed')
    (d/'reference.json').write_text(json.dumps({'source':str(source.resolve()),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'holdout_view':r['holdout_view'],'note':'Caller confirms the source corresponds to the holdout camera; no automatic place verification.'},indent=2))
