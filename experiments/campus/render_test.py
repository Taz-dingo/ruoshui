"""Blender Cycles test strip. Each invocation reads a fresh scene, never saves it."""
import argparse
import csv
import sys
import time
from pathlib import Path

import bpy  # pyright: ignore[reportMissingImports]


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument('directory',type=Path)
    p.add_argument('--device',choices=('CPU','METAL'),required=True)
    p.add_argument('--width',type=int,default=576)
    p.add_argument('--spp',type=int,default=6)
    p.add_argument('--first',type=int,default=49)
    p.add_argument('--count',type=int,default=3)
    p.add_argument('--step',type=int,default=1)
    p.add_argument('--shutter',type=float,default=0.)
    p.add_argument('--raw',action='store_true')
    p.add_argument('--steady',action='store_true')
    p.add_argument('--lock-ev',action='store_true')
    p.add_argument('--camera')
    p.add_argument('--ev',type=float)
    p.add_argument('--photo',action='store_true')
    return p.parse_args(sys.argv[sys.argv.index('--')+1:])


def configure(scene, args):
    pref = bpy.context.preferences.addons['cycles'].preferences
    if args.device == 'METAL':
        pref.compute_device_type = 'METAL'
        pref.refresh_devices()
        for d in pref.devices:
            d.use = d.type == 'METAL'
        if not any(d.use and d.type == 'METAL' for d in pref.devices):
            raise RuntimeError('Metal unavailable')
    scene.cycles.device = 'GPU' if args.device == 'METAL' else 'CPU'
    scene.render.use_persistent_data = True
    scene.render.resolution_x = args.width
    scene.render.resolution_y = round(args.width*(2/3 if args.photo else 9/16))
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.use_motion_blur = args.shutter > 0
    if args.shutter:
        scene.render.motion_blur_shutter = args.shutter
    scene.cycles.samples = args.spp
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = not args.raw
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.frame_set(args.first)
    if args.camera:
        scene.camera = scene.objects[args.camera]
    if args.lock_ev or args.ev is not None:
        ev = scene.view_settings.exposure if args.ev is None else args.ev
        scene.animation_data_clear()
        scene.view_settings.exposure = ev
    if args.steady:
        # Retain original forward motion and tilt, remove lateral and vertical gait only.
        cam = scene.camera
        for frame in range(scene.frame_start,scene.frame_end+1):
            cam.location.y = -36
            cam.location.z = 1.62
            cam.keyframe_insert('location',index=1,frame=frame)
            cam.keyframe_insert('location',index=2,frame=frame)


def render(args):
    s = bpy.context.scene
    configure(s,args)
    args.directory.mkdir(parents=True,exist_ok=False)
    with (args.directory/'timings.csv').open('w',newline='') as f:
        log = csv.writer(f)
        log.writerow(['frame','device','width','spp','shutter','oidn','ev','x','y','z','seconds'])
        for i in range(args.count):
            frame = args.first+i*args.step
            s.frame_set(frame)
            s.render.filepath = str((args.directory/f'{i:04d}.png').resolve())
            start = time.perf_counter()
            bpy.ops.render.render(write_still=True)
            elapsed = time.perf_counter()-start
            if not Path(s.render.filepath).is_file():
                raise RuntimeError('Missing render')
            log.writerow([frame,args.device,args.width,args.spp,args.shutter,not args.raw,
                          s.view_settings.exposure,*s.camera.location,round(elapsed,3)])
            f.flush()


if __name__ == '__main__':
    render(arguments())
