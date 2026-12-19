#!/bin/bash
set -e
mkdir -p output
ffmpeg -y -f lavfi -i testsrc2=size=1920x1080:rate=30 -t 5 -c:v libx264 -pix_fmt yuv420p output/test-render.mp4
