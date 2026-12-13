"""Approximate ground mosaic in the library SfM frame. Local reference only."""
import csv
import json
import math
import sys
from pathlib import Path

import cv2  # pyright: ignore[reportMissingImports]
import numpy as np  # pyright: ignore[reportMissingImports]
from PIL import Image

OUT = Path('outputs/campus')
LIB = Path('outputs/library')


def mosaic(root):
    with (LIB/'photos.csv').open() as f:
        rows = {r['file'].replace('MEDIA/DJI_', '_').replace('.JPG', '.jpg'): r
                for r in csv.DictReader(f) if r['campus'] == 'True'}
    try:
        poses = json.loads((LIB/'sfm50/cameras.json').read_text())['poses']
    except (OSError, ValueError) as exc:
        raise RuntimeError('Run library survey and sfm50 first') from exc

    def xy(r):
        return np.array([(float(r['lon'])-119.975)*94680, (float(r['lat'])-31.82)*110890])

    gps = np.array([xy(rows[name]) for name in poses])
    centers = np.array([p['center'][:2] for p in poses.values()])
    u, _, vt = np.linalg.svd((gps-gps.mean(0)).T @ (centers-centers.mean(0)))
    basis = u @ vt
    err = (gps-gps.mean(0)) @ basis + centers.mean(0)-centers
    if np.median(np.linalg.norm(err,axis=1)) > 3 or np.linalg.det(basis) < 0:
        raise ValueError('GPS alignment mismatch')
    # 2 pixels per metre. Favour each photo near its principal point.
    canvas = np.zeros((1400,2200,3),np.uint8)
    best = np.zeros(canvas.shape[:2],np.float32)
    yy,xx = np.mgrid[-200:200,-200:200]
    weight = np.exp(-(xx*xx+yy*yy)/26000).astype('float32')
    count = 0
    for name, r in rows.items():
        if float(r['pitch']) > -85 or not 117 < float(r['altitude']) < 123:
            continue
        c = (xy(r)-gps.mean(0)) @ basis+centers.mean(0)
        yaw = math.radians(float(r['yaw']))
        rot = np.array([[math.cos(yaw),-math.sin(yaw)],[-math.sin(yaw),-math.cos(yaw)]]) @ basis
        center = c*[2,-2]+[1000,650]
        mat = rot.T*np.array([[1],[-1]]) * (2*131/721)
        if name in poses:
            pose = poses[name]
            center = np.array(pose['center'][:2])*[2,-2]+[1000,650]
        x,y = np.rint(center).astype(int)
        left,top,right,bottom = max(0,x-200),max(0,y-200),min(x+200,2200),min(y+200,1400)
        if left >= right or top >= bottom:
            continue
        with Image.open(root/r['file']) as im:
            im.draft('RGB',(1000,750))
            rgb = np.array(im.resize((1000,750)))
        warp = np.column_stack((mat, center-[left,top]-mat@[500,375]))
        patch = cv2.warpAffine(rgb,warp,(right-left,bottom-top))
        score = weight[top-y+200:bottom-y+200,left-x+200:right-x+200]
        region = np.s_[top:bottom,left:right]
        use = (score > best[region]) & (patch.max(2)>0)
        canvas[region][use] = patch[use]
        best[region][use] = score[use]
        count += 1
    OUT.mkdir(exist_ok=True,parents=True)
    survey = Image.fromarray(canvas)
    survey.save(OUT/'survey.jpg',quality=95)
    survey.crop((1150,588,1990,830)).save(OUT/'east.jpg',quality=96)
    print('Projected',count,'frames; east/north basis',basis)


if __name__ == '__main__':
    mosaic(Path(sys.argv[1]))
