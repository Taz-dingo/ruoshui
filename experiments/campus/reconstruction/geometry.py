"""Small deterministic camera/landmark solver. Coordinates are supplied by caller.
OpenCV convention: camera X right, Y down, Z forward; R,t map world to camera.
No claim of metric scale or historical correctness from reprojection alone.
"""
import argparse,json,itertools
from pathlib import Path
import cv2
import numpy as np

def arr(a,shape=None):
    a=np.asarray(a,dtype=np.float64)
    if (shape is not None and a.shape!=shape) or not np.isfinite(a).all():raise ValueError("invalid numeric shape/value")
    return a

def intr(c):
    K=arr(c["K"],(3,3));D=arr(c.get("D",[0,0,0,0])).reshape(-1)
    if min(K[0,0],K[1,1])<=0 or len(D) not in (4,5,8,12,14) or not np.allclose(K[2],[0,0,1]):raise ValueError("invalid intrinsics")
    return K,D

def stats(e):
    e=arr(e)
    if not len(e):return None
    return {"count":len(e),"median_px":float(np.median(e)),"p90_px":float(np.percentile(e,90)),"rms_px":float(np.sqrt(np.mean(e**2))),"max_px":float(e.max())}

def project(X,R,t,K,D):
    X=arr(X).reshape(-1,3);R=arr(R,(3,3));t=arr(t).reshape(3)
    uv=cv2.projectPoints(X,cv2.Rodrigues(R)[0],t,K,D)[0].reshape(-1,2)
    return uv,(X@R.T+t)[:,2]

def check_rotation(R):
    if not np.allclose(R@R.T,np.eye(3),atol=1e-6) or not np.isclose(np.linalg.det(R),1,atol=1e-6):raise ValueError("rotation must be proper orthonormal")

def fit_pose(case):
    if not case.get("frame") or not case.get("source"):raise ValueError("frame and source required")
    K,D=intr(case["camera"]); rows=case["observations"]
    if len({r["id"] for r in rows})!=len(rows):raise ValueError("duplicate landmark id")
    if any(r["role"] not in ("fit","holdout") for r in rows):raise ValueError("unknown role")
    X=arr([r["xyz"] for r in rows],(len(rows),3));uv=arr([r["uv"] for r in rows],(len(rows),2))
    tr=np.array([i for i,r in enumerate(rows) if r["role"]=="fit"],int);te=np.array([i for i,r in enumerate(rows) if r["role"]=="holdout"],int)
    if len(tr)<6 or len(te)<3:raise ValueError("need >=6 fit and >=3 held-out landmarks")
    origin=X[tr].mean(0); Y=X-origin
    s=np.linalg.svd(Y[tr],compute_uv=False);spatial=float(s[-1]/max(s[0],1e-12))
    if spatial<1e-4:raise ValueError("degenerate or near-planar 3D controls; supply depth-distributed anchors")
    size=arr(case["camera"]["size"],(2,))
    if min(size)<=0 or np.any(uv<0) or np.any(uv>=size):raise ValueError("observations outside declared image")
    spread=np.ptp(uv[tr],axis=0)/size
    if min(spread)<.08:raise ValueError("image controls clustered")
    threshold=float(case.get("max_holdout_p90_px",3))
    if not np.isfinite(threshold) or threshold<=0:raise ValueError("positive threshold required")
    cv2.setRNGSeed(7)
    ok,rv,tv,ii=cv2.solvePnPRansac(Y[tr],uv[tr],K,D,iterationsCount=1000,reprojectionError=threshold,confidence=.999,flags=cv2.SOLVEPNP_EPNP)
    if not ok or ii is None or len(ii)<6:raise ValueError("PnP insufficient inliers")
    it=tr[ii.ravel()];rv,tv=cv2.solvePnPRefineLM(Y[it],uv[it],K,D,rv,tv)
    R=cv2.Rodrigues(rv)[0];t=tv.ravel()-R@origin
    pred,depth=project(X,R,t,K,D);e=np.linalg.norm(pred-uv,axis=1)
    ft,ht=stats(e[tr]),stats(e[te]);flags=[]
    if np.any(depth<=0):flags.append("points_behind_camera")
    if len(it)/len(tr)<.70:flags.append("low_inlier_ratio")
    if ht["p90_px"]>threshold:flags.append("holdout_p90_exceeded")
    return {"frame":case["frame"],"source":case["source"],"camera":case["camera"],"status":"review_required" if flags else "projection_gate_pass","flags":flags,"R":R.tolist(),"t":t.tolist(),"center":(-R.T@t).tolist(),"blender_rotation_camera_to_world":(R.T@np.diag([1,-1,-1])).tolist(),"fit":ft,"holdout":ht,"inliers":len(it),"fit_count":len(tr),"inlier_ratio":len(it)/len(tr),"control_spread_fraction":spread.tolist(),"control_depth_singular_ratio":spatial,"threshold_p90_px":threshold,"residuals":[{"id":r["id"],"role":r["role"],"uv":r["uv"],"projected":pred[i].tolist(),"error_px":float(e[i]),"depth":float(depth[i])} for i,r in enumerate(rows)]}

