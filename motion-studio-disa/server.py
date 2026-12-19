#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Motion Studio Disa v2 — generator video motion dari kode animasi HTML.
Antarmuka web lokal (Bahasa Indonesia, tema gelap neon) + render nyata:
frame animasi ditangkap per waktu dengan Chromium headless (CDP, jam virtual
deterministik) lalu dirakit menjadi MP4 H.264 memakai ffmpeg.

Hanya memakai pustaka standar Python. Kebutuhan eksternal: ffmpeg dan
Chrome/Chromium/Edge (untuk render + tangkap PNG/JPG sisi server).
Jalankan:  python3 server.py   lalu buka http://127.0.0.1:8765
"""
import base64, hashlib, json, os, re, shutil, socket, struct, subprocess
import sys, threading, time, urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

AKAR = Path(__file__).resolve().parent
PORT = int(os.environ.get("MSD_PORT", "8765"))
KELUARAN = AKAR / "keluaran"
KELUARAN.mkdir(exist_ok=True)

# ---------------------------------------------------------------- jam virtual
# Disuntikkan sebelum skrip pengguna: performance.now/Date.now/requestAnimationFrame
# dikendalikan render agar tiap frame tepat pada waktunya (deterministik).
SUNTIK = """<script>
(function(){
  var kini = 0, antre = [], idRaf = 1;
  var nowAsli = performance.now.bind(performance);
  try { Object.defineProperty(performance, 'now', {value: function(){ return kini; }}); } catch(e){}
  var DateAsli = Date;
  function TanggalPalsu(){ return arguments.length ? new (Function.prototype.bind.apply(DateAsli, [null].concat([].slice.call(arguments))))() : new DateAsli(kini); }
  TanggalPalsu.now = function(){ return kini; };
  TanggalPalsu.parse = DateAsli.parse; TanggalPalsu.UTC = DateAsli.UTC;
  TanggalPalsu.prototype = DateAsli.prototype;
  window.Date = TanggalPalsu;
  window.requestAnimationFrame = function(cb){ var id = idRaf++; antre.push([id, cb]); return id; };
  window.cancelAnimationFrame = function(id){ antre = antre.filter(function(p){ return p[0] !== id; }); };
  var benih = 123456789;
  Math.random = function(){ benih = (benih * 1103515245 + 12345) % 2147483648; return benih / 2147483648; };
  window.__msd_setTime = function(ms){
    kini = ms;
    var jalan = antre; antre = [];
    for (var i = 0; i < jalan.length; i++) { try { jalan[i][1](kini); } catch(e){} }
    try {
      document.getAnimations().forEach(function(a){ try { a.pause(); a.currentTime = ms; } catch(e){} });
    } catch(e){}
    document.querySelectorAll('video').forEach(function(v){ try { v.pause(); v.currentTime = ms / 1000; } catch(e){} });
    return kini;
  };
})();
</script>"""

def suntik_jam(html):
    m = re.search(r"<head[^>]*>", html, re.I)
    if m:
        return html[:m.end()] + SUNTIK + html[m.end():]
    m = re.search(r"<html[^>]*>", html, re.I)
    if m:
        return html[:m.end()] + "<head>" + SUNTIK + "</head>" + html[m.end():]
    return SUNTIK + html

# ---------------------------------------------------------------- metadata
KATA_ANIMASI = {
    "countdown": ["countdown", "timer", "hitung mundur"],
    "neon": ["neon", "glow", "cahaya"],
    "particle": ["particle", "partikel", "particles"],
    "hud": ["hud", "interface", "antarmuka", "futuristic", "sci-fi"],
    "circle": ["circle", "lingkaran", "ring", "cincin"],
    "gradient": ["gradient", "gradasi", "warna"],
    "text": ["text", "teks", "typography", "tipografi", "title", "judul"],
    "logo": ["logo", "intro", "pembuka", "reveal"],
    "wave": ["wave", "gelombang", "audio", "musik"],
    "star": ["star", "bintang", "space", "angkasa", "galaxy"],
    "fire": ["fire", "api", "flame"],
    "water": ["water", "air", "ocean", "laut"],
    "geometric": ["geometric", "geometri", "abstract", "abstrak"],
    "loop": ["loop", "seamless", "berulang"],
    "background": ["background", "latar", "backdrop"],
    "digital": ["digital", "technology", "teknologi", "cyber"],
    "energy": ["energy", "energi", "electric", "listrik"],
    "motion": ["motion", "animasi", "animation", "bergerak"],
}
KATA_UMUM = ["motion graphics", "animasi", "video latar", "background video",
             "template video", "efek visual", "desain gerak", "render 4k",
             "60 fps", "looping", "stok video", "microstock", "intro video",
             "overlay", "transisi", "presentasi", "media sosial", "youtube",
             "promosi", "iklan", "layar", "digital art", "seni digital"]

def _slug(teks):
    s = re.sub(r"[^a-z0-9]+", "-", teks.lower()).strip("-")
    return s[:60] or "animasi-motion"

def buat_metadata(html):
    """Metadata microstock lokal: dari blok komentar/JSON di kode bila ada,
    bila tidak dihasilkan dari isi kode. Tanpa API berbayar."""
    meta = {}
    # 1) blok JSON di komentar HTML / skrip type=application/json / variabel JS
    pola = [r"<!--\s*(\{.*?\})\s*-->",
            r'<script[^>]*type=["\']application/json["\'][^>]*>\s*(\{.*?\})\s*</script>',
            r"(?:const|let|var)\s+(?:METADATA|metadata)\s*=\s*(\{.*?\})\s*;"]
    for p in pola:
        m = re.search(p, html, re.S)
        if m:
            try:
                data = json.loads(m.group(1))
                if isinstance(data, dict) and any(
                        k in data for k in ("title", "judul", "keywords", "kata_kunci")):
                    meta = data
                    break
            except Exception:
                pass
    judul = str(meta.get("title") or meta.get("judul") or "").strip()
    if not judul:
        m = re.search(r"<title>(.*?)</title>", html, re.S | re.I)
        judul = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
    if not judul:
        m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S | re.I)
        judul = re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else "Animasi Motion Neon"
    deskripsi = str(meta.get("description") or meta.get("deskripsi") or "").strip()
    kata = meta.get("keywords") or meta.get("kata_kunci") or []
    if isinstance(kata, str):
        kata = [k.strip() for k in kata.split(",")]
    kata = [str(k).strip().lower() for k in kata if str(k).strip()]
    if not kata:
        rendah = html.lower()
        for kunci, daftar in KATA_ANIMASI.items():
            if kunci in rendah:
                kata.extend(daftar)
        for w in re.findall(r"[a-z]{4,}", judul.lower()):
            if w not in kata:
                kata.append(w)
        kata.extend(KATA_UMUM)
    # unik, urutan dipertahankan, maks 45
    terlihat, hasil_kata = set(), []
    for k in kata:
        if k not in terlihat:
            terlihat.add(k); hasil_kata.append(k)
    hasil_kata = hasil_kata[:45]
    if not deskripsi:
        deskripsi = (f"{judul}. Animasi motion graphics siap render hingga 4K 60 fps, "
                     f"cocok untuk intro, latar video, presentasi, dan konten media sosial. "
                     f"Kata kunci: {', '.join(hasil_kata[:8])}.")
    kategori = str(meta.get("category") or meta.get("kategori") or "Motion Graphics").strip()
    nama = str(meta.get("filename_base") or meta.get("nama_berkas") or _slug(judul)).strip()
    return {"filename_base": _slug(nama), "title": judul, "description": deskripsi,
            "keywords": hasil_kata, "category": kategori}

def validasi_metadata(meta):
    masalah = []
    judul = (meta.get("title") or "").strip()
    if len(judul.split()) < 3:
        masalah.append("Judul sebaiknya minimal 3 kata.")
    if len(judul) > 200:
        masalah.append("Judul lebih dari 200 karakter.")
    if not (meta.get("description") or "").strip():
        masalah.append("Deskripsi kosong.")
    n = len(meta.get("keywords") or [])
    if n == 0:
        masalah.append("Keyword kosong.")
    elif n < 45:
        masalah.append(f"Keyword baru {n}/45 — tambahkan agar peluang ditemukan lebih besar.")
    if not (meta.get("category") or "").strip():
        masalah.append("Kategori kosong.")
    return masalah

# ---------------------------------------------------------------- klien WebSocket mini (CDP)
class WS:
    def __init__(self, url):
        m = re.match(r"ws://([^:/]+):(\d+)(/.*)", url)
        self.sock = socket.create_connection((m.group(1), int(m.group(2))), timeout=30)
        kunci = base64.b64encode(os.urandom(16)).decode()
        req = (f"GET {m.group(3)} HTTP/1.1\r\nHost: {m.group(1)}:{m.group(2)}\r\n"
               "Upgrade: websocket\r\nConnection: Upgrade\r\n"
               f"Sec-WebSocket-Key: {kunci}\r\nSec-WebSocket-Version: 13\r\n\r\n")
        self.sock.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            potong = self.sock.recv(4096)
            if not potong:
                raise IOError("jabatan tangan WebSocket gagal")
            buf += potong
        if b"101" not in buf.split(b"\r\n")[0]:
            raise IOError("WebSocket ditolak: " + buf[:120].decode("utf-8", "replace"))
        self.sisa = buf.split(b"\r\n\r\n", 1)[1]

    def _baca(self, n):
        while len(self.sisa) < n:
            potong = self.sock.recv(262144)
            if not potong:
                raise IOError("koneksi WebSocket putus")
            self.sisa += potong
        hasil, self.sisa = self.sisa[:n], self.sisa[n:]
        return hasil

    def kirim(self, teks):
        data = teks.encode()
        topeng = os.urandom(4)
        kepala = bytearray([0x81])
        if len(data) < 126:
            kepala.append(0x80 | len(data))
        elif len(data) < 65536:
            kepala.append(0x80 | 126); kepala += struct.pack(">H", len(data))
        else:
            kepala.append(0x80 | 127); kepala += struct.pack(">Q", len(data))
        tersamar = bytes(b ^ topeng[i % 4] for i, b in enumerate(data))
        self.sock.sendall(bytes(kepala) + topeng + tersamar)

    def terima(self):
        pesan = b""
        while True:
            b0, b1 = self._baca(2)
            fin, opcode = b0 & 0x80, b0 & 0x0F
            panjang = b1 & 0x7F
            if panjang == 126:
                panjang = struct.unpack(">H", self._baca(2))[0]
            elif panjang == 127:
                panjang = struct.unpack(">Q", self._baca(8))[0]
            if b1 & 0x80:
                topeng = self._baca(4)
            muatan = self._baca(panjang) if panjang else b""
            if b1 & 0x80:
                muatan = bytes(b ^ topeng[i % 4] for i, b in enumerate(muatan))
            if opcode == 9:      # ping -> pong
                self.sock.sendall(bytes([0x8A, 0x80]) + os.urandom(4))
                continue
            if opcode == 8:
                raise IOError("WebSocket ditutup server")
            pesan += muatan
            if fin:
                return pesan.decode("utf-8", "replace")

class CDP:
    def __init__(self, url_ws):
        self.ws = WS(url_ws)
        self.id = 0

    def panggil(self, metode, **params):
        self.id += 1
        id_saya = self.id
        self.ws.kirim(json.dumps({"id": id_saya, "method": metode, "params": params}))
        while True:
            pesan = json.loads(self.ws.terima())
            if pesan.get("id") == id_saya:
                if "error" in pesan:
                    raise RuntimeError(f"{metode}: {pesan['error']}")
                return pesan.get("result", {})

def cari_browser():
    kandidat = [os.environ.get("MSD_BROWSER", "")]
    for nama in ("google-chrome", "google-chrome-stable", "chromium",
                 "chromium-browser", "microsoft-edge", "msedge", "chrome"):
        kandidat.append(shutil.which(nama) or "")
    # Perbaikan muse-budi 15 Des 2026: temukan chrome-headless-shell
    # (@puppeteer/browsers) dan Chromium Playwright versi apa pun.
    for pola in ("workspace/tools/browsers/chrome-headless-shell/*/"
                 "chrome-headless-shell-linux64/chrome-headless-shell",
                 ".cache/ms-playwright/chromium_headless_shell-*/"
                 "chrome-headless-shell-linux64/chrome-headless-shell",
                 ".cache/ms-playwright/chromium-*/chrome-linux64/chrome",
                 ".cache/ms-playwright/chromium-*/chrome-linux/chrome"):
        kandidat += [str(p) for p in sorted(Path.home().glob(pola), reverse=True)]
    kandidat += [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    for k in kandidat:
        if k and Path(k).exists():
            return k
    return None

def port_bebas():
    s = socket.socket(); s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]; s.close(); return p

# ---------------------------------------------------------------- render
STATUS = {"keadaan": "Siap", "frame": 0, "total": 0, "fps_render": 0.0,
          "sisa_detik": None, "estimasi_mb": None, "log": [], "berkas": None,
          "galat": None}
KUNCI = threading.Lock()

def catat(teks):
    with KUNCI:
        STATUS["log"].append(f"[{time.strftime('%H:%M:%S')}] {teks}")
        STATUS["log"] = STATUS["log"][-200:]

def render(html, lebar, tinggi, fps, durasi, nama_dasar, latar="#000000", tujuan=None, profil=None, thumbnail=None):
    total = max(1, int(round(fps * durasi)))
    with KUNCI:
        STATUS.update(keadaan="Render", frame=0, total=total, berkas=None,
                      galat=None, fps_render=0.0, sisa_detik=None, estimasi_mb=None)
    browser = cari_browser()
    if not browser:
        raise RuntimeError("Chrome/Chromium/Edge tidak ditemukan. Pasang Chrome, "
                           "atau atur variabel MSD_BROWSER ke lokasi berkasnya.")
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg tidak ditemukan di PATH.")
    catat(f"Mulai render {lebar}x{tinggi} · {durasi} dtk · {fps} fps ({total} frame)")
    port = port_bebas()
    profil = Path(profil) if profil else KELUARAN / ".profil-chrome"
    proses = subprocess.Popen(
        [browser, "--headless=new", "--disable-gpu", "--no-sandbox",
         "--hide-scrollbars", f"--window-size={lebar},{tinggi}",
         f"--remote-debugging-port={port}", "--remote-debugging-address=127.0.0.1",
         f"--user-data-dir={profil}", "about:blank"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ff = None
    try:
        url_ws = None
        for _ in range(100):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=2) as r:
                    daftar = json.load(r)
                halaman = [d for d in daftar if d.get("type") == "page"]
                if halaman:
                    url_ws = halaman[0]["webSocketDebuggerUrl"]; break
            except Exception:
                time.sleep(0.2)
        if not url_ws:
            raise RuntimeError("Chromium headless tidak merespons CDP.")
        cdp = CDP(url_ws)
        cdp.panggil("Page.enable")
        cdp.panggil("Runtime.enable")
        cdp.panggil("Emulation.setDeviceMetricsOverride", width=lebar, height=tinggi,
                    deviceScaleFactor=1, mobile=False)
        cdp.panggil("Emulation.setDefaultBackgroundColorOverride",
                    color={"r": int(latar[1:3], 16), "g": int(latar[3:5], 16),
                           "b": int(latar[5:7], 16), "a": 1})
        hasil = cdp.panggil("Page.navigate", url="about:blank")
        cdp.panggil("Page.setDocumentContent", frameId=hasil.get("frameId", ""),
                    html=suntik_jam(html))
        time.sleep(0.4)
        nama_berkas = f"{_slug(nama_dasar)}-{lebar}x{tinggi}-{fps}fps.mp4"
        tujuan = Path(tujuan) if tujuan else KELUARAN / nama_berkas
        tujuan.parent.mkdir(parents=True, exist_ok=True)
        nama_berkas = tujuan.name
        # bitrate standar microstock per resolusi (lantai agar animasi
        # gelap sederhana tidak jatuh di bawah syarat platform)
        piksel = lebar * tinggi
        bitrate = "45M" if piksel > 3000*2000 else "16M" if piksel > 1400*900 else "8M"
        ff = subprocess.Popen(
            ["ffmpeg", "-y", "-f", "image2pipe", "-framerate", str(fps),
             "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-b:v", bitrate, "-minrate", bitrate, "-maxrate", bitrate,
             "-bufsize", bitrate, "-x264-params", "nal-hrd=cbr:force-cfr=1", "-preset", "medium",
             "-movflags", "+faststart", str(tujuan)],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        mulai = time.time(); byte_total = 0
        for i in range(total):
            t_ms = i * 1000.0 / fps
            cdp.panggil("Runtime.evaluate",
                        expression=f"window.__msd_setTime && window.__msd_setTime({t_ms})",
                        awaitPromise=False)
            tangkap = cdp.panggil("Page.captureScreenshot", format="png",
                                  captureBeyondViewport=False)
            png = base64.b64decode(tangkap["data"])
            if thumbnail and i == total // 2:
                Path(thumbnail).parent.mkdir(parents=True, exist_ok=True)
                Path(thumbnail).write_bytes(png)
            byte_total += len(png)
            ff.stdin.write(png)
            if i % 10 == 0 or i == total - 1:
                lewat = time.time() - mulai
                kecepatan = (i + 1) / lewat if lewat else 0
                with KUNCI:
                    STATUS["frame"] = i + 1
                    STATUS["fps_render"] = round(kecepatan, 1)
                    STATUS["sisa_detik"] = round((total - i - 1) / kecepatan) if kecepatan else None
                    # perkiraan kasar MP4 dari rata-rata PNG (H.264 ~ 1/12 PNG animasi)
                    STATUS["estimasi_mb"] = round(byte_total / (i + 1) * total / 12 / 1e6, 1)
                if i % 60 == 0:
                    catat(f"Frame {i + 1}/{total} · {kecepatan:.1f} frame/dtk")
        ff.stdin.close(); ff.wait(timeout=600)
        if ff.returncode != 0 or not tujuan.exists():
            raise RuntimeError("ffmpeg gagal merakit MP4.")
        ukuran = tujuan.stat().st_size / 1e6
        with KUNCI:
            STATUS.update(keadaan="Siap", berkas=nama_berkas, frame=total,
                          sisa_detik=0, estimasi_mb=round(ukuran, 1))
        catat(f"Selesai: {nama_berkas} ({ukuran:.1f} MB) dalam {time.time() - mulai:.0f} dtk")
        return nama_berkas
    except Exception as e:
        with KUNCI:
            STATUS.update(keadaan="Galat", galat=str(e))
        catat("GALAT: " + str(e))
        raise
    finally:
        if ff and ff.poll() is None:
            ff.kill()
        proses.terminate()
        try:
            proses.wait(timeout=5)
        except Exception:
            proses.kill()

def tangkap_frame(html, lebar, tinggi, t_ms, format_gambar="png", latar="#000000"):
    """Satu frame pada waktu tertentu (untuk Simpan PNG/JPG)."""
    browser = cari_browser()
    if not browser:
        raise RuntimeError("Chrome/Chromium/Edge tidak ditemukan.")
    port = port_bebas()
    proses = subprocess.Popen(
        [browser, "--headless=new", "--disable-gpu", "--no-sandbox",
         "--hide-scrollbars", f"--window-size={lebar},{tinggi}",
         f"--remote-debugging-port={port}", "--remote-debugging-address=127.0.0.1",
         f"--user-data-dir={KELUARAN / '.profil-chrome'}", "about:blank"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        url_ws = None
        for _ in range(100):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=2) as r:
                    halaman = [d for d in json.load(r) if d.get("type") == "page"]
                if halaman:
                    url_ws = halaman[0]["webSocketDebuggerUrl"]; break
            except Exception:
                time.sleep(0.2)
        cdp = CDP(url_ws)
        cdp.panggil("Page.enable"); cdp.panggil("Runtime.enable")
        cdp.panggil("Emulation.setDeviceMetricsOverride", width=lebar, height=tinggi,
                    deviceScaleFactor=1, mobile=False)
        hasil = cdp.panggil("Page.navigate", url="about:blank")
        cdp.panggil("Page.setDocumentContent", frameId=hasil.get("frameId", ""),
                    html=suntik_jam(html))
        time.sleep(0.4)
        cdp.panggil("Runtime.evaluate",
                    expression=f"window.__msd_setTime && window.__msd_setTime({t_ms})")
        params = {"format": "jpeg" if format_gambar == "jpg" else "png",
                  "captureBeyondViewport": False}
        if format_gambar == "jpg":
            params["quality"] = 92
        return base64.b64decode(cdp.panggil("Page.captureScreenshot", **params)["data"])
    finally:
        proses.terminate()
        try:
            proses.wait(timeout=5)
        except Exception:
            proses.kill()

# ---------------------------------------------------------------- HTTP
class Penangan(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _kirim(self, kode, isi, tipe="application/json"):
        if isinstance(isi, (dict, list)):
            isi = json.dumps(isi).encode()
        elif isinstance(isi, str):
            isi = isi.encode()
        self.send_response(kode)
        self.send_header("Content-Type", tipe)
        self.send_header("Content-Length", str(len(isi)))
        self.end_headers()
        self.wfile.write(isi)

    def _badan_json(self):
        panjang = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(panjang) or b"{}")

    def _kode_ok(self):
        kode = os.environ.get("MSD_KODE", "")
        if not kode:
            return True
        from urllib.parse import urlparse, parse_qs
        q = parse_qs(getattr(self, "_query", "") or urlparse(self.path).query)
        return (q.get("kode", [""])[0] == kode or
                self.headers.get("X-Kode-Akses") == kode)

    def do_GET(self):
        jalur = self.path.split("?", 1)[0]
        if jalur.startswith(("/panel", "/api/antrean", "/api/tren", "/selesai/", "/keluaran/", "/api/info")) \
                and not self._kode_ok():
            self._kirim(401, {"galat": "kode akses salah/kurang (?kode=...)"}); return
        if jalur in ("/", "/index.html"):
            self._kirim(200, (AKAR / "studio.html").read_bytes(), "text/html; charset=utf-8")
        elif jalur == "/contoh.html":
            self._kirim(200, (AKAR / "contoh.html").read_bytes(), "text/html; charset=utf-8")
        elif jalur == "/api/status":
            with KUNCI:
                self._kirim(200, dict(STATUS))
        elif jalur == "/panel":
            self._kirim(200, (AKAR / "panel.html").read_bytes(), "text/html; charset=utf-8")
        elif jalur == "/api/antrean":
            import studio as studio_mod
            self._kirim(200, {"status": studio_mod.status(),
                              "ringkasan": studio_mod.ringkasan()})
        elif jalur.startswith("/selesai/"):
            nama = Path(jalur.split("/selesai/", 1)[1]).name
            berkas = AKAR / "antrean" / "selesai" / nama
            if berkas.exists() and berkas.is_file():
                tipe = ("video/mp4" if nama.endswith(".mp4") else
                        "image/png" if nama.endswith(".png") else
                        "text/csv" if nama.endswith(".csv") else "application/octet-stream")
                self.send_response(200); self.send_header("Content-Type", tipe)
                self.send_header("Content-Length", str(berkas.stat().st_size))
                self.send_header("Content-Disposition", f'attachment; filename="{nama}"')
                self.end_headers()
                with open(berkas, "rb") as f: shutil.copyfileobj(f, self.wfile)
            else:
                self._kirim(404, {"galat": "berkas tidak ada"})
        elif jalur == "/api/tren":
            berkas = AKAR / "tren.json"
            self._kirim(200, json.loads(berkas.read_text(encoding="utf-8"))
                        if berkas.exists() else {"tren": []})
        elif jalur == "/api/info":
            self._kirim(200, {"browser": cari_browser(), "ffmpeg": shutil.which("ffmpeg"),
                              "versi": "3.0"})
        elif jalur.startswith("/keluaran/"):
            nama = Path(jalur.split("/keluaran/", 1)[1]).name
            berkas = KELUARAN / nama
            if berkas.exists():
                tipe = "video/mp4" if nama.endswith(".mp4") else "application/octet-stream"
                self.send_response(200)
                self.send_header("Content-Type", tipe)
                self.send_header("Content-Length", str(berkas.stat().st_size))
                self.send_header("Content-Disposition", f'attachment; filename="{nama}"')
                self.end_headers()
                with open(berkas, "rb") as f:
                    shutil.copyfileobj(f, self.wfile)
            else:
                self._kirim(404, {"galat": "berkas tidak ada"})
        elif jalur.startswith("/aset/"):
            berkas = AKAR / "aset" / Path(jalur).name
            if berkas.exists():
                self._kirim(200, berkas.read_bytes(), "image/png")
            else:
                self._kirim(404, {"galat": "aset tidak ada"})
        else:
            self._kirim(404, {"galat": "tidak ditemukan"})

    def do_POST(self):
        try:
            data = self._badan_json()
            self._query = self.path.split("?", 1)[1] if "?" in self.path else ""
            self.path = self.path.split("?", 1)[0]
            if not self._kode_ok():
                self._kirim(401, {"galat": "kode akses salah/kurang"}); return
            if self.path == "/api/metadata":
                meta = buat_metadata(data.get("html", ""))
                self._kirim(200, {"metadata": meta, "masalah": validasi_metadata(meta)})
            elif self.path == "/api/ide":
                if not self._kode_ok():
                    self._kirim(401, {"galat": "kode akses salah/kurang"}); return
                import studio as studio_mod, batch as batch_mod
                ide = data.get("ide") or []
                if isinstance(ide, str):
                    ide = [b.strip() for b in ide.splitlines() if b.strip()]
                preset = data.get("preset") or {}
                daftar = [batch_mod.ide_ke_item(i, preset) for i in ide]
                ids = studio_mod.tambah_batch(daftar)
                self._kirim(200, {"masuk": ids, "item": daftar})
            elif self.path == "/api/tambah-batch":
                import studio as studio_mod
                daftar = data.get("batch") or [data]
                ids = studio_mod.tambah_batch(daftar)
                self._kirim(200, {"masuk": ids})
            elif self.path == "/api/validasi":
                self._kirim(200, {"masalah": validasi_metadata(data)})
            elif self.path == "/api/render":
                with KUNCI:
                    if STATUS["keadaan"] == "Render":
                        self._kirim(409, {"galat": "render lain sedang berjalan"}); return
                meta = buat_metadata(data.get("html", ""))
                threading.Thread(target=self._render_aman, args=(data, meta),
                                 daemon=True).start()
                self._kirim(200, {"mulai": True})
            elif self.path == "/api/frame":
                gambar = tangkap_frame(
                    data.get("html", ""), int(data.get("lebar", 1920)),
                    int(data.get("tinggi", 1080)), float(data.get("t_ms", 0)),
                    data.get("format", "png"), data.get("latar", "#000000"))
                tipe = "image/jpeg" if data.get("format") == "jpg" else "image/png"
                self._kirim(200, gambar, tipe)
            else:
                self._kirim(404, {"galat": "tidak ditemukan"})
        except Exception as e:
            self._kirim(500, {"galat": str(e)})

    def _render_aman(self, data, meta):
        try:
            render(data.get("html", ""), int(data.get("lebar", 1920)),
                   int(data.get("tinggi", 1080)), int(data.get("fps", 60)),
                   float(data.get("durasi", 8)),
                   data.get("nama_dasar") or meta["filename_base"],
                   data.get("latar", "#000000"))
        except Exception:
            pass  # sudah tercatat di STATUS/log

def utama():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Penangan)
    url = f"http://127.0.0.1:{PORT}"
    print(f"Motion Studio Disa v2 berjalan di {url}  (Ctrl+C untuk berhenti)")
    print("Browser render:", cari_browser() or "TIDAK DITEMUKAN — pasang Chrome")
    print("ffmpeg:", shutil.which("ffmpeg") or "TIDAK DITEMUKAN")
    if "--tanpa-browser" not in sys.argv:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBerhenti.")

if __name__ == "__main__":
    utama()
