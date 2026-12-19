#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Studio antrean Motion Studio Disa (konsep Studio Jeane).

  python3 studio.py tambah-batch daftar-tema.json   # JSON/CSV -> antrean/masuk
  python3 studio.py status                          # hitungan + daftar antrean
  python3 studio.py pekerja 3                       # jalankan 3 pekerja lokal paralel
  python3 studio.py ringkasan                       # hasil selesai + CSV metadata massal

Pekerja di mesin lain cukup menjalankan pekerja.py dengan folder antrean
yang sama (dibagikan lewat Drive/NAS/sinkron) dan nama pekerja berbeda.
"""
import hashlib, json, re, subprocess, sys, time
from collections import Counter
from pathlib import Path

AKAR = Path(__file__).resolve().parent
sys.path.insert(0, str(AKAR))
import batch as batch_mod
import pekerja as pekerja_mod

ANTREAN = AKAR / "antrean"

BATAS_PER_KONSEP = 3  # maks klip keluarga+warna sama (aturan QC pengelola)

def _konsep(item):
    return (str(item.get("keluarga") or "partikel-neon").lower(),
            str(item.get("warna") or "neon").lower())

def _sidik_tema(item):
    # sama dengan sidik nama berkas di batch.metadata (md5 tema persis)
    tema = str(item.get("tema") or "").strip()
    if not tema:
        tema = json.dumps(item, sort_keys=True)
    return hashlib.md5(tema.encode()).hexdigest()[:6]

def _keadaan_antrean():
    """Konsep + sidik tema yang sudah ada di masuk/kerja/selesai (dedupe)."""
    konsep, sidik = Counter(), set()
    for sub in ("masuk", "kerja"):
        for folder in (ANTREAN / sub).iterdir():
            berkas = folder / "pekerjaan.json"
            if berkas.exists():
                try:
                    item = json.loads(berkas.read_text(encoding="utf-8")).get("item", {})
                except Exception:
                    continue
                konsep[_konsep(item)] += 1
                sidik.add(_sidik_tema(item))
    for berkas in (ANTREAN / "selesai").glob("*.json"):
        m = re.search(r"-([0-9a-f]{6})\.json$", berkas.name)
        if m:
            sidik.add(m.group(1))
    return konsep, sidik

def tambah_batch(daftar):
    """Daftar item tema -> folder pekerjaan di antrean/masuk. Mengembalikan id.
    Dedupe tema yang sama (antrean + hasil selesai) dan batas maks
    BATAS_PER_KONSEP klip per keluarga+warna: kelebihan dirotasi ke
    keluarga/warna paling sepi, bukan dibuang diam-diam."""
    pekerja_mod.siapkan(ANTREAN)
    ids = []
    cap = time.strftime("%Y%m%d%H%M%S")
    konsep_ada, sidik_ada = _keadaan_antrean()
    keluarga_semua = list(batch_mod.KELUARGA)
    warna_semua = list(batch_mod.PALET)
    for i, item in enumerate(daftar, 1):
        item = dict(item)
        if _sidik_tema(item) in sidik_ada:
            print(f"LEWATI duplikat tema: {str(item.get('tema'))[:60]}")
            continue
        sidik_ada.add(_sidik_tema(item))
        if konsep_ada[_konsep(item)] >= BATAS_PER_KONSEP:
            kel0, war0 = _konsep(item)
            calon = [(konsep_ada[(k, war0)], k) for k in keluarga_semua]
            calon.sort()
            if kel0 in batch_mod.KELUARGA_TEMA:
                pass  # tema tergambar nyata: jangan ganti keluarga, rotasi warna di bawah
            elif calon[0][0] < BATAS_PER_KONSEP:
                item["keluarga"] = calon[0][1]
            if item["keluarga"] == kel0:
                calon_w = [(konsep_ada[(kel0, w)], w) for w in warna_semua]
                calon_w.sort()
                item["warna"] = calon_w[0][1]
            print(f"ROTASI konsep {kel0}+{war0} penuh -> "
                  f"{item['keluarga']}+{item['warna']}: {str(item.get('tema'))[:50]}")
        konsep_ada[_konsep(item)] += 1
        html, meta, render = batch_mod.buat_animasi(item)
        nama_id = f"{cap}-{i:03d}-{meta['filename_base']}"
        folder = ANTREAN / "masuk" / nama_id
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "animasi.html").write_text(html, encoding="utf-8")
        (folder / "pekerjaan.json").write_text(json.dumps(
            {"item": item, "metadata": meta, "render": render},
            ensure_ascii=False, indent=2), encoding="utf-8")
        ids.append(nama_id)
    return ids

def status():
    pekerja_mod.siapkan(ANTREAN)
    hasil = {}
    for sub in ("masuk", "kerja", "selesai", "gagal"):
        isi = sorted(p.name for p in (ANTREAN / sub).iterdir()
                     if not p.name.startswith("."))
        hasil[sub] = isi
    return hasil

def ringkasan():
    st = status()
    selesai = ANTREAN / "selesai"
    baris, lulus = [], 0
    for berkas in sorted(selesai.glob("*.json")):
        data = json.loads(berkas.read_text(encoding="utf-8"))
        baris.append((data["berkas"], data["metadata"]))
        lulus += data.get("standar_microstock") == "lulus"
    if baris:
        (selesai / "metadata-massal.csv").write_text(
            batch_mod.csv_metadata(baris), encoding="utf-8")
    return {"masuk": len(st["masuk"]), "kerja": len(st["kerja"]),
            "selesai_mp4": len([n for n in st["selesai"] if n.endswith(".mp4")]),
            "lulus_standar": lulus, "gagal": len(st["gagal"]),
            "csv": str(selesai / "metadata-massal.csv") if baris else None}

def main():
    perintah = sys.argv[1] if len(sys.argv) > 1 else "status"
    if perintah == "tambah-batch":
        daftar = batch_mod.baca_daftar(sys.argv[2])
        ids = tambah_batch(daftar)
        print(f"{len(ids)} pekerjaan masuk antrean:")
        for i in ids:
            print(" -", i)
    elif perintah == "status":
        st = status()
        for sub, isi in st.items():
            print(f"{sub}: {len(isi)}")
            for nama in isi[:20]:
                print("  -", nama)
    elif perintah == "pekerja":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 1
        mulai = time.time()
        proses = [subprocess.Popen(
            [sys.executable, str(AKAR / "pekerja.py"), f"pekerja-{i+1}"])
            for i in range(n)]
        for p in proses:
            p.wait()
        print(f"{n} pekerja selesai dalam {time.time()-mulai:.1f} dtk")
        print(json.dumps(ringkasan(), ensure_ascii=False, indent=2))
    elif perintah == "ringkasan":
        print(json.dumps(ringkasan(), ensure_ascii=False, indent=2))
    else:
        print(__doc__)
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
