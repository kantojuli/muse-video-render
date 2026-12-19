#!/bin/bash
set -e
mkdir -p output work
base64 -d input/track.b64 > work/track.mp3
base64 -d input/frame.b64 > work/frame.jpg
ffmpeg -y -loop 1 -framerate 30 -i work/frame.jpg -stream_loop -1 -i work/track.mp3 -t 3600 -vf "scale=2048:1152,crop=1920:1080:x='64+64*sin(t/600)':y=36,format=yuv420p" -c:v libx264 -preset veryfast -crf 20 -tune stillimage -r 30 -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart output/copper-haze-footsteps-1hour-1080p.mp4
ffmpeg -y -loop 1 -framerate 30 -i work/frame.jpg -i work/track.mp3 -t 40 -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,format=yuv420p" -c:v libx264 -preset veryfast -crf 20 -r 30 -c:a aac -b:a 192k -ar 48000 -ac 2 output/copper-haze-footsteps-shorts.mp4
ffprobe -v error -show_entries stream=codec_name,width,height -show_entries format=duration,size -of default=noprint_wrappers=1 output/copper-haze-footsteps-1hour-1080p.mp4
ls -lh output
