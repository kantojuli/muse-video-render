#!/bin/bash
set -e
mkdir -p output work
cat input/frame.part* | base64 -d > work/frame.jpg
# Procedural rain + warm pad soundscape, loudness normalized in filter
ffmpeg -y -loop 1 -framerate 30 -i work/frame.jpg -f lavfi -i "anoisesrc=color=brown:amplitude=0.5:seed=42" -f lavfi -i "sine=frequency=196:beep_factor=0" -f lavfi -i "sine=frequency=294:beep_factor=0" -filter_complex "[1:a]lowpass=f=900,volume=0.55[rain];[2:a]volume=0.05,tremolo=f=0.1:d=0.6[pad1];[3:a]volume=0.035,tremolo=f=0.07:d=0.6[pad2];[rain][pad1][pad2]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=7[a]" -map 0:v -map "[a]" -t 3600 -vf "scale=2048:1152,crop=1920:1080:x='64+64*sin(t/600)':y=36,format=yuv420p" -c:v libx264 -preset veryfast -crf 20 -tune stillimage -r 30 -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart output/copper-haze-rain-pines-1hour-1080p.mp4
ffmpeg -y -loop 1 -framerate 30 -i work/frame.jpg -f lavfi -i "anoisesrc=color=brown:amplitude=0.5:seed=42" -filter_complex "[1:a]lowpass=f=900,volume=0.55,loudnorm=I=-14:TP=-1.5:LRA=7[a]" -map 0:v -map "[a]" -t 40 -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,format=yuv420p" -c:v libx264 -preset veryfast -crf 20 -r 30 -c:a aac -b:a 192k -ar 48000 -ac 2 output/copper-haze-rain-pines-shorts.mp4
ffprobe -v error -show_entries stream=codec_name,width,height -show_entries format=duration,size -of default=noprint_wrappers=1 output/copper-haze-rain-pines-1hour-1080p.mp4
ls -lh output
