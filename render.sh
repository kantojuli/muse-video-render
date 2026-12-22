#!/bin/bash
set -e
mkdir -p output work
cd work
cat > dl.txt <<'DL'
https://muse.ai/files/1363963986800594/1801617787592512/x7ll2uqvwbvpy0riue7ogjxn/f03-loop.mp4 f03-loop.mp4
https://muse.ai/files/1363963986800594/1162038319871259/auygdqupist6k5vsnun26udv/f03-audio.m4a f03-audio.m4a
https://muse.ai/files/1363963986800594/3062295954125513/umopdr1l7u7qofseqm63e9x2/f04-loop.mp4 f04-loop.mp4
https://muse.ai/files/1363963986800594/1225119439949626/1j3tqd1g9ky2ay1p5tnp4dfg/f04-audio.m4a f04-audio.m4a
https://muse.ai/files/1363963986800594/1184313074178242/vd4pdk3dof4t8vs107rc8spq/f05-loop.mp4 f05-loop.mp4
https://muse.ai/files/1363963986800594/2161071161204948/t8gh37nj6poeh6dvz6xwu5za/f05-audio.m4a f05-audio.m4a
https://muse.ai/files/1363963986800594/1204823115443647/cev8iu03pee6iiaml4cazmhr/f06-loop.mp4 f06-loop.mp4
https://muse.ai/files/1363963986800594/1163891203020626/7raztj5fs7tb1q9imz1st1pj/f06-audio.m4a f06-audio.m4a
https://muse.ai/files/1363963986800594/1812759526448740/pby9qffghjouiwk6oh0f1jn6/f07-loop.mp4 f07-loop.mp4
https://muse.ai/files/1363963986800594/1488217162731943/34vou24wiolap63egokjc4xn/f07-audio.m4a f07-audio.m4a
https://muse.ai/files/1363963986800594/1904969760700872/4ku2f00gdsptbxpm7oq79dqa/f08-loop.mp4 f08-loop.mp4
https://muse.ai/files/1363963986800594/1156383403892402/8gx5oprwrn37od9mwm363eoo/f08-audio.m4a f08-audio.m4a
https://muse.ai/files/1363963986800594/1179022474494357/o6we6nbanwkav3fns8cykbr1/f09-loop.mp4 f09-loop.mp4
https://muse.ai/files/1363963986800594/1736045171477239/ajd4kw6b43x7kfbqenyr3ro4/f09-audio.m4a f09-audio.m4a
https://muse.ai/files/1363963986800594/1449834556909200/2oxyz8ooj2t1rse1v8oz48kz/f10-loop.mp4 f10-loop.mp4
https://muse.ai/files/1363963986800594/1696499555501996/iw0k86a51e728akayz6cpvu8/f10-audio.m4a f10-audio.m4a
https://muse.ai/files/1363963986800594/2956131908095153/dz42n9o7ntjscwsxg1ji2f8v/f11-loop.mp4 f11-loop.mp4
https://muse.ai/files/1363963986800594/2586022995498926/6u5r0u5btn8ir050o0mxggwe/f11-audio.m4a f11-audio.m4a
DL
cat dl.txt | xargs -P 6 -n 2 sh -c 'curl -sfL "$0" -o "$1"'
ls -lh
cat > jobs.txt <<'JB'
f03 3814.229
f04 3840.778
f05 3854.634
f06 3762.875
f07 3825.386
f08 3829.696
f09 3672.981
f10 3809.92
f11 3754.058
JB
encode_one() {
  i=$1; d=$2
  ffmpeg -y -v error -stream_loop -1 -i $i-loop.mp4 -i $i-audio.m4a -t $d -map 0:v -map 1:a -c:v libx264 -preset veryfast -profile:v high -pix_fmt yuv420p -r 24 -b:v 3200k -minrate 3200k -maxrate 3200k -bufsize 6400k -g 48 -keyint_min 48 -sc_threshold 0 -x264-params nal-hrd=cbr:force-cfr=1 -threads 2 -c:a copy -movflags +faststart ../output/$i.mp4
  sz=$(stat -c%s ../output/$i.mp4); echo "DONE $i $sz"; [ "$sz" -gt 1200000000 ] || { echo "FAIL $i ukuran $sz di bawah lantai bitrate"; exit 1; }
}
export -f encode_one
cat jobs.txt | xargs -P 3 -n 2 bash -c 'encode_one "$0" "$1"'
cd ..
for f in output/f*.mp4; do echo "== $f"; ffprobe -v error -show_entries stream=codec_name,width,height,avg_frame_rate,bit_rate -show_entries format=duration,size -of csv "$f"; done
ls -lh output
