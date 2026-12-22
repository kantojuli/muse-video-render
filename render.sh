#!/bin/bash
set -x
mkdir -p output work && cd work
pip install -q yt-dlp
yt-dlp --no-playlist -F "https://www.youtube.com/watch?v=gKjOeVg_ETQ" | head -n 40
yt-dlp --no-playlist -f "bestaudio[ext=m4a]/bestaudio" -o "audio.%(ext)s" "https://www.youtube.com/watch?v=gKjOeVg_ETQ"
ls -lh
ffprobe -v error -show_entries format=duration,size -of default=noprint_wrappers=1 audio.*
ffmpeg -y -v error -stream_loop -1 -i "https://muse.ai/files/1363963986800594/1801617787592512/x7ll2uqvwbvpy0riue7ogjxn/f03-loop.mp4" -i audio.* -t 60 -map 0:v -map 1:a -c:v libx264 -preset veryfast -pix_fmt yuv420p -r 24 -b:v 3200k -maxrate 4000k -bufsize 8000k -g 48 -keyint_min 48 -sc_threshold 0 -c:a aac -b:a 128k -ar 48000 -ac 2 -movflags +faststart ../output/smoke-f03-60s.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,avg_frame_rate,bit_rate -show_entries format=duration,size -of default=noprint_wrappers=1 ../output/smoke-f03-60s.mp4
