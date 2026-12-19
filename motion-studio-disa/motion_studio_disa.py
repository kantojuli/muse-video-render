#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Motion Studio Disa — generator video motion otomatis.
Dibangun dari nol untuk Disa. Render memakai ffmpeg.
Mode GUI (tkinter) dan CLI. Lihat README.md.
"""
import argparse, math, os, random, shutil, subprocess, sys, tempfile

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError:
    print("Pillow belum terpasang. Jalankan: pip install Pillow")
    raise SystemExit(1)

RESOLUSI = {"720p": (1280, 720), "1080p": (1920, 1080), "4K": (3840, 2160)}
TEMPLATE = ["zoom", "kinetik", "gelembung", "neon", "slideshow", "lirik"]
NAMA_TEMPLATE = {
    "zoom": "Zoom Sinematik",
    "kinetik": "Teks Kinetik",
    "gelembung": "Gelembung / Partikel",
    "neon": "Gradasi Neon",
    "slideshow": "Slideshow Foto",
    "lirik": "Lirik / Karaoke",
}


def cari_font(bold=True):
    kandidat = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for k in kandidat:
        if os.path.exists(k):
            return k
    return None


def font(ukuran, bold=True):
    p = cari_font(bold)
    return ImageFont.truetype(p, ukuran) if p else ImageFont.load_default()


def bungkus(draw, teks, fnt, lebar_maks):
    baris, kini = [], ""
    for kata in teks.split():
        coba = (kini + " " + kata).strip()
        if draw.textlength(coba, font=fnt) <= lebar_maks or not kini:
            kini = coba
        else:
            baris.append(kini); kini = kata
    if kini:
        baris.append(kini)
    return baris or [""]


def gradasi(w, h, atas, bawah):
    img = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(h - 1, 1)
        img.putpixel((0, y), tuple(int(atas[i] + (bawah[i] - atas[i]) * t) for i in range(3)))
    return img.resize((w, h))


def latar_gradasi(w, h, gaya):
    if gaya == "neon":
        img = gradasi(w, h, (10, 0, 40), (60, 0, 90))
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(6):
            y = int(h * (0.15 + 0.14 * i))
            warna = [(0, 255, 255), (255, 0, 200), (120, 0, 255)][i % 3]
            d.line([(0, y), (w, y - h // 6)], fill=warna + (70,), width=max(2, h // 180))
        return img.filter(ImageFilter.GaussianBlur(max(2, w // 480)))
    if gaya == "kinetik":
        return gradasi(w, h, (8, 8, 14), (24, 24, 38))
    return gradasi(w, h, (12, 18, 38), (4, 6, 16))


def latar_gelembung(w, h, benih=7):
    img = gradasi(w, h, (16, 24, 64), (40, 8, 64))
    d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(benih)
    for _ in range(90):
        r = rnd.randint(w // 160, w // 28)
        x, y = rnd.randint(-r, w), rnd.randint(-r, h)
        warna = rnd.choice([(120, 200, 255), (255, 150, 230), (160, 255, 220)])
        d.ellipse([x, y, x + r, y + r], outline=warna + (110,), width=max(1, r // 14))
        d.ellipse([x + r // 4, y + r // 5, x + r // 2, y + r // 2], fill=(255, 255, 255, 60))
    return img.filter(ImageFilter.GaussianBlur(1))


def siapkan_latar(w, h, gambar, gaya, folder):
    """Kembalikan path PNG latar ukuran w x h (diperbesar 1.25x untuk ruang gerak)."""
    W, H = int(w * 1.25), int(h * 1.25)
    if gambar and os.path.exists(gambar):
        img = Image.open(gambar).convert("RGB")
        skala = max(W / img.width, H / img.height)
        img = img.resize((int(img.width * skala) + 1, int(img.height * skala) + 1))
        x, y = (img.width - W) // 2, (img.height - H) // 2
        img = img.crop((x, y, x + W, y + H))
        gelap = Image.new("RGB", (W, H), (0, 0, 0))
        img = Image.blend(img, gelap, 0.28)
    elif gaya == "gelembung":
        img = latar_gelembung(W, H)
    else:
        img = latar_gradasi(W, H, gaya)
    p = os.path.join(folder, "latar.png")
    img.save(p)
    return p


def lapisan_teks(w, h, judul, subjudul, folder, gaya="biasa"):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ukuran = max(28, int(h * 0.085))
    f_judul = font(ukuran, True)
    baris = bungkus(d, judul, f_judul, int(w * 0.84))
    while len(baris) > 3 and ukuran > 24:
        ukuran = int(ukuran * 0.88); f_judul = font(ukuran, True)
        baris = bungkus(d, judul, f_judul, int(w * 0.84))
    tinggi_baris = int(ukuran * 1.22)
    total = tinggi_baris * len(baris)
    y = (h - total) // 2 - (int(h * 0.04) if subjudul else 0)
    warna = (0, 255, 240, 255) if gaya == "neon" else (255, 255, 255, 255)
    for b in baris:
        lebar = d.textlength(b, font=f_judul)
        d.text(((w - lebar) / 2 + 3, y + 3), b, font=f_judul, fill=(0, 0, 0, 170))
        d.text(((w - lebar) / 2, y), b, font=f_judul, fill=warna)
        y += tinggi_baris
    if subjudul:
        f_sub = font(max(18, int(h * 0.038)), False)
        for b in bungkus(d, subjudul, f_sub, int(w * 0.8)):
            lebar = d.textlength(b, font=f_sub)
            d.text(((w - lebar) / 2, y + int(h * 0.02)), b, font=f_sub,
                   fill=(220, 228, 255, 235))
            y += int(h * 0.05)
    if gaya == "neon":
        cahaya = img.filter(ImageFilter.GaussianBlur(max(4, w // 240)))
        img = Image.alpha_composite(cahaya, img)
    p = os.path.join(folder, "teks.png")
    img.save(p)
    return p


def esc(p):
    return p.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def bangun_filter(template, w, h, fps, durasi, jumlah_foto=1):
    """Filtergraph video; input 0=latar/foto, 1=teks (kecuali slideshow & lirik)."""
    fr = int(durasi * fps)
    if template == "zoom":
        return (f"[0:v]zoompan=z='min(1+0.0009*on,1.22)':x='iw/2-(iw/zoom/2)':"
                f"y='ih/2-(ih/zoom/2)':d={fr}:s={w}x{h}:fps={fps}[bg];"
                f"[1:v]fade=t=in:st=0.4:d=0.8:alpha=1,fade=t=out:st={max(durasi-0.8,0.5)}:d=0.8:alpha=1[tx];"
                f"[bg][tx]overlay=0:0,format=yuv420p[v]")
    if template == "kinetik":
        return (f"[0:v]crop={w}:{h}:x='(iw-{w})*min(t/2.5,1)':y='(ih-{h})/2',fps={fps}[bg];"
                f"[1:v]fade=t=in:st=0.2:d=0.5:alpha=1[tx];"
                f"[bg][tx]overlay=x='if(lt(t,0.9),-W+W*t/0.9,0)':y=0,format=yuv420p[v]")
    if template == "gelembung":
        return (f"[0:v]crop={w}:{h}:x='(iw-{w})/2':y='(ih-{h})*(1-min(t/{durasi},1))',fps={fps}[bg];"
                f"[1:v]fade=t=in:st=0.5:d=1:alpha=1[tx];"
                f"[bg][tx]overlay=0:0,format=yuv420p[v]")
    if template == "neon":
        return (f"[0:v]crop={w}:{h},hue=h='t*18',fps={fps}[bg];"
                f"[1:v]fade=t=in:st=0.3:d=0.7:alpha=1[tx];"
                f"[bg][tx]overlay=0:0,format=yuv420p[v]")
    raise ValueError(template)


def render(judul, subjudul="", gambar=None, musik=None, template="zoom",
           resolusi="1080p", fps=60, durasi=10.0, keluaran="hasil.mp4",
           lirik=None, foto=None, log=print):
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg tidak ditemukan di PATH. Pasang ffmpeg dulu (lihat README).")
    w, h = RESOLUSI[resolusi]
    folder = tempfile.mkdtemp(prefix="motion-studio-disa-")
    try:
        masukan, filtergraph = [], None
        if template == "slideshow":
            daftar = foto or ([gambar] if gambar else [])
            if not daftar:
                raise RuntimeError("Template slideshow butuh minimal 1 foto (--foto a.jpg,b.jpg).")
            per = max(durasi / len(daftar), 1.0)
            for i, f in enumerate(daftar):
                p = siapkan_latar(w, h, f, "zoom", folder)
                os.rename(p, os.path.join(folder, f"foto{i}.png"))
                masukan += ["-loop", "1", "-t", str(per + 1), "-i",
                            os.path.join(folder, f"foto{i}.png")]
            teks = lapisan_teks(w, h, judul, subjudul, folder)
            masukan += ["-loop", "1", "-t", str(durasi), "-i", teks]
            bagian, label = [], []
            for i in range(len(daftar)):
                bagian.append(f"[{i}:v]crop={w}:{h}:x='(iw-{w})*min(t/{per},1)':"
                              f"y='(ih-{h})/2',fps={fps},setsar=1[s{i}]")
                label.append(f"[s{i}]")
            if len(daftar) > 1:
                rantai, kini = [], "s0"
                for i in range(1, len(daftar)):
                    keluar = f"x{i}"
                    rantai.append(f"[{kini}][s{i}]xfade=transition=fade:"
                                  f"duration=0.8:offset={per*i-0.8:.2f}[{keluar}]")
                    kini = keluar
                bagian += rantai
                akhir = kini
            else:
                akhir = "s0"
            bagian.append(f"[{len(daftar)}:v]fade=t=in:st=0.5:d=0.8:alpha=1[tx]")
            bagian.append(f"[{akhir}][tx]overlay=0:0,trim=duration={durasi},"
                          f"setpts=PTS-STARTPTS,format=yuv420p[v]")
            filtergraph = ";".join(bagian)
        elif template == "lirik":
            latar = siapkan_latar(w, h, gambar, "kinetik", folder)
            masukan += ["-loop", "1", "-t", str(durasi), "-i", latar]
            baris = [b.strip() for b in (lirik or judul).split("|") if b.strip()]
            per = durasi / max(len(baris), 1)
            fnt = cari_font(True) or ""
            rantai = [f"[0:v]crop={w}:{h},fps={fps}[bg0]"]
            for i, b in enumerate(baris):
                aman = b.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
                rantai.append(
                    f"[bg{i}]drawtext=fontfile='{esc(fnt)}':text='{aman}':"
                    f"fontsize={int(h*0.07)}:fontcolor=white:borderw=3:bordercolor=black:"
                    f"x=(w-text_w)/2:y=h*0.78:enable='between(t,{i*per:.2f},{(i+1)*per:.2f})'[bg{i+1}]")
            rantai.append(f"[bg{len(baris)}]format=yuv420p[v]")
            filtergraph = ";".join(rantai)
        else:
            gaya = {"zoom": "biasa", "kinetik": "kinetik",
                    "gelembung": "gelembung", "neon": "neon"}[template]
            latar = siapkan_latar(w, h, gambar, gaya, folder)
            teks = lapisan_teks(w, h, judul, subjudul, folder,
                                "neon" if template == "neon" else "biasa")
            masukan += ["-loop", "1", "-t", str(durasi), "-i", latar,
                        "-loop", "1", "-t", str(durasi), "-i", teks]
            filtergraph = bangun_filter(template, w, h, fps, durasi)

        perintah = ["ffmpeg", "-y", "-hide_banner"] + masukan
        if musik and os.path.exists(musik):
            perintah += ["-stream_loop", "-1", "-i", musik]
            filtergraph += (f";[{len(masukan)//5}:a]loudnorm=I=-14:TP=-1.5:LRA=11,"
                            f"atrim=duration={durasi}[a]")
            audio = ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
        else:
            perintah += ["-f", "lavfi", "-t", str(durasi),
                         "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]
            audio = ["-map", f"{len(masukan)//5}:a", "-c:a", "aac", "-b:a", "128k"]
        perintah += ["-filter_complex", filtergraph, "-map", "[v]"] + audio + [
            "-t", str(durasi), "-r", str(fps), "-c:v", "libx264",
            "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", keluaran]
        log("Menjalankan ffmpeg…")
        hasil = subprocess.run(perintah, capture_output=True, text=True)
        if hasil.returncode != 0:
            raise RuntimeError("ffmpeg gagal:\n" + hasil.stderr[-3000:])
        log(f"Selesai: {keluaran}")
        return keluaran
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    jendela = tk.Tk()
    jendela.title("Motion Studio Disa")
    jendela.geometry("560x620")
    ikon = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aset", "ikon.png")
    if os.path.exists(ikon):
        try:
            jendela.iconphoto(True, tk.PhotoImage(file=ikon))
        except Exception:
            pass
    isian = {}
    baris = 0
    def tambah(label, kunci, bawaan=""):
        nonlocal baris
        tk.Label(jendela, text=label, anchor="w").grid(row=baris, column=0, sticky="w", padx=10, pady=4)
        e = tk.Entry(jendela, width=46); e.insert(0, bawaan)
        e.grid(row=baris, column=1, padx=10, pady=4)
        isian[kunci] = e; baris += 1
        return e
    tambah("Judul", "judul", "Judul Video Saya")
    tambah("Subjudul", "subjudul", "")
    tambah("Gambar latar (opsional)", "gambar")
    tambah("Musik (opsional)", "musik")
    tambah("Foto slideshow (pisah koma)", "foto")
    tambah("Lirik (pisah tanda |)", "lirik")
    pilihan = {}
    for label, kunci, opsi, bawaan in [
            ("Template", "template", [NAMA_TEMPLATE[t] for t in TEMPLATE], NAMA_TEMPLATE["zoom"]),
            ("Resolusi", "resolusi", list(RESOLUSI), "1080p"),
            ("FPS", "fps", ["30", "60"], "60")]:
        tk.Label(jendela, text=label, anchor="w").grid(row=baris, column=0, sticky="w", padx=10, pady=4)
        c = ttk.Combobox(jendela, values=opsi, state="readonly", width=43)
        c.set(bawaan); c.grid(row=baris, column=1, padx=10, pady=4)
        pilihan[kunci] = c; baris += 1
    tambah("Durasi (detik)", "durasi", "10")
    tambah("Berkas keluaran", "keluaran", "hasil.mp4")
    status = tk.Label(jendela, text="Siap.", anchor="w", wraplength=520)
    status.grid(row=baris + 1, column=0, columnspan=2, padx=10, pady=8, sticky="w")

    def mulai():
        nama2kunci = {v: k for k, v in NAMA_TEMPLATE.items()}
        try:
            status.config(text="Merender… tunggu sampai selesai.")
            jendela.update()
            render(isian["judul"].get(), isian["subjudul"].get(),
                   isian["gambar"].get() or None, isian["musik"].get() or None,
                   nama2kunci[pilihan["template"].get()], pilihan["resolusi"].get(),
                   int(pilihan["fps"].get()), float(isian["durasi"].get()),
                   isian["keluaran"].get(), isian["lirik"].get() or None,
                   [f.strip() for f in isian["foto"].get().split(",") if f.strip()] or None)
            status.config(text=f"Selesai: {isian['keluaran'].get()}")
            messagebox.showinfo("Motion Studio Disa", "Video selesai dibuat.")
        except Exception as e:
            status.config(text=f"Gagal: {e}")
            messagebox.showerror("Motion Studio Disa", str(e))
    tk.Button(jendela, text="Buat Video", command=mulai, width=24).grid(
        row=baris, column=1, padx=10, pady=10, sticky="e")
    jendela.mainloop()


def main():
    p = argparse.ArgumentParser(description="Motion Studio Disa — generator video motion otomatis")
    p.add_argument("--judul", default="Judul Video Saya")
    p.add_argument("--subjudul", default="")
    p.add_argument("--gambar", help="gambar latar (jpg/png)")
    p.add_argument("--musik", help="musik latar (mp3/wav), dinormalkan -14 LUFS")
    p.add_argument("--template", choices=TEMPLATE, default="zoom")
    p.add_argument("--resolusi", choices=list(RESOLUSI), default="1080p")
    p.add_argument("--fps", type=int, choices=[30, 60], default=60)
    p.add_argument("--durasi", type=float, default=10.0)
    p.add_argument("--keluaran", default="hasil.mp4")
    p.add_argument("--lirik", help="baris lirik dipisah tanda |")
    p.add_argument("--foto", help="daftar foto slideshow dipisah koma")
    p.add_argument("--gui", action="store_true", help="buka antarmuka grafis")
    a = p.parse_args()
    if a.gui or len(sys.argv) == 1:
        gui(); return
    render(a.judul, a.subjudul, a.gambar, a.musik, a.template, a.resolusi,
           a.fps, a.durasi, a.keluaran, a.lirik,
           [f.strip() for f in a.foto.split(",") if f.strip()] if a.foto else None)


if __name__ == "__main__":
    main()
