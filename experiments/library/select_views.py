"""Rank the flight by predicted visibility of the library; prepare a bounded SfM run."""
import csv
import math
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path('outputs/library')
PER_DIRECTION = 10
GROUPS = ('top', 'N', 'E', 'S', 'W')
REFERENCE = {'101MEDIA/DJI_0330.JPG', '101MEDIA/DJI_0834.JPG',
             '102MEDIA/DJI_0279.JPG', '102MEDIA/DJI_0007.JPG'}


def rank(row, origin):
    # Use the DJI_0330 nadir frame as the nominal local origin. Footprint and
    # altitude are just retrieval priors, not control points for COLMAP.
    east = (float(row['lon']) - float(origin['lon'])) * 94680
    north = (float(row['lat']) - float(origin['lat'])) * 110890
    yaw, pitch = (math.radians(float(row[k])) for k in ('yaw', 'pitch'))
    group = 'top' if pitch < math.radians(-85) else GROUPS[1 + round(yaw / (math.pi/2)) % 4]
    margin = 0
    for x in (-54, 36):
        for y in (-24, 13):
            # Building long axis runs roughly 13 degrees south of east.
            dx, dy = .975*x+.225*y-east, -.225*x+.975*y-north
            right = dx*math.cos(yaw)-dy*math.sin(yaw)
            forward = dx*math.sin(yaw)+dy*math.cos(yaw)
            down = float(row['altitude'])-17
            depth = forward*math.cos(pitch)-down*math.sin(pitch)
            up = -forward*math.sin(pitch)-down*math.cos(pitch)
            if depth <= 0:
                return group, math.inf
            margin = max(margin, 694/depth*max(abs(right)/500, abs(up)/375))
    return group, margin


def prepare(root, run):
    with (OUT/'photos.csv').open() as f:
        rows = {r['file']: r for r in csv.DictReader(f)}
    origin = rows['101MEDIA/DJI_0330.JPG']
    scores = {name: rank(r, origin) for name, r in rows.items()
              if r['campus'] == 'True' and r['pitch'] and float(r['pitch']) < -45}
    print('Scored', len(scores), 'estimated full coverage', Counter(g for g, m in scores.values() if m <= 1))
    images = run/'images'
    images.mkdir(parents=True, exist_ok=False)
    sheet = Image.new('RGB', (PER_DIRECTION*240, 5*200))
    draw = ImageDraw.Draw(sheet)
    with (run/'views.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['source', 'direction', 'extent', 'selected'])
        for j, group in enumerate(GROUPS):
            names = sorted((p for p in scores if scores[p][0] == group),
                           key=lambda p: (p not in REFERENCE, scores[p][1] +
                                          max(0, float(rows[p]['altitude'])-130)/150))
            for i, name in enumerate(names):
                writer.writerow([name, group, round(scores[name][1], 4), int(i < PER_DIRECTION)])
                if i >= PER_DIRECTION:
                    continue
                label = name.replace('MEDIA/DJI_', '_').split('.')[0]
                with Image.open(root/name) as src:
                    src.draft('RGB', (1280,960))
                    im = src.resize((1280,960), Image.Resampling.LANCZOS)
                im.save(images/f'{label}.jpg', quality=94)
                sheet.paste(im.resize((240,180)), (240*i,200*j))
                draw.text((240*i,200*j+181), f'{group} {label}', fill='white')
    sheet.save(run/'views.jpg', quality=93)


if __name__ == '__main__':
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
