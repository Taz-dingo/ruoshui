"""Resolve only consistent neighbours, then encode one output per source frame."""
import csv
import subprocess
import sys
from pathlib import Path

import cv2  # pyright: ignore[reportMissingImports]
import numpy as np  # pyright: ignore[reportMissingImports]
from temporal import motion, remap


def read(path):
    image = cv2.imread(str(path))
    if image is None:
        raise FileNotFoundError(path)
    return image,cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)


def resolve(current, neighbours):
    image,gray = current
    total = image.astype(np.float32)
    norm = np.ones_like(gray,dtype=np.float32)
    for (rgb,lum),flow,back in neighbours:
        # Reject disocclusions, fine edges that disagree and high-contrast changes.
        mismatch = np.sum((flow+remap(back,flow))**2,axis=2)
        diff = cv2.absdiff(gray,remap(lum,flow)).astype(np.float32)
        w = .70*np.exp(-mismatch/.45 - (diff/19)**2)
        total += remap(rgb,flow)*w[:,:,None]
        norm += w
    return np.rint(total/norm[:,:,None]).astype('uint8')


def finish(src, dest):
    rows = list(csv.DictReader((src/'timings.csv').read_text().splitlines()))
    start = int(rows[0]['frame'])
    if len(rows)<2 or any(int(r['frame'])!=start+i for i,r in enumerate(rows)):
        raise ValueError('Expected consecutive 24 fps source frames')
    current = read(src/'0000.png')
    h,w = current[1].shape
    dest.mkdir(parents=True,exist_ok=True)
    target = dest/'avenue-24.mp4'
    temp = dest/'encoding.mp4'
    args = ['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}',
            '-r','24','-i','-','-pix_fmt','yuv420p','-c:v','libx264','-preset','slow','-crf','14',
            '-movflags','+faststart',str(temp)]
    previous = []
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        if proc.stdin is None:
            raise RuntimeError('Encoder not connected')
        for i in range(len(rows)):
            upcoming = []
            if i+1 < len(rows):
                nxt = read(src/f'{i+1:04d}.png')
                forward = motion(current[1],nxt[1])
                back = motion(nxt[1],current[1])
                upcoming = [(nxt,forward,back)]
            proc.stdin.write(resolve(current,previous+upcoming).tobytes())
            if upcoming:
                following,flow,inverse = upcoming[0]
                previous = [(current,inverse,flow)]
                current = following
    if proc.returncode:
        raise RuntimeError('Encoder failed')
    check = cv2.VideoCapture(str(temp))
    count = 0
    while check.grab():
        count += 1
    fps = check.get(cv2.CAP_PROP_FPS)
    check.release()
    if count != len(rows) or fps != 24:
        raise ValueError((count,fps))
    temp.replace(target)


if __name__ == '__main__':
    finish(Path(sys.argv[1]),Path(sys.argv[2]))
