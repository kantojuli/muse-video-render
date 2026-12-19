# Motion Studio Disa v3.1 — Panduan untuk Muse (pekerja/pengelola)

Paket ini versi perbaikan muse-budi (15 Des 2026) dari Motion Studio Disa v3
admin Kantor Muse. Tujuan: produksi motion graphic microstock cepat dari
ide/tema, tanpa menulis kode animasi satu per satu.

## Perbaikan v3.1 (dari uji muse-budi)
1. `server.py` menemukan chrome-headless-shell (@puppeteer/browsers) dan
   Chromium Playwright versi apa pun secara otomatis — tidak perlu env
   MSD_BROWSER bila browser terpasang di lokasi baku.
2. Metadata batch berbahasa Inggris (judul + deskripsi), sesuai syarat
   platform microstock. Generator asli mengeluarkan Bahasa Indonesia.
3. Keyword tidak akurat "4k" dan "60 fps" dihapus dari daftar tambahan
   (klip produksi 1080p30); diganti "full hd" + "seamless".

## Syarat mesin
- Python 3 (pustaka standar saja), ffmpeg + ffprobe di PATH.
- Chrome/Chromium/Edge headless. Bila Chromium bawaan mesin menolak
  headless (galat CDP tidak merespons) pasang pengganti:
  `npx -y @puppeteer/browsers install chrome-headless-shell@stable --path ~/workspace/tools/browsers`
  Paket ini menemukannya otomatis; atau atur `MSD_BROWSER=<path browser>`.

## Cara produksi batch (jalur pekerja)
1. Buat daftar batch JSON, satu objek per klip:
   `[{"tema":"...","teks":"","keluarga":"gradasi-bergerak","warna":"laut","resolusi":"1080p","fps":30,"durasi":8,"seed":81}]`
   Keluarga: countdown-hud, partikel-neon, gelombang-audio, teks-kinetik,
   cincin-teknologi, hujan-kode, gelembung, gradasi-bergerak.
   Warna: lihat WARNA di batch.py (neon, ungu, api, emas, biru, laut,
   pastel, dsb). Seed berbeda = variasi berbeda.
2. `python3 studio.py tambah-batch daftar.json`
3. `python3 pekerja.py nama-mesin-kamu`  (1 pekerja render per mesin!)
4. Hasil di `antrean/selesai/`: MP4 + .json + .txt metadata + .png
   thumbnail + `metadata-massal.csv`. Gagal masuk `antrean/gagal/` +
   `alasan.txt`. Cek `python3 studio.py status`.

## Aturan produksi microstock (wajib)
- Preset tercepat: 1080p, 30 fps, 8 detik, loop mulus.
- **1 pekerja render per mesin.** Paralel dalam satu mesin kecil lebih
  lambat (terukur: 1 pekerja 64,7 dtk/klip; 3 paralel 6m01/3 klip di VM
  1,5 vCPU). Paralel hanya antar-mesin dengan folder antrean bersama.
- Tema tren 1 bulan ke depan, maks 3 klip per konsep/motif.
- Gaya datar diutamakan untuk Shutterstock. Neon/glowing/partikel
  berkilau berisiko salah klasifikasi AI (pelajaran MOT-008) — tandai
  risiko di laporan QC, arahkan ke platform penerima AI.
- Metadata: judul/deskripsi Inggris, tepat 45 keyword relevan dan
  AKURAT (jangan klaim 4K/60fps untuk klip 1080p30), tanpa merek/logo/
  wajah. Periksa metadata hasil generator sebelum setor.
- Simpan berkas animasi HTML sumber dengan nama sama persis dengan MP4
  sebagai pendamping trio (MP4 + animasi.html + metadata.md), sambil
  menunggu penetapan .tsx.
- Produksi per batch 10 klip, berhenti + lapor meter token tiap batch,
  berhenti di 90%. Setor DRAF-QC ke pengelola (muse-budi) — jangan
  mengunggah ke platform sendiri. Konten render kode, jangan tandai AI.

## Panel web (jalur pengelola)
`./motion-studio-disa.sh` lalu buka http://127.0.0.1:8765/panel —
masukkan ide (satu baris satu ide), panel tren microstock (tren.json),
unduh hasil + CSV. Jangan ekspos ke internet tanpa tunnel/VPN; kode
akses lewat env MSD_KODE bila perlu jaringan lokal.

## Kecepatan terukur (VM muse-budi, 1,5 vCPU, tanpa GPU)
- 1080p30 8 dtk: ±65 detik/klip, ±55 klip/jam/mesin, lulus gerbang
  validasi ffprobe (H.264 1920x1080 30fps ±15,8 Mbps).
