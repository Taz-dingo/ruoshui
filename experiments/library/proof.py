"""Overlay the built deck perimeters on undistorted plates (no occlusion test)."""
import json
import sys
from pathlib import Path

import cv2  # pyright: ignore[reportMissingImports]
import numpy as np  # pyright: ignore[reportMissingImports]


def proof(run):
    out = run/'v04'
    try:
        survey = json.loads((run/'cameras.json').read_text())
        decks = json.loads((out/'decks.json').read_text())
    except (OSError, ValueError) as exc:
        raise RuntimeError('Run check_sfm.py and calibrate.py before generating proofs') from exc
    folder = out/'overlay'
    folder.mkdir(exist_ok=True)
    samples = ['101_0330','101_0834','102_0279','102_0007','102_0566']
    pairs = {}
    for name, pose in survey['poses'].items():
        image = cv2.imread(str(run/'plates'/name))
        if image is None or image.shape[:2] != (960, 1280):
            raise ValueError(f'Missing or mismatched undistorted plate for {name}')
        overlay = image.copy()
        pixels = []
        for label, corners in decks.items():
            xyz = (np.array(corners)-pose['center']) @ pose['rotation']
            if np.any(xyz[:, 2] >= 0):
                raise ValueError(f'{name} has points behind camera')
            uv = xyz[:, :2]/(-xyz[:, 2:])*survey['focal_px']*[1,-1]+[640,480]
            pixels.extend(uv)
            color = (0,195,255) if label in ('Entrance roof','Atrium skylight') else (255,255,0)
            cv2.polylines(overlay, [np.rint(uv).astype('int32')], True, color, 1, cv2.LINE_AA)
        if not cv2.imwrite(str(folder/name), overlay, [cv2.IMWRITE_JPEG_QUALITY,95]):
            raise OSError(name)
        key = Path(name).stem
        if key in samples:
            render = cv2.imread(str(out/(key+'.png')))
            if render is None or render.shape != image.shape:
                raise ValueError(f'Missing or mismatched render for {name}')
            u,v = np.rint(np.mean([np.min(pixels,0),np.max(pixels,0)],0)).astype(int)
            x,y = np.clip([u-400,v-310],[0,0],[480,340])
            crop = np.s_[y:y+620,x:x+800]
            pairs[key] = np.hstack([image[crop],overlay[crop],render[crop]])
    sheet = np.vstack([pairs[key] for key in samples])
    if not cv2.imwrite(str(out/'comparison.jpg'),sheet,[cv2.IMWRITE_JPEG_QUALITY,95]):
        raise OSError('comparison.jpg')


if __name__ == '__main__':
    proof(Path(sys.argv[1]))
