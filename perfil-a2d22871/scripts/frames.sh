#!/bin/sh
# usage: frames.sh <video> <outdir> <prefix>
# extracts 1 fps frames (with timestamp) + 6x3 grids
set -e
mkdir -p "$2"
ffmpeg -v error -y -i "$1" -vf "fps=1,scale=540:960,drawtext=text='%{pts\:hms}':x=5:y=5:fontsize=32:fontcolor=yellow:box=1:boxcolor=black" "$2/$3_%02d.png"
ffmpeg -v error -y -i "$1" -vf "fps=1,scale=360:640,drawtext=text='%{pts\:hms}':x=5:y=5:fontsize=28:fontcolor=yellow:box=1:boxcolor=black,tile=6x3" "$2/$3_grid%d.png"
ffprobe -v error -show_entries format=duration:stream=codec_type,width,height,r_frame_rate -of compact "$1"
ffmpeg -hide_banner -i "$1" -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume"
