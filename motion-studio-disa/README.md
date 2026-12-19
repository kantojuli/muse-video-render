# Motion Studio Disa v2

Generator video motion dari **kode animasi HTML** — gratis, tanpa langganan.
Tempel kode animasi, lihat pratinjau langsung, render jadi MP4 sampai
**4K UHD 60 fps**, lengkap dengan **metadata microstock otomatis**
(judul, deskripsi, 45 keyword, kategori). Antarmuka web lokal Bahasa
Indonesia, tema gelap neon. Dibangun dari nol untuk Disa.

## Cara pakai
1. Klik dua kali **MotionStudioDisa.bat** (Windows) atau jalankan
   `./motion-studio-disa.sh` (Linux). Browser membuka
   `http://127.0.0.1:8765` otomatis.
2. Panel kiri **Kode animasi**: tempel HTML animasi lengkap, **Buka file**,
   **Muat contoh** (countdown HUD neon bawaan), atau **Kosongkan**.
   Klik **Terapkan ke pratinjau**.
3. Panel tengah: pratinjau langsung, tombol **Jeda**, slider **Cek render**
   untuk melompat ke waktu tertentu, pilihan resolusi (720p–4K, vertikal),
   fps 30/60, durasi, dan latar (termasuk hijau/biru chroma).
   Status render tampil nyata: frame, kecepatan, sisa waktu, estimasi ukuran.
4. Panel kanan **Metadata microstock**: terisi otomatis dari blok
   komentar/JSON di kode (`filename_base`, `title`, `description`,
   `keywords`) bila ada; bila tidak, dihasilkan dari isi kode — murni
   lokal, tanpa API berbayar. Ada hitung kata judul, hitung keyword n/45,
   **Salin judul**, **Salin 45 keyword**, **Buat ulang metadata otomatis**,
   dan **Validasi**.
5. **Simpan HTML / PNG / JPG** menyimpan kode atau frame saat ini.
   **Mulai render** menghasilkan MP4 H.264 di folder `keluaran/` dan
   mengunduhnya otomatis.

## Syarat
- **Python 3** — https://www.python.org/downloads/ (centang
  "Add python.exe to PATH"). Hanya pustaka standar, tanpa pip install.
- **ffmpeg** — Windows: https://www.gyan.dev/ffmpeg/builds/ (release
  essentials), tambahkan folder `bin` ke PATH. Linux: `sudo apt install ffmpeg`.
- **Chrome / Chromium / Edge** — dipakai headless untuk menangkap frame
  animasi per waktu secara deterministik (jam virtual: `performance.now`,
  `requestAnimationFrame`, animasi CSS, dan video dikendalikan render).
  Lokasi khusus bisa diatur lewat variabel lingkungan `MSD_BROWSER`.

## Catatan jujur
- Render menangkap frame satu per satu; kecepatannya tergantung resolusi
  dan kompleksitas animasi. 1080p60 beberapa detik bisa memakan menit;
  **4K60 jauh lebih berat** — di PC kelas Celeron 2-core, video 1 menit
  bisa belasan menit render. Untuk harian, 1080p60 pilihan masuk akal;
  4K untuk hasil akhir microstock.
- Animasi yang memakai waktu nyata dari server/jaringan tidak akan
  deterministik. Animasi canvas/CSS/JS biasa (seperti contoh) aman.
- Suara dari animasi HTML tidak ikut terekam (MP4 tanpa trek audio);
  tambahkan musik saat penyuntingan bila perlu.

## Mode template v1 (tetap ada)
`motion_studio_disa.py` — generator template ffmpeg (6 template, GUI/CLI,
musik dinormalkan -14 LUFS). Jalankan `python motion_studio_disa.py --help`.

## Isi paket
`server.py` (server + mesin render), `studio.html` (antarmuka),
`contoh.html` (countdown HUD neon + metadata contoh), `aset/` ikon khusus,
`MotionStudioDisa.bat`, `motion-studio-disa.sh`, `motion_studio_disa.py` (v1).

## v3 — Batch Generator + Studio antrean (untuk pengelola microstock)
Satu layar, tanpa API/kode/SSH untuk pengelola:
1. Jalankan server (`MotionStudioDisa.bat` / `./motion-studio-disa.sh`),
   buka **http://127.0.0.1:8765/panel**. Untuk akses pengelola dari
   jaringan lokal, jalankan dengan kode akses sederhana:
   `MSD_KODE=rahasia MSD_PORT=8765 python3 server.py` lalu bagikan
   tautan `http://<ip-mesin>:8765/panel?kode=rahasia` (model klaim
   sederhana; jangan ekspos ke internet tanpa tunnel/VPN).
2. **Buat motion dari ide**: ketik ide bebas, satu baris satu ide untuk
   batch besar (mis. "latar partikel emas untuk Ramadan"). Sistem memilih
   keluarga animasi, warna, teks, dan metadata otomatis. Preset produksi
   tercepat: **1080p30, 8 detik, loop mulus**.
3. **Tren microstock**: daftar tema dari sumber publik (lihat tren.json,
   berlabel tanggal + sumber; BUKAN data penjualan platform) dengan
   tombol "Jadikan batch". Perbarui berkala dengan menyunting tren.json
   dari halaman tren Adobe Stock/Shutterstock publik + pencarian web.
4. Hasil selesai tampil di panel dengan thumbnail, tautan unduh MP4 +
   metadata, dan `metadata-massal.csv` siap unggah massal.

Peran: **pengelola microstock (muse-budi/muse-kanto)** = pengguna panel
(ide, tren, unduh hasil). **Pekerja Muse** = menjalankan render:
`python3 studio.py pekerja 3` (3 pekerja paralel lokal) atau
`python3 pekerja.py nama-mesin` di sandbox sosmed/STB/PC dengan folder
`antrean/` yang sama (dibagikan Drive/NAS/sinkron). Klaim pekerjaan
atomik (rename folder), jadi banyak mesin aman jalan bersamaan.
CLI lain: `studio.py tambah-batch daftar.json|csv`, `studio.py status`,
`studio.py ringkasan`. Contoh daftar: `contoh-batch.json`.

### Standar microstock yang dipatuhi
- MP4 H.264 yuv420p, bitrate lantai per resolusi (720p 8 Mbps,
  1080p 16 Mbps, 4K 45 Mbps), 25/30/60 fps konsisten, durasi 5–60 dtk
  (bawaan produksi 8 dtk), loop mulus frame awal=akhir, margin aman
  teks 8%, tanpa watermark/logo/merek/wajah — semua abstrak dari kode
  sendiri (8 keluarga: countdown HUD, partikel neon, gelombang audio,
  teks kinetik, cincin teknologi, hujan kode, gelembung, gradasi).
- Metadata: judul deskriptif maks 200 karakter, deskripsi 1–2 kalimat,
  tepat 45 keyword terurut relevansi (10 pertama terpenting), kategori
  microstock, nama berkas huruf kecil bertanda hubung, CSV pendamping
  `filename,title,description,keywords,category`.
- Gerbang validasi otomatis sebelum `antrean/selesai/`: ffprobe
  (codec/resolusi/fps/durasi/bitrate), cek frame hitam/putih polos,
  kelengkapan metadata. Gagal masuk `antrean/gagal/` + `alasan.txt`.
- Batasan: persetujuan akhir tetap kurator platform (Adobe Stock/
  Shutterstock/Dreamstime); standar teknis terpenuhi bukan jaminan
  diterima/terjual. Render tetap tangkapan frame per frame — paralel
  pekerja adalah pengali kecepatannya.
