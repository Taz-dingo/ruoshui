"""Single local entrypoint for Ruoshui evidence/geometry tooling. No source-scene writes."""
import argparse, json, subprocess, sys, hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'outputs'
INDEX=OUT/'references/campus/web-2026-12-14/region-index.json'
def read(p): return json.loads(p.read_text())
def write(p, obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x') as f: json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def display(obj):print(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False))
def relative(p):
    try:return str(p.relative_to(ROOT))
    except ValueError:return str(p)
def status(verify=False):
    result={'current':{},'regions':{},'broken_links':[]}
    for p in sorted((OUT/'current').glob('*')):
        result['current'][p.name]={'target':relative(p.resolve()),'exists':p.exists()}
    for d in sorted((OUT/'regions').iterdir()):
        if not d.is_dir():continue
        c=d/'candidate';r={'candidate':relative(c.resolve()) if c.exists() else None,'versions':[]}
        for v in sorted(d.glob('v[0-9]*')):
            if not v.is_dir():continue
            f=v/'report.json';a=read(f) if f.is_file() else {}
            r['versions'].append({'version':v.name,'status':a.get('status','no_report_status'),'selected':c.exists() and c.resolve()==v.resolve()})
        if c.exists() and (c/'report.json').is_file():
            a=read(c/'report.json');r['selected_status']=a.get('status','no_report_status')
            expected=a.get('candidate_sha256');target=a.get('candidate')
            if verify and not isinstance(expected,str):r['candidate_hash_matches']='not_recorded'
            models=sorted(c.glob('*.blend'))
            if len(models)==1:r['model']=relative(models[0].resolve())
            if verify and isinstance(expected,str) and isinstance(target,str):
                p=Path(target);p=p if p.is_absolute() else ROOT/p
                # Only hash a file inside the selected directory, never arbitrary report paths.
                r['candidate_hash_matches']=p.is_file() and p.resolve().is_relative_to(c.resolve()) and digest(p)==expected
        result['regions'][d.name]=r
    for folder in ('current','regions','references','survey','studies'):
        for p in (OUT/folder).rglob('*'):
            if p.is_symlink() and not p.exists():result['broken_links'].append(relative(p))
    return result
def region(name):
    r=read(INDEX)['regions']
    if name not in r:raise ValueError('unknown region; available: '+', '.join(r))
    d=r[name];return {'region':name,'index':relative(INDEX),'references':d}
def manifest(roots):
    paths=set();missing=[]
    for root in roots:
        if not root.exists():missing.append(str(root));continue
        for p in ([root] if root.is_file() else root.rglob('*')):
            if p.is_file() and p.suffix.lower() in {'.jpg','.jpeg','.png','.heic','.tif','.tiff'}:paths.add(str(p.resolve()))
    if not paths:raise ValueError('no supported images; check roots')
    return [{'path':p} for p in sorted(paths)],missing
def retrieve(manifest_path,output,queries):
    if output.exists() or Path(str(output)+'.errors.json').exists():raise ValueError('output exists')
    # Reuse the previous actual cache; source is now tracked. No second index or database.
    cache=OUT/'studies/geometry-feedback-pilot/retrieval';cache.mkdir(parents=True,exist_ok=True)
    binary=cache/'retrieve-integrated';src=HERE/'retrieve.swift'
    if not binary.exists() or binary.stat().st_mtime_ns<src.stat().st_mtime_ns:
        subprocess.run(['swiftc','-O',str(src),'-o',str(binary)],check=True)
    output.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run([str(binary),str(manifest_path.resolve()),str(output.resolve()),*[str(p.resolve()) for p in queries]],cwd=cache,check=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='mode',required=True)
    a=s.add_parser('status');a.add_argument('--verify-hashes',action='store_true')
    a=s.add_parser('region');a.add_argument('name',nargs='?')
    a=s.add_parser('manifest');a.add_argument('output',type=Path);a.add_argument('roots',type=Path,nargs='+')
    a=s.add_parser('retrieve');a.add_argument('manifest',type=Path);a.add_argument('output',type=Path);a.add_argument('queries',type=Path,nargs='+')
    for name in ('pose','triangulate','fit'):
        a=s.add_parser(name);a.add_argument('input',type=Path);a.add_argument('output',type=Path)
    a=s.add_parser('patch');a.add_argument('input',type=Path);a.add_argument('output_dir',type=Path);a.add_argument('--reference',type=Path,help='actual held-out original photo; undistort and overlay')
    a=s.add_parser('match');a.add_argument('first',type=Path);a.add_argument('second',type=Path);a.add_argument('output',type=Path)
    a=p.parse_args()
    if a.mode=='status':display(status(a.verify_hashes));return
    if a.mode=='region':display(region(a.name) if a.name else list(read(INDEX)['regions']));return
    if a.mode=='manifest':
        rows,missing=manifest(a.roots);write(a.output,rows);display({'images':len(rows),'missing_roots':missing,'note':'RAW/video need explicit extraction'});return
    if a.mode=='retrieve':retrieve(a.manifest,a.output,a.queries);return
    if a.mode=='match':
        from match import compare
        write(a.output,compare(a.first,a.second));return
    from geometry import fit_pose,triangulate
    from solve_case import solve
    case=read(a.input)
    if a.mode=='patch':
        # Only write new private experiment folders, never to a region candidate or production.
        d=a.output_dir.resolve();base=(OUT/'studies').resolve()
        if not d.is_relative_to(base) or d==base:raise ValueError('patch output must be a new directory under outputs/studies')
        result=solve(case)
        if a.reference:
            import cv2
            im=cv2.imread(str(a.reference))
            if im is None or list(im.shape[1::-1])!=result['camera']['size']:raise ValueError('reference image must match holdout camera dimensions')
        d.mkdir(parents=True,exist_ok=False);write(d/'result.json',result)
        subprocess.run(['blender','-b','--factory-startup','--python-exit-code','1','-P',str(HERE/'build_patch.py'),'--',str(d)],check=True)
        subprocess.run(['blender','-b',str(d/'patch.blend'),'--python-exit-code','1','-P',str(HERE/'verify_patch.py'),'--',str(d)],check=True)
        if a.reference:
            from overlay import make_overlay
            make_overlay(a.reference,d)
        display(read(d/'verification.json'));return
    r={'pose':fit_pose,'triangulate':triangulate,'fit':solve}[a.mode](case);write(a.output,r)
    if a.mode=='fit':display([(g['name'],g['status']) for g in r['groups']])
    else:
        print(r['status'])
        if r['status']!='projection_gate_pass':raise SystemExit(2)
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,OSError,subprocess.CalledProcessError) as e:
        print(f'ERROR: {e}',file=sys.stderr);raise SystemExit(2)
