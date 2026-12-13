"""Check the square's centre and scale on five original plates, in joint-SfM metres."""
import json
import sys
from pathlib import Path

import cv2  # pyright: ignore[reportMissingImports]
import numpy as np  # pyright: ignore[reportMissingImports]

VIEWS = ('101_0270','101_0795','102_0572','102_0329','102_0069')


def check(root, run):
    try:
        solve = json.loads((run/'cameras.json').read_text())
    except (OSError,ValueError) as exc:
        raise RuntimeError('Run library/check_sfm.py on the joint model first') from exc
    lines = (run/'model/cameras.txt').read_text().splitlines()
    camera, = [line.split() for line in lines if line and not line.startswith('#')]
    if camera[1:4] != ['SIMPLE_RADIAL','1280','960']:
        raise ValueError('Expected a 1280x960 SIMPLE_RADIAL model')
    f,cx,cy,k = map(float,camera[4:])
    x,y,z = np.loadtxt(run/'local.xyz').T
    # Read by hand at the cross of the stair flights, not the centroid of the lawn.
    centre = np.array([150.,-42.])
    dist = np.maximum(abs(x-centre[0]),abs(y-centre[1]))
    ground = z[(dist>5.2)&(dist<8)]
    deck = z[dist<2.7]
    if len(ground)<15 or len(deck)<8:
        raise ValueError('Too few local ground / deck observations')
    base = np.median(ground)
    print('Sample counts and heights (m), paving / deck:',len(ground),base,len(deck),np.median(deck))
    print('Approximate elevation difference:',np.median(deck)-base)
    # 32 m across, 20 pixels per metre. Reproject the paving plane only.
    v,u = np.mgrid[0:640,0:640]
    plane = np.stack([centre[0]+(u-320)/20,centre[1]-(v-320)/20,v*0+base],axis=2)
    board = []
    for key in VIEWS:
        pose = solve['poses'][key+'.jpg']
        xyz = (plane-pose['center']) @ pose['rotation']
        uv = xyz[:,:,:2] / -xyz[:,:,2,None]
        uv *= 1+k*np.sum(uv**2,axis=2,keepdims=True)
        coords = (uv*[f,-f]+[cx,cy])*3.125
        path = root/(key.replace('_','MEDIA/DJI_')+'.JPG')
        photo = cv2.imread(str(path))
        if photo is None or photo.shape[:2] != (3000,4000):
            raise ValueError(path)
        rectified = cv2.remap(photo,coords.astype('float32'),None,cv2.INTER_LINEAR)
        board.append(rectified)
    median = np.median(np.stack(board),axis=0).astype('uint8')
    for radius in (52,95,160):
        cv2.rectangle(median,(320-radius,320-radius),(320+radius,320+radius),(0,220,255),1)
    cv2.drawMarker(median,(320,320),(0,220,255),cv2.MARKER_CROSS,15,2)
    board.append(median)
    proof = np.vstack((np.hstack(board[:3]),np.hstack(board[3:])))
    if not cv2.imwrite(str(run/'square.jpg'),proof):
        raise OSError('Cannot save square proof')


if __name__ == '__main__':
    check(Path(sys.argv[1]),Path(sys.argv[2]))
