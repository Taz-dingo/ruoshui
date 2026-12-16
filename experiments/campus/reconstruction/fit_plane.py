"""Fit roof corner positions with an explicitly shared height constraint.
Calibrated cameras and corresponding pixels are inputs; no assumptions about
the absolute accuracy of their coordinate frame. No scene modifications.
"""
import numpy as np,cv2
def fit(cameras,observations,fit_views,shared=True):
    # n landmarks, two free XY coordinates each, plus one shared Z or n Zs.
    n=len(observations);m=2*n+(1 if shared else n);A=[];b=[]
    for i,obs in enumerate(observations):
        for v in fit_views:
            R,t,K,D=cameras[v];uv=np.asarray(obs[v],float)
            u=cv2.undistortPoints(uv.reshape(1,1,2),K,D).reshape(2)
            P=np.column_stack([R,t])
            for a in (P[0]-u[0]*P[2],P[1]-u[1]*P[2]):
                row=np.zeros(m);row[2*i:2*i+2]=a[:2];row[2*n+(0 if shared else i)]=a[2];A.append(row);b.append(-a[3])
    A=np.asarray(A);b=np.asarray(b);params,_,rank,s=np.linalg.lstsq(A,b,rcond=None)
    if rank!=m or s[-1]/s[0]<1e-5:raise ValueError("ill-conditioned constraint system")
    def xyz(p):return np.array([[p[2*i],p[2*i+1],p[2*n+(0 if shared else i)]] for i in range(n)])
    def residual(p,views):
        X=xyz(p);out=[]
        for v in views:
            R,t,K,D=cameras[v]
            if np.any((X@R.T+t)[:,2]<=0):raise ValueError("behind camera")
            uv=cv2.projectPoints(X,cv2.Rodrigues(R)[0],t,K,D)[0].reshape(-1,2)
            out.extend((uv-np.array([obs[v] for obs in observations])).ravel())
        return np.asarray(out)
    # DLT initialization followed by deterministic damped Gauss-Newton on pixel residuals.
    for _ in range(20):
        r=residual(params,fit_views);J=np.column_stack([(residual(params+np.eye(m)[j]*1e-4,fit_views)-r)/1e-4 for j in range(m)])
        step=np.linalg.lstsq(np.vstack([J,np.eye(m)*1e-3]),np.r_[-r,np.zeros(m)],rcond=None)[0]
        for a in [1,.5,.25,.125,.0625]:
            q=params+a*step
            if np.linalg.norm(residual(q,fit_views))<=np.linalg.norm(r):params=q;break
        else:break
        if np.linalg.norm(a*step)<1e-7:break
    return xyz(params),lambda views:np.linalg.norm(residual(params,views).reshape(-1,2),axis=1),float(s[0]/s[-1])
