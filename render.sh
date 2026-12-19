#!/bin/bash
set -e
cd motion-studio-disa
python3 studio.py tambah-batch ../batch19.json
python3 pekerja.py github-actions
python3 studio.py status
mkdir -p ../output
find antrean/selesai -type f \( -name '*.mp4' -o -name '*.csv' -o -name '*.txt' -o -name '*.json' \) -exec cp {} ../output/ \;
ls -lh ../output
# trend batch 24 2026-12-19
