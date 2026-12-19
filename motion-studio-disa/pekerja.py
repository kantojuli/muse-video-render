#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pekerja antrean Studio Motion Disa (konsep Studio Jeane).

Mengambil pekerjaan berikutnya dari antrean/masuk secara atomik (rename
folder ke antrean/kerja/<id>--<nama-pekerja>), merender dengan mesin v2
(server.render), melewati gerbang validasi standar microstock, lalu
menaruh hasil di antrean/selesai (MP4 + metadata .json/.txt + thumbnail
PNG + baris CSV) atau antrean/gagal (dengan alasan.txt).

Bisa dijalankan banyak salinan paralel di mesin berbeda yang berbagi
folder antrean yang sama (Drive/NAS/sinkron):  python3 pekerja.py nama-1
Tanpa argumen tambahan ia menghabiskan antrean lalu berhenti.
Opsi: --sekali (satu pekerjaan), --akar <folder antrean>.
"""
import json, shutil, subprocess, sys, time, traceback
from pathlib import Path

AKAR = Path(__file__).resolve().parent
sys.path.insert(0, str(AKAR))
import server  # mesin render v2

def siapkan(akar_antrean):
    for sub in ("masuk", "kerja", "selesai", "gagal"):
        (akar_antrean / sub).mkdir(parents=True, exist_ok=True)
    return akar_antrean

def kembalikan_basi(akar_antrean, maks_detik=3 * 3600):
    """Pekerjaan ter-klaim >3 jam (pekerja mati/sandbox restart) dikembalikan
    ke masuk agar tidak menggantung selamanya di kerja/."""
    kini = time.time()
    for folder in list((akar_antrean / "kerja").iterdir()):
        try:
            if kini - folder.stat().st_mtime > maks_detik:
                tujuan = akar_antrean / "masuk" / folder.name.split("--")[0]
                if not tujuan.exists():
                    folder.rename(tujuan)
                    print(f"[antrean] basi dikembalikan: {tujuan.name}", flush=True)
        except OSError:
            continue

def ambil(akar_antrean, nama_pekerja):
    """Klaim atomik satu pekerjaan; None bila antrean kosong/kalah balapan."""
    masuk = akar_antrean / "masuk"
    for calon in sorted(p for p in masuk.iterdir() if p.is_dir()):
        tujuan = akar_antrean / "kerja" / f"{calon.name}--{nama_pekerja}"
        try:
            calon.rename(tujuan)  # atomik di filesystem yang sama
            return tujuan
        except (FileNotFoundError, OSError):
            continue  # pekerja lain menang
    return None

def ffprobe(berkas):
    keluar = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_streams", "-show_format", str(berkas)],
        capture_output=True, text=True, timeout=120)
    return json.loads(keluar.stdout or "{}")

def rata_rata_cahaya(berkas, t_detik):
    """Rata-rata luma frame (0-255) untuk cek frame hitam/putih polos."""
    hasil = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(t_detik), "-i", str(berkas),
         "-frames:v", "1", "-vf", "scale=64:64,format=gray", "-f", "rawvideo", "-"],
        capture_output=True, timeout=120)
    data = hasil.stdout
    return sum(data) / len(data) if data else None

def validasi_microstock(berkas, meta, render):
    """Gerbang standar microstock. Mengembalikan daftar masalah (kosong=lulus)."""
    masalah = []
    info = ffprobe(berkas)
    video = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    if not video:
        return ["tidak ada trek video"]
    if video.get("codec_name") != "h264":
        masalah.append(f"codec {video.get('codec_name')} bukan h264")
    lebar, tinggi = int(video.get("width", 0)), int(video.get("height", 0))
    if (lebar, tinggi) != (render["lebar"], render["tinggi"]):
        masalah.append(f"resolusi {lebar}x{tinggi} != target {render['lebar']}x{render['tinggi']}")
    if min(lebar, tinggi) < 720:
        masalah.append("resolusi di bawah 720p (standar microstock min. HD)")
    num, _, den = (video.get("avg_frame_rate") or "0/1").partition("/")
    fps = float(num) / float(den or 1)
    if abs(fps - render["fps"]) > 0.6:
        masalah.append(f"fps {fps:.2f} != target {render['fps']}")
    durasi = float(info.get("format", {}).get("duration", 0))
    if not (5 <= durasi <= 60):
        masalah.append(f"durasi {durasi:.1f} dtk di luar 5-60 dtk")
    bitrate = int(info.get("format", {}).get("bit_rate", 0))
    if bitrate and bitrate < 2_000_000:
        masalah.append(f"bitrate {bitrate//1000} kbps terlalu rendah")
    for t in (durasi * 0.25, durasi * 0.75):
        luma = rata_rata_cahaya(berkas, t)
        if luma is None:
            masalah.append("frame tidak terbaca")
        elif luma < 3:
            masalah.append(f"frame di {t:.1f} dtk hitam polos")
        elif luma > 252:
            masalah.append(f"frame di {t:.1f} dtk putih polos")
    if len(meta.get("title", "")) > 200 or len(meta.get("title", "").split()) < 3:
        masalah.append("judul tidak standar (3+ kata, maks 200 karakter)")
    if not meta.get("description"):
        masalah.append("deskripsi kosong")
    if len(meta.get("keywords", [])) != 45:
        masalah.append(f"keyword {len(meta.get('keywords', []))}/45")
    if not meta.get("category"):
        masalah.append("kategori kosong")
    return masalah

def kerjakan(folder_kerja, akar_antrean, nama_pekerja):
    mulai = time.time()
    nama_id = folder_kerja.name.split("--")[0]
    try:
        job = json.loads((folder_kerja / "pekerjaan.json").read_text(encoding="utf-8"))
        meta, render = job["metadata"], job["render"]
        html = (folder_kerja / "animasi.html").read_text(encoding="utf-8")
        dasar = meta["filename_base"]
        nama_mp4 = f"{dasar}-{render['lebar']}x{render['tinggi']}-{render['fps']}fps.mp4"
        keluar = folder_kerja / nama_mp4
        thumb = folder_kerja / f"{dasar}.png"
        server.render(html, render["lebar"], render["tinggi"], render["fps"],
                      render["durasi"], dasar, tujuan=keluar,
                      profil=folder_kerja / ".profil", thumbnail=thumb)
        masalah = validasi_microstock(keluar, meta, render)
        detik = round(time.time() - mulai, 1)
        if masalah:
            (folder_kerja / "alasan.txt").write_text(
                "GAGAL standar microstock:\n- " + "\n- ".join(masalah) + "\n",
                encoding="utf-8")
            tujuan = akar_antrean / "gagal" / nama_id
            shutil.rmtree(tujuan, ignore_errors=True)
            folder_kerja.rename(tujuan)
            print(f"[{nama_pekerja}] GAGAL {nama_id}: {'; '.join(masalah)}", flush=True)
            return False
        # hasil akhir rata di selesai/: MP4 + metadata json/txt + thumbnail
        selesai = akar_antrean / "selesai"
        shutil.move(str(keluar), selesai / nama_mp4)
        if thumb.exists():
            shutil.move(str(thumb), selesai / thumb.name)
        (selesai / f"{dasar}.json").write_text(json.dumps(
            {"metadata": meta, "render": render, "berkas": nama_mp4,
             "pekerja": nama_pekerja, "detik_render": detik,
             "standar_microstock": "lulus"}, ensure_ascii=False, indent=2),
            encoding="utf-8")
        (selesai / f"{dasar}.txt").write_text(
            f"Judul: {meta['title']}\nKategori: {meta['category']}\n"
            f"Deskripsi: {meta['description']}\n"
            f"Keyword ({len(meta['keywords'])}): {', '.join(meta['keywords'])}\n",
            encoding="utf-8")
        shutil.rmtree(folder_kerja, ignore_errors=True)
        print(f"[{nama_pekerja}] SELESAI {nama_mp4} dalam {detik} dtk (lulus standar)",
              flush=True)
        return True
    except Exception:
        (folder_kerja / "alasan.txt").write_text(traceback.format_exc(), encoding="utf-8")
        tujuan = akar_antrean / "gagal" / nama_id
        shutil.rmtree(tujuan, ignore_errors=True)
        try:
            folder_kerja.rename(tujuan)
        except OSError:
            pass
        print(f"[{nama_pekerja}] GALAT {nama_id} (lihat gagal/{nama_id}/alasan.txt)",
              flush=True)
        return False

def main():
    arg = sys.argv[1:]
    sekali = "--sekali" in arg
    akar_antrean = AKAR / "antrean"
    if "--akar" in arg:
        akar_antrean = Path(arg[arg.index("--akar") + 1])
    nama = next((a for a in arg if not a.startswith("--") and
                 a != str(akar_antrean)), "pekerja-1")
    siapkan(akar_antrean)
    kembalikan_basi(akar_antrean)
    jumlah = 0
    while True:
        while (AKAR / "JEDA-RENDER").exists():
            print(f"[{nama}] JEDA-RENDER aktif, menunggu sinkron...", flush=True)
            time.sleep(60)
        folder = ambil(akar_antrean, nama)
        if not folder:
            break
        kerjakan(folder, akar_antrean, nama)
        jumlah += 1
        if sekali:
            break
    print(f"[{nama}] antrean habis, {jumlah} pekerjaan ditangani.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
