"""Compare v03 roof assumptions to the joint solution. No Blender changes."""
import csv
import json
import math
import sys
from pathlib import Path

import cv2  # pyright: ignore[reportMissingImports]
import numpy as np  # pyright: ignore[reportMissingImports]
from fit import OUT, POINTS


def records(path):
    with path.open() as f:
        for line in f:
            if not line.startswith('#'):
                yield line.split()


def rotation(w, x, y, z):
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                     [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                     [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])


def analyze(run):
    model = run/'model'
    with (OUT/'photos.csv').open() as f:
        gps = {r['file'].replace('MEDIA/DJI_', '_').replace('.JPG', '.jpg'):
               [float(r['lon'])*94680, float(r['lat'])*110890, float(r['altitude'])]
               for r in csv.DictReader(f) if r['campus'] == 'True'}
    cameras = {}
    lines = records(model/'images.txt')
    for row in lines:
        next(lines)  # feature observations
        rot = rotation(*map(float, row[1:5]))
        cameras[row[9]] = (rot, -rot.T @ np.array(row[5:8], float))
    centers = np.array([c for _, c in cameras.values()])
    targets = np.array([gps[name] for name in cameras])
    a, b = centers-centers.mean(0), targets-targets.mean(0)
    # Different flight dates have inconsistent altitude datums. Estimate vertical
    # from the level 114 m pass and only fit scale/heading against GPS XY.
    level = centers[np.abs(targets[:, 2]-114) < 1]
    if len(level) < 6:
        raise ValueError('Insufficient level flight observations')
    nadir, origin = cameras['101_0330.jpg']
    up = np.linalg.svd(level-level.mean(0))[2][-1]
    if up @ nadir[2] > 0:
        up = -up
    angle = math.radians(20.5)
    right = math.cos(angle)*nadir[0]-math.sin(angle)*nadir[1]
    front = np.cross(up, right)
    front /= np.linalg.norm(front)
    basis = np.column_stack([np.cross(front, up), front, up])
    flat = a @ basis[:, :2]
    u, _, vt = np.linalg.svd(flat.T @ b[:, :2])
    align = u @ vt
    scale = np.sum((flat @ align)*b[:, :2]) / np.sum(flat*flat)
    residual = np.linalg.norm(scale*flat @ align-b[:, :2], axis=1)
    print('GPS XY median/max (m)', np.median(residual), residual.max())
    if np.linalg.det(align) < 0 or np.median(residual) > 3:
        raise ValueError('Unreliable horizontal scale')
    points = np.array([r[1:4] for r in records(model/'points3D.txt') if len(r) >= 14 and float(r[7]) < 1.2], float)
    local = (points-origin) @ basis * scale
    # Approximate ground from the forecourt and cross road, excluding the building.
    x, y, z = local.T
    road = z[(x>10) & (x<36) & (y < -25) & (y > -42)]
    print('Ground sample', len(road), np.percentile(road, [10,25,50,75,90]))
    ground = np.median(road)
    if len(road) < 15 or np.percentile(road,75)-np.percentile(road,25) > 2:
        raise ValueError('Check road elevation sample')
    local[:, 2] -= ground
    np.savetxt(run/'local.xyz', local, fmt='%.4f')
    row = next(records(model/'cameras.txt'))
    if row[1:4] != ['SIMPLE_RADIAL','1280','960']:
        raise ValueError('Expected pilot camera')
    f, cx, cy, k = map(float, row[4:])
    K = np.array([[f,0,cx],[0,f,cy],[0,0,1]])
    save_plates(run, cameras, origin, basis, scale, ground, K, k)
    check_roofs(run, local)
    check_corners(run, cameras, origin, basis, scale, ground, K, k)


def save_plates(run, cameras, origin, basis, scale, ground, K, k):
    # Store pinhole cameras with matching undistorted reference plates.
    poses = {}
    plates = run/'plates'
    plates.mkdir(exist_ok=True)
    for name, (rot, center) in cameras.items():
        loc = (center-origin) @ basis * scale
        loc[2] -= ground
        orient = basis.T @ rot.T @ np.diag([1,-1,-1])
        poses[name] = {'center': loc.tolist(), 'rotation': orient.tolist()}
        image = cv2.imread(str(run/'images'/name))
        plate = cv2.undistort(image, K, np.array([k,0.,0.,0.]))
        if not cv2.imwrite(str(plates/name), plate):
            raise OSError(name)
    (run/'cameras.json').write_text(json.dumps({'focal_px': K[0,0], 'poses': poses}))


def check_roofs(run, local):
    x, y, _ = local.T
    # Inset roof regions in the SfM frame, avoiding parapets and the tower.
    regions = [('south',-40,-6,-21,-10,20), ('north',-19,-6,3,10,24),
               ('north_east',6,20,4,11,16), ('east',25,34,-6,7,9), ('core',-4,3,-9,4,28)]
    with (run/'roofs.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['roof','count','p25_m','median_m','p75_m','v03_top_m'])
        for label,left,right,bottom,top_y,old in regions:
            sample = local[(x>left)&(x<right)&(y>bottom)&(y<top_y),2]
            if len(sample) < 10:
                raise ValueError(f'Insufficient roof points: {label}')
            writer.writerow([label,len(sample),*np.percentile(sample,[25,50,75]).round(2),old])


def check_corners(run, cameras, origin, basis, scale, ground, K, k):
    f = K[0,0]
    names = ('101_0330.jpg','101_0834.jpg','102_0279.jpg')
    undo = cv2.getRotationMatrix2D((500,375), 20.5, 1)
    # Re-triangulate manual observations with solved cameras; never feed assumed heights to DLT.
    checks = []
    for top, south, north in POINTS:
        pixels = np.array([undo @ [top[0]+90,top[1]+130,1], south, north])*1.28
        xy = cv2.undistortPoints(pixels, K, np.array([k,0.,0.,0.])).reshape(-1,2)
        projections = []
        for name in names:
            rot, center = cameras[name]
            projections.append(np.column_stack([rot, -rot @ center]))
        proj = np.array(projections)
        system = proj[:,:2] - xy[:,:,None]*proj[:,2:3]
        h = np.linalg.svd(system.reshape(-1,4))[2][-1]
        estimated = proj @ h
        err = np.linalg.norm(estimated[:,:2]/estimated[:,2:]-xy,axis=1)*f
        point = (h[:3]/h[3]-origin) @ basis * scale
        point[2] -= ground
        checks.append([*top, *point.round(2), round(float(max(err)), 2), max(err) <= 5])
    with (run/'corners.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['u','v','v03_m','x_m','y_m','z_m','max_error_px','accepted'])
        writer.writerows(checks)


if __name__ == '__main__':
    analyze(Path(sys.argv[1]))
