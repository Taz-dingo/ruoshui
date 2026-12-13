#!/bin/bash
# 12 fps temporal sample of the 24 fps scene, no interpolated frames.
set -eu
out=outputs/campus/avenue/approach
frames=$(mktemp -d "$out/preview.XXXXXX")
trap 'rm -rf "$frames"' EXIT
blender -b "$out/approach.blend" --python-exit-code 1 --python-expr '
import bpy, sys
s = bpy.context.scene
s.render.resolution_percentage = 50
s.cycles.samples = 6
s.render.use_persistent_data = True
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
for i, frame in enumerate(range(1,385,2)):
    s.frame_set(frame)
    s.render.filepath = f"{sys.argv[-1]}/{i:04d}.png"
    bpy.ops.render.render(write_still=True)
' -- "$frames"
ffmpeg -v error -y -framerate 12 -i "$frames/%04d.png" -c:v libx264 -crf 17 \
  -pix_fmt yuv420p -movflags +faststart "$frames/walk.mp4"
count=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames \
  -of default=nw=1:nk=1 "$frames/walk.mp4")
test "$count" = 192
mv "$frames/walk.mp4" "$out/walk.mp4"
