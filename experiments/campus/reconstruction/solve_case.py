"""Reusable JSON entry point for existing shared-height solver.
Only proposes landmark coordinates; never edits a source scene."""
import argparse,json,sys
from pathlib import Path
import cv2,numpy as np
from fit_plane import fit
def solve(case):
    if not case.get('frame') or not case.get('source'):raise ValueError('frame and source required')
    train=case['fit_views'];test=case['holdout_view']
    if len(train)<2 or len(set(train))!=len(train) or test in train:raise ValueError('need distinct fit and held-out views')
    cameras={}
    for v in [*train,test]:
        c=case['cameras'][v];R=np.array(c['R'],float);t=np.array(c['t'],float);K=np.array(c['K'],float);D=np.array(c['D'],float)
        if R.shape!=(3,3) or t.shape!=(3,) or K.shape!=(3,3) or D.shape not in [(4,),(5,),(8,)]:raise ValueError('invalid camera dimensions')
        if not all(np.isfinite(a).all() for a in (R,t,K,D)) or not np.allclose(R@R.T,np.eye(3),atol=1e-6) or not np.isclose(np.linalg.det(R),1,atol=1e-6) or min(K[0,0],K[1,1])<=0 or not np.allclose(K[2],[0,0,1]):raise ValueError('invalid calibration')
        size=np.array(c['size'],float)
        if size.shape!=(2,) or not np.isfinite(size).all() or min(size)<=0:raise ValueError('invalid image dimensions')
        cameras[v]=(R,t,K,D)
    limit=float(case['max_holdout_px'])
    if not np.isfinite(limit) or limit<=0:raise ValueError('invalid holdout threshold')
    R,t,K,D=cameras[test];c=case['cameras'][test]
    result={'scope':case['source'],'frame':case['frame'],'fit_views':train,'holdout_view':test,'camera':{'size':c['size'],'K':K.tolist(),'D':D.tolist(),'center':(-R.T@t).tolist(),'rotation':(R.T@np.diag([1,-1,-1])).tolist()},'groups':[]}
    names=set()
    for g in case['groups']:
        if g['name'] in names:raise ValueError('duplicate group')
        names.add(g['name']);ids=g['ids'];rows=g['observations']
        if len(ids)!=len(rows) or len(set(ids))!=len(ids) or len(rows)<2:raise ValueError('invalid landmark identities')
        for v in [*train,test]:
            uv=np.array([x[v] for x in rows],float)
            if uv.shape!=(len(rows),2) or not np.isfinite(uv).all() or np.any(uv<0) or np.any(uv>=case['cameras'][v]['size']):raise ValueError('invalid observed pixel')
        raw=np.array([x[test] for x in rows]);und=cv2.undistortPoints(raw.reshape(-1,1,2),K,D,P=K).reshape(-1,2)
        row={'name':g['name'],'ids':ids,'observed_undistorted':und.tolist()}
        for k,shared in [('free',False),('shared',True)]:
            X,e,cond=fit(cameras,rows,train,shared);err=e([test]);pred=cv2.projectPoints(X,cv2.Rodrigues(R)[0],t,K,np.zeros(4))[0].reshape(-1,2)
            row[k]={'xyz':X.tolist(),'predicted_undistorted':pred.tolist(),'holdout_errors_raw_px':err.tolist(),'rms_raw_px':float(np.sqrt(np.mean(err**2))),'max_raw_px':float(max(err))}
        for k in ('free','shared'):
            row[k]['status']='candidate_only' if row[k]['max_raw_px']<=limit else 'rejected'
        row['status']='candidate_only' if any(row[k]['status']=='candidate_only' for k in ('free','shared')) else 'rejected'
        result['groups'].append(row)
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    if a.output.exists():p.error('output already exists')
    a.output.write_text(json.dumps(solve(json.loads(a.input.read_text())),indent=2,allow_nan=False))
