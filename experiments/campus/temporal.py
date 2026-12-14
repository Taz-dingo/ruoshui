"""Compare short RGB strips on the same grid. Residuals include parallax/occlusions."""
import csv
import itertools
import sys
from pathlib import Path

import cv2  # pyright: ignore[reportMissingImports]
import numpy as np  # pyright: ignore[reportMissingImports]


def motion(a,b):
    return cv2.calcOpticalFlowFarneback(a,b,None,.5,4,17,4,5,1.2,0)


def remap(image,flow):
    y,x = np.indices(flow.shape[:2],dtype=np.float32)
    return cv2.remap(image,x+flow[:,:,0],y+flow[:,:,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)


def report(path,step):
    times = list(csv.DictReader((path/'timings.csv').read_text().splitlines()))
    frames = []
    for i in range(0,len(times),step):
        frame = cv2.imread(str(path/f'{i:04d}.png'),cv2.IMREAD_GRAYSCALE)
        if frame is None:
            raise FileNotFoundError(i)
        frames.append(cv2.resize(frame,(576,324),interpolation=cv2.INTER_AREA))
    data = []
    for a,b in itertools.pairwise(frames):
        flow = motion(a,b)
        diff = cv2.absdiff(a,remap(b,flow))
        data.append([np.abs(float(b.mean()-a.mean())),np.linalg.norm(flow[:120],axis=2).mean(),
                     diff[:120].mean(),diff[244:].mean(),cv2.Laplacian(a[:120],cv2.CV_32F).std()])
    warm = np.median([float(r['seconds']) for r in times[1:]])
    print(path.name,step,round(warm,2),np.mean(data,axis=0).round(2))


if __name__ == '__main__':
    print('strip stride warm_s [mean_luma_delta canopy_flow_px canopy_MAE road_MAE canopy_laplacian_std]')
    for folder in sys.argv[1:]:
        report(Path(folder),1)
        if Path(folder).name == 'base':
            report(Path(folder),2)
