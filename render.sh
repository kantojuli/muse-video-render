#!/bin/bash
set -e
mkdir -p output
# 19 motion stock clips, 1920x1080 30fps 8s loopable-ish, ffmpeg lavfi procedural
render() {
  name="$1"; src="$2"; vf="$3"
  ffmpeg -y -f lavfi -i "$src" -t 8 -vf "$vf,scale=1920:1080,fps=30,format=yuv420p" -c:v libx264 -preset medium -b:v 14M -maxrate 16M -bufsize 28M -an "output/${name}.mp4" -loglevel error
  echo "done $name"
}
G="grads=size=1920x1080:rate=30:speed=0.02"
render 01-lunar-new-year-red-lantern-particles "$G:c0=0x7a0c0c:c1=0xd4af37:c2=0x2b0505:c3=0xff6b35" "hue=h='8*sin(2*PI*t/8)'"
render 02-eid-mubarak-crescent-golden-particles "$G:c0=0x06281e:c1=0xd4af37:c2=0x0a3d2c:c3=0xf5e6b8" "hue=h='6*sin(2*PI*t/8)'"
render 03-happy-new-year-2027-kinetic "$G:c0=0x0b1026:c1=0x7b2ff7:c2=0x00d4ff:c3=0xffd700" "drawtext=text='HAPPY NEW YEAR 2027':fontsize=110:fontcolor=white:borderw=3:x=(w-text_w)/2:y=(h-text_h)/2+40*sin(2*PI*t/2)"
render 04-flash-sale-kinetic "$G:c0=0xff2e63:c1=0xff9a3d:c2=0x8e0e3a:c3=0xffe74c" "drawtext=text='FLASH SALE':fontsize=160:fontcolor=white:borderw=4:x=(w-text_w)/2:y=(h-text_h)/2+30*sin(2*PI*t)"
render 05-welcome-kinetic "$G:c0=0x0f3460:c1=0x16a085:c2=0x1a1a2e:c3=0xf5f5f5" "drawtext=text='WELCOME':fontsize=170:fontcolor=white:borderw=3:x=(w-text_w)/2:y=(h-text_h)/2+35*sin(2*PI*t/2)"
render 06-electric-vehicle-charging-rings "mandelbrot=size=1920x1080:rate=30:maxiter=80" "hue=h='t*10'"
render 07-crypto-blockchain-rings "sierpinski=size=1920x1080:rate=30" "hue=h='t*8',eq=saturation=1.4"
render 08-5g-network-rings "cellauto=size=1920x1080:rate=30:rule=30" "hue=h='t*12',eq=saturation=1.5"
render 09-karaoke-audio-waveform "$G:c0=0x12002f:c1=0xff2e97:c2=0x00e5ff:c3=0x7b2ff7" "waveform=mode=column:mirror=1"
render 10-nature-sounds-waveform "$G:c0=0x0b2e1f:c1=0x57cc99:c2=0x22577a:c3=0xc7f9cc" "waveform=mode=column:mirror=1"
render 11-online-course-visualizer "$G:c0=0x14213d:c1=0xfca311:c2=0xffffff:c3=0x4361ee" "waveform=mode=column:mirror=1"
render 12-data-breach-code-rain "life=size=1920x1080:rate=30:life_color=0x00ff41:death_color=0x001100" "eq=saturation=1.3"
render 13-stock-market-data-rain "life=size=1920x1080:rate=30:life_color=0x00d4ff:death_color=0x000a1a" "eq=saturation=1.3"
render 14-lavender-aromatherapy-bubbles "$G:c0=0x5e548e:c1=0xbe95c4:c2=0xe0b1cb:c3=0x9f86c0" "hue=h='10*sin(2*PI*t/8)',gblur=sigma=2"
render 15-aquarium-tropical-bubbles "$G:c0=0x023e8a:c1=0x00b4d8:c2=0x90e0ef:c3=0xff9e6d" "hue=h='8*sin(2*PI*t/8)',gblur=sigma=2"
render 16-product-launch-countdown "$G:c0=0x111111:c1=0xe63946:c2=0xf1fa8c:c3=0x457b9d" "drawtext=text='%{eif\\:8-t\\:d}':fontsize=300:fontcolor=white:borderw=5:x=(w-text_w)/2:y=(h-text_h)/2"
render 17-flash-sale-countdown "$G:c0=0x3a0ca3:c1=0xf72585:c2=0xffbe0b:c3=0x4361ee" "drawtext=text='%{eif\\:8-t\\:d}':fontsize=300:fontcolor=white:borderw=5:x=(w-text_w)/2:y=(h-text_h)/2"
render 18-cherry-blossom-spring-particles "$G:c0=0xffc8dd:c1=0xffafcc:c2=0xbde0fe:c3=0xa2d2ff" "hue=h='6*sin(2*PI*t/8)',gblur=sigma=2"
render 19-game-start-kinetic "$G:c0=0x0d0221:c1=0x00ff9d:c2=0xff2975:c3=0x08f7fe" "drawtext=text='GAME START':fontsize=150:fontcolor=white:borderw=4:x=(w-text_w)/2:y=(h-text_h)/2+30*sin(2*PI*t)"
ls -lh output