def triangulate(case):
    if not case.get("frame") or not case.get("source"):raise ValueError("frame and source required")
    rows=case["observations"]
    if any(r["role"] not in ("fit","holdout") for r in rows):raise ValueError("unknown role")
    if len({r["id"] for r in rows})!=len(rows):raise ValueError("duplicate camera id")
    tr=[r for r in rows if r["role"]=="fit"];te=[r for r in rows if r["role"]=="holdout"]
    if len(tr)<2 or len(te)<1:raise ValueError("need two fit views and one held-out view")
    cams={};A=[];rays=[]
    for r in rows:
        c=r["camera"];K,D=intr(c);R=arr(c["R"],(3,3));check_rotation(R);t=arr(c["t"],(3,));uv=arr(r["uv"],(2,));size=arr(c["size"],(2,))
        if np.any(uv<0) or np.any(uv>=size):raise ValueError("observations outside declared image")
        q=cv2.undistortPoints(uv.reshape(1,1,2),K,D).reshape(2);P=np.column_stack((R,t))
        cams[r["id"]]=(K,D,R,t,uv)
        if r["role"]=="fit":
            A.extend([q[0]*P[2]-P[0],q[1]*P[2]-P[1]])
            ray=R.T@np.r_[q,1.];rays.append(ray/np.linalg.norm(ray))
    ang=max(float(np.degrees(np.arccos(np.clip(abs(a@b),0,1)))) for a,b in itertools.combinations(rays,2))
    min_angle=float(case.get("min_ray_angle_deg",2))
    if not np.isfinite(min_angle) or min_angle<=0:raise ValueError("positive minimum ray angle required")
    if ang<min_angle:raise ValueError(f"weak ray intersection angle {ang:.3f}deg")
    _,_,V=np.linalg.svd(A);h=V[-1]
    if abs(h[3])<1e-12:raise ValueError("point at infinity")
    X=h[:3]/h[3];res=[];flags=[]
    for r in rows:
        K,D,R,t,uv=cams[r["id"]];pr,z=project(X,R,t,K,D);e=float(np.linalg.norm(pr[0]-uv));res.append({"id":r["id"],"role":r["role"],"uv":uv.tolist(),"projected":pr[0].tolist(),"depth":float(z[0]),"error_px":e})
    if any(r["depth"]<=0 for r in res):flags.append("point_behind_camera")
    ft=stats([r["error_px"] for r in res if r["role"]=="fit"]);ht=stats([r["error_px"] for r in res if r["role"]=="holdout"])
    threshold=float(case.get("max_holdout_p90_px",5))
    if not np.isfinite(threshold) or threshold<=0:raise ValueError("positive threshold required")
    if max(ft["p90_px"],ht["p90_px"])>threshold:flags.append("projection_error_exceeded")
    return {"frame":case["frame"],"source":case["source"],"xyz":X.tolist(),"status":"review_required" if flags else "projection_gate_pass","flags":flags,"max_fit_ray_angle_deg":ang,"min_ray_angle_deg":min_angle,"threshold_p90_px":threshold,"fit":ft,"holdout":ht,"residuals":res}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["pose","triangulate"]);p.add_argument("input",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    if a.output.exists():p.error("output already exists; choose a new path")
    try:r=(fit_pose if a.mode=="pose" else triangulate)(json.loads(a.input.read_text()))
    except (ValueError,KeyError,cv2.error) as e:r={"status":"insufficient_or_invalid_evidence","reason":str(e)}
    a.output.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n");print(r["status"]);raise SystemExit(0 if r["status"]=="projection_gate_pass" else 2)
