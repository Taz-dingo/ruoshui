"""Read the existing name index, local 2021 OSM ways and joint-frame sparse points.

The derived file is local-only. © OpenStreetMap contributors, ODbL 1.0.
"""
import csv
import json
from pathlib import Path

import cv2  # pyright: ignore[reportMissingImports]
import numpy as np  # pyright: ignore[reportMissingImports]
from defusedxml import ElementTree as ET  # pyright: ignore[reportMissingImports]

ROOT = Path('outputs/campus')
OUT = ROOT/'massing-227'


def load_field(path,key):
    try:
        with path.open() as stream:
            return json.load(stream)[key]
    except (OSError,ValueError,KeyError) as exc:
        raise RuntimeError(f'Expected {key} in {path}') from exc


def gps_transform():
    with Path('outputs/library/photos.csv').open() as stream:
        rows = {r['file'].replace('MEDIA/DJI_', '_').replace('.JPG','.jpg'):r for r in csv.DictReader(stream)}
    poses = load_field(ROOT/'joint/cameras.json','poses')
    # Do not use the annotated mosaic pixels as joint-frame coordinates.
    def metres(lon,lat):
        return np.array([(float(lon)-119.975)*94680,(float(lat)-31.82)*110890])
    gps = np.array([metres(rows[key]['lon'],rows[key]['lat']) for key in poses])
    centers = np.array([c['center'][:2] for c in poses.values()])
    a,b = gps-gps.mean(0),centers-centers.mean(0)
    u,_,vt = np.linalg.svd(a.T@b)
    basis = u@vt
    rms = float(np.sqrt(np.mean(np.sum((a@basis-b)**2,axis=1))))
    if rms>4 or np.linalg.det(basis)<0:
        raise ValueError('Inconsistent GPS frame')
    offset = centers.mean(0)-gps.mean(0)@basis
    return lambda lon,lat: metres(lon,lat)@basis+offset, rms


def estimate(poly,xyz):
    # Evidence for a horizontal band, not automatic classification as a roof.
    x,y,z = xyz.T
    lo,hi = poly.min(0),poly.max(0)
    roi = (x>lo[0])&(x<hi[0])&(y>lo[1])&(y<hi[1])&(z>4)&(z<50)
    contour = poly.astype('float32')
    inside = np.array([pt for pt in xyz[roi] if cv2.pointPolygonTest(contour,tuple(pt[:2]),True)>1.2])
    if len(inside)<18:
        return None,len(inside)
    # A 1.5 m sliding band must span the footprint, not a single cluster of leaves.
    levels = inside[:,2]
    band = max((inside[abs(levels-h)<.75] for h in np.arange(5,48,.5)),key=len)
    if len(band)<max(14,.28*len(inside)) or np.any(np.ptp(band[:,:2],axis=0)<.32*(hi-lo)):
        return None,len(band)
    return round(float(np.median(band[:,2]))*2)/2,len(band)


def sampled_way(key,label,poly,sample):
    # Keep the named-survey association separate from the height evidence.
    supplied = np.array(sample['local_footprint_xy_m'])[:-1]
    if sample['name']!=label or supplied.shape!=poly.shape:
        raise ValueError(f'Check association for {key}')
    delta = float(np.max(np.linalg.norm(supplied-poly,axis=1)))
    if delta>2:
        raise ValueError(f'Check local frame for {key}: {delta} m')
    bands = sample['elevation_bands']
    # Review mixed bands explicitly; never fit walls or silently promote a ground return.
    targets = {'982362790':22.6, '982362795':9.2, '982362803':20.2}
    band = next((b for b in bands if key not in targets or abs(b['median_z_m']-targets[key])<.6),None)
    value,count = None,0
    if band is not None and band['n']>=20 and band['median_z_m']>4:
        value,count = band['median_z_m'],band['n']
    return {'id':key,'kind':'building','label':label,'xy':supplied.tolist(),
            'band':value,'support':count,
            'source':'227-interior','xy_check_m':round(delta,3),'bands':bands}


def collect():
    project,rms = gps_transform()
    labels = load_field(ROOT/'named-survey/locations.json','labels')
    pilot = ROOT/'campus-sfm-expansion/oblique'
    samples = {r['osm_candidate_way_id']:r for r in load_field(pilot/'building-elevation-samples.json','footprints')}
    points = np.loadtxt(pilot/'local.xyz',usecols=(0,1,2))
    try:
        ground = {r['osm_candidate_way_id']:r['ground_z_interpolation_m'] for r in
                  json.loads((ROOT/'terrain-survey/building-ground-reference.json').read_text())}
    except (OSError,ValueError,KeyError) as exc:
        raise RuntimeError('Missing ground support metadata') from exc
    refs = {way:r['name'] for r in labels if r['status']=='confirmed' for way in r['osm_candidate_way_ids']}
    xml = ET.parse(ROOT/'refs/web-2026-12-14/osm-current-area.osm')
    nodes = {el.attrib['id']:project(el.attrib['lon'],el.attrib['lat']) for el in xml.findall('node')}
    ways = []
    for el in xml.findall('way'):
        key = el.attrib['id']
        # Reviewed way ranges: skip the residential blocks across the southern boundary.
        if not (982362727<=int(key)<=982362805 or 982362820<=int(key)<=982362826):
            continue
        if not el.attrib['timestamp'].startswith('2021-'):
            continue
        tags = {t.attrib['k']:t.attrib['v'] for t in el.findall('tag')}
        kind = 'building' if 'building' in tags else 'road' if 'highway' in tags else tags.get('leisure')
        if not kind:
            continue
        poly = np.array([nodes[n.attrib['ref']] for n in el.findall('nd')])
        if kind!='road':
            if not np.array_equal(poly[0],poly[-1]):
                raise ValueError(f'Open way {key}')
            poly = poly[:-1]
        if key in samples:
            ways.append({**sampled_way(key,refs[key],poly,samples[key]),'ground_reference':ground[key]})
            continue
        height,count = estimate(poly,points) if kind=='building' else (None,0)
        ways.append({'id':key,'kind':kind,'label':refs.get(key,''),'xy':poly.round(2).tolist(),
                     'band':height,'support':count,'source':'227-screen' if height else 'placeholder'})
    missing = refs.keys()-{w['id'] for w in ways}
    if set(samples)!=set(refs):
        raise ValueError('Review named footprint IDs against the local samples')
    if missing:
        raise ValueError(f'Review new candidate ways: {missing}')
    OUT.mkdir(exist_ok=True,parents=True)
    result = {'attribution':'© OpenStreetMap contributors, ODbL 1.0','gps_rms':rms,'ways':ways}
    (OUT/'footprints.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print('Local GPS alignment RMS',round(rms,2),'m;',len(ways),'ways')
    for w in ways:
        if w['kind']=='building':
            print(w['id'],w['label'],w['band'],w['support'])


if __name__=='__main__':
    collect()
