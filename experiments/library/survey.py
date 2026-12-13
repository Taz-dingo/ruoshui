"""Read-only DJI inventory and OBJ height inspection. Run from repository root."""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np  # pyright: ignore[reportMissingImports]  # isolated survey env
from PIL import Image

OUT = Path('outputs/library')


def coordinate(gps, tag):
    if tag not in gps:
        return None
    value = sum(float(x) / 60**i for i, x in enumerate(gps[tag]))
    return value * (-1 if gps[tag - 1] in ('S', 'W') else 1)


def inspect(path, root):
    with Image.open(path) as im:
        exif = im.getexif()
        gps = exif.get_ifd(34853)
        header = im.info.get('exif', b'')
        match = re.search(rb'GimbalDegree\(Y,P,R\):(-?\d+),(-?\d+),(-?\d+)', header)
        angles = [int(v) / 10 for v in match.groups()] if match else [None] * 3
        lat, lon = coordinate(gps, 2), coordinate(gps, 4)
        return {
            'file': str(path.relative_to(root)), 'camera': exif.get(272), 'time': exif.get(306),
            'width': im.width, 'height': im.height, 'lat': lat, 'lon': lon,
            'campus': bool(lat and lon and 31.80 < lat < 31.84 and 119.95 < lon < 120),
            'altitude': float(gps[6]) if 6 in gps else None,
            'yaw': angles[0], 'pitch': angles[1], 'roll': angles[2],
        }


def inventory(root):
    rows = [inspect(p, root) for d in ('101MEDIA', '102MEDIA')
            for p in sorted((root / d).iterdir()) if p.suffix.lower() == '.jpg']
    with (OUT / 'photos.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), Counter((r['camera'], r['width'], r['height'], r['campus']) for r in rows))
    print('Pitch:', Counter(round(r['pitch']) if r['pitch'] is not None else None for r in rows).most_common(12))


def vertices(root, area):
    tiles = sorted((root / 'Capture Model/SchoolModel' / area).rglob('*.obj'))
    blocks = []
    for path in tiles:
        with path.open('rb') as f:
            points = [line[2:] for line in f if line.startswith(b'v ')]
            if points:
                blocks.append(np.loadtxt(points, usecols=(0, 1, 2), ndmin=2))
    xyz = np.vstack(blocks)
    print(area, len(tiles), xyz.shape, np.percentile(xyz, [0, 10, 50, 95, 100], axis=0))
    np.save(OUT / f'{area}.npy', xyz)
    x, y, z = xyz.T
    u, v = np.rint(np.array([x - x.min(), y.max() - y]) * 4).astype(int)
    heights = np.zeros((v.max() + 1, u.max() + 1), dtype=np.uint8)
    np.maximum.at(heights, (v, u), np.clip(30 + 6 * (z - np.percentile(z, 10)), 1, 255).astype('uint8'))
    Image.fromarray(heights).save(OUT / f'{area}.png')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    root = Path(sys.argv[1])
    inventory(root)
    if '--inspect-new-campus' in sys.argv[2:]:
        for area in ('library', 'west_playground'):
            vertices(root, area)
