"""Fit two oblique cameras to the roof sketch. Image coordinates in 1000 x 750 previews."""
import json
from pathlib import Path

import cv2  # pyright: ignore[reportMissingImports]
import numpy as np  # pyright: ignore[reportMissingImports]

OUT = Path('outputs/library')
FOCAL = 694.0  # 24 mm equivalent, 4:3 sensor, 1250 px diagonal
HEIGHT = 120.0  # approximate AGL, not a surveyed elevation


def plan(u, v, z):
    # DJI_0330, rotated clockwise 20.5 degrees and cropped at (90,130).
    scale = (HEIGHT - z) / FOCAL
    return [(u - 410) * scale, (245 - v) * scale, z]


# Roof corner observations: nadir (pixel x,y, assumed roof metres), south, north.
# The two outer tips are held back from pose fitting.
POINTS = [
    ((127, 291, 20), (284, 345), (781, 319)),
    ((428, 379, 20), (480, 421), (607, 230)),
    ((150, 380, 20), (281, 402), (771, 262)),
    ((274, 223, 24), (396, 300), (665, 314)),
    ((427, 159, 24), (501, 275), (554, 327)),
    ((567, 160, 16), (596, 302), (460, 321)),
    ((566, 220, 16), (594, 335), (473, 288)),
    ((635, 184, 9), (645, 338), (416, 314)),
    ((560, 289, 9), (587, 397), (487, 269)),
    ((387, 203, 28), (470, 287), (593, 293)),
    ((445, 203, 28), (508, 290), (552, 285)),
    ((387, 327, 28), (459, 355), (607, 233)),
    ((480, 312, 28), (524, 353), (548, 229)),
    ((37, 315, 16), (218, 362), (849, 328)),
    ((644, 279, 9), (649, 397), (432, 260)),
]


def fit(view):
    world = np.array([plan(*p[0]) for p in POINTS])
    image = np.array([p[view] for p in POINTS], dtype=float)
    k = np.array([[FOCAL, 0, 500], [0, FOCAL, 375], [0, 0, 1]])
    ok, r, t = cv2.solvePnP(world[:-2], image[:-2], k, None)
    if not ok:
        raise ValueError('Camera fit failed')
    projected = cv2.projectPoints(world, r, t, k, None)[0][:, 0]
    errors = np.linalg.norm(projected - image, axis=1)
    rotation = cv2.Rodrigues(r)[0].T
    center = (-rotation @ t).ravel()
    print(view, 'camera', center.round(1), 'errors px', errors.round(1))
    if center[2] < 30 or np.median(errors[:-2]) > 15 or max(errors[-2:]) > 25:
        raise ValueError('Check camera correspondences')
    return {'location': center.tolist(), 'rotation': (rotation @ np.diag([1, -1, -1])).tolist()}


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    poses = {'south': fit(1), 'north': fit(2)}
    (OUT / 'poses.json').write_text(json.dumps(poses, indent=2))
