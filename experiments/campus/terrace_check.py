"""Check only the square sightline; no map, imagery, or controls written to Git."""
import json
from pathlib import Path

import numpy as np  # pyright: ignore[reportMissingImports]

ROOT = Path('outputs/campus/crossyear-landmarks')


def check():
    try:
        fit = json.loads((ROOT/'transform.json').read_text())
        anchors = json.loads((ROOT/'landmarks.json').read_text())
    except (ValueError, OSError) as exc:
        raise RuntimeError('Expected local crossyear-landmarks pilot') from exc
    rotation = np.asarray(fit['rotation'])
    if not np.allclose(rotation.T @ rotation, np.eye(3)) or np.linalg.det(rotation) < 0:
        raise ValueError('Expected proper rotation')
    # The reviewed roles in transform override the original landmark proposal.
    links = {row['name']: row for row in anchors}
    for role in ('fit','held_out'):
        errors = []
        for row in fit['landmarks']:
            if row['role'] != role:
                continue
            a = links[row['name']]
            mapped = fit['scale'] * np.asarray(a['point2023']) @ rotation + fit['translation_m']
            errors.append(np.linalg.norm(mapped - a['point2025_local_m']))
        print(role,len(errors),'RMS',round(float(np.mean(np.square(errors))**.5),3))
    print('Flag anchor',links['flag_base']['point2025_local_m'])
    regions = {'terrace': (145,155,-47,-37), 'south roof': (105,166,-124,-106),
               'raised core': (134,146,-121,-106), 'near dark roof': (190,234,-82,-66),
               'far dark roof': (190,234,-120,-96)}
    for name in ('2023-aligned','2025-local'):
        with (ROOT/f'{name}.ply').open() as stream:
            for line in stream:
                if line.strip() == 'end_header':
                    break
            x,y,z = np.loadtxt(stream,usecols=(0,1,2)).T
        print(name,len(z),'points: count, Z p50 / p75 / p90 (m)')
        for label,(xmin,xmax,ymin,ymax) in regions.items():
            subset = z[(x>=xmin)&(x<xmax)&(y>ymin)&(y<ymax)]
            print(label,len(subset),np.percentile(subset,[50,75,90]).round(2))


if __name__ == '__main__':
    check()
