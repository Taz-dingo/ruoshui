"""Local correspondence screening, not proof of same place or metric pose."""
import cv2,numpy as np
def compare(first,second):
    sift=cv2.SIFT_create(nfeatures=4500,contrastThreshold=.025)
    def features(p):
        im=cv2.imread(str(p),cv2.IMREAD_GRAYSCALE)
        if im is None:raise ValueError(f'unreadable image: {p}')
        h,w=im.shape;scale=min(1,1600/max(h,w))
        if scale<1:im=cv2.resize(im,None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA)
        k,d=sift.detectAndCompute(im,None);return k,d,im.shape,scale
    ka,da,sa,sca=features(first);kb,db,sb,scb=features(second)
    r={'first':str(first),'second':str(second),'status':'insufficient_matches','scale':[sca,scb],'reciprocal_matches':0,'scope':'SIFT reciprocal ratio matches and held-out homography; no place or metric validation. Pixel errors in resized second image.'}
    if da is None or db is None or min(len(da),len(db))<2:return r
    bf=cv2.BFMatcher(cv2.NORM_L2)
    def one(a,b):return {m.queryIdx:m.trainIdx for m,n in bf.knnMatch(a,b,k=2) if m.distance<.75*n.distance}
    f,g=one(da,db),one(db,da);pairs=[(i,j) for i,j in f.items() if g.get(j)==i];r['reciprocal_matches']=len(pairs)
    if len(pairs)<12:return r
    x=np.array([ka[i].pt for i,j in pairs]);y=np.array([kb[j].pt for i,j in pairs])
    perm=np.random.default_rng(7).permutation(len(x));tr=perm[:int(.7*len(x))];te=perm[int(.7*len(x)):]
    cv2.setRNGSeed(7);H,inl=cv2.findHomography(x[tr],y[tr],cv2.USAC_MAGSAC,3)
    if H is None:return r
    pred=cv2.perspectiveTransform(x[te].reshape(-1,1,2),H).reshape(-1,2);err=np.linalg.norm(pred-y[te],axis=1);good=err<=3
    r.update(status='homography_dominant_review_baseline' if good.mean()>=.8 else 'correspondences_require_review',fit_inliers=int(inl.sum()),fit_count=len(tr),holdout_count=len(te),holdout_within_3px=int(good.sum()),holdout_median_px=float(np.median(err)),holdout_p90_px=float(np.percentile(err,90)),holdout_matches=[{'first_uv':(x[i]/sca).tolist(),'second_uv':(y[i]/scb).tolist(),'error_resized_px':float(e)} for i,e in zip(te,err)])
    return r
