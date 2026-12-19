#!/bin/bash
set -e
mkdir -p output
ffmpeg -y -f lavfi -i testsrc2=size=1920x1080:rate=30 -f lavfi -i sine=frequency=440 -t 5 -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest output/test-render.mp4
ffprobe -v error -show_entries format=duration,size -of default=noprint_wrappers=1 output/test-render.mp4
