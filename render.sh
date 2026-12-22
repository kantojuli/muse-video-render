#!/bin/bash
set -e
mkdir -p output
cd motion-studio-disa
rm -rf antrean
python3 studio.py tambah-batch ../input/batch60.json
python3 studio.py pekerja 3
python3 studio.py status || true
ls antrean/gagal || true
cp antrean/selesai/*.mp4 ../output/ 2>/dev/null || true
cp antrean/selesai/*.json ../output/ 2>/dev/null || true
cp antrean/selesai/*.txt ../output/ 2>/dev/null || true
cp antrean/selesai/*.csv ../output/ 2>/dev/null || true
cp antrean/selesai/*.png ../output/ 2>/dev/null || true
cd ..
echo "MP4 count: $(ls output/*.mp4 2>/dev/null | wc -l)"
ls -lh output | head -20
