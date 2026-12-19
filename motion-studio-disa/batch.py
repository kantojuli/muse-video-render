#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batch generator Motion Studio Disa — generator template parametrik.

Dari daftar tema (JSON/CSV) menghasilkan berkas animasi HTML siap render
+ metadata microstock standar (judul <=200 karakter, deskripsi 1-2 kalimat,
45 keyword terurut relevansi, kategori, nama berkas bersih).

8 keluarga animasi abstrak hasil kode sendiri (tanpa wajah, tanpa merek,
tanpa watermark): countdown-hud, partikel-neon, gelombang-audio,
teks-kinetik, cincin-teknologi, hujan-kode, gelembung, gradasi-bergerak.
Deterministik dari seed; opsi loop mulus (fase dari t/durasi, frame
awal = frame akhir); teks di dalam margin aman 8%.
"""
import csv, hashlib, io, json, random, re
from pathlib import Path

AKAR = Path(__file__).resolve().parent

PALET = {
    "neon": ["#00e5ff", "#ff2fb3", "#7c4dff", "#00ffa3"],
    "emas": ["#ffd54f", "#ff8f00", "#fff8e1", "#ff6f00"],
    "laut": ["#00bcd4", "#0288d1", "#80deea", "#e0f7fa"],
    "api": ["#ff5722", "#ff9800", "#ffc107", "#ff1744"],
    "ungu": ["#b388ff", "#7c4dff", "#ea80fc", "#651fff"],
    "hijau": ["#00e676", "#00bfa5", "#b9f6ca", "#64dd17"],
    "merah": ["#ff1744", "#ff5252", "#ff8a80", "#d50000"],
    "biru": ["#2979ff", "#00b0ff", "#82b1ff", "#304ffe"],
    "pink": ["#ff80ab", "#ff4081", "#ffc1e3", "#f50057"],
    "teal": ["#00bfa5", "#00897b", "#64ffda", "#00695c"],
    "coral": ["#ff8a65", "#ff7043", "#ffccbc", "#f4511e"],
    "amber": ["#ffca28", "#ffa000", "#ffe082", "#ff8f00"],
    "mint": ["#69f0ae", "#00e676", "#b9f6ca", "#00c853"],
    "perak": ["#cfd8dc", "#90a4ae", "#eceff1", "#78909c"],
    "putih": ["#ffffff", "#e0f2f1", "#b2dfdb", "#80cbc4"],
}
WARNA_EN = {"neon":"neon","emas":"gold","laut":"ocean","api":"fire","ungu":"purple",
    "hijau":"green","merah":"red","biru":"blue","pastel":"pastel","putih":"white",
    "hitam":"black","kuning":"yellow","oranye":"orange","pink":"pink","perak":"silver",
    "teal":"teal","coral":"coral","amber":"amber","mint":"mint"}
# kata Indonesia / tidak akurat yang tidak boleh masuk metadata Inggris
KATA_TERLARANG = {"transparent"} | set(WARNA_EN) - {"neon","pastel","pink"}
KELUARGA = {
    "countdown-hud": ("Futuristic Countdown HUD", "Technology",
        ["countdown","hud","timer","futuristic","interface","digital","neon","circle","technology","sci-fi"]),
    "partikel-neon": ("Floating Neon Particles", "Backgrounds",
        ["particles","neon","glowing","abstract","background","bokeh","light","floating","dark","energy"]),
    "gelombang-audio": ("Digital Audio Waveform", "Technology",
        ["audio wave","sound wave","equalizer","music","digital","frequency","bars","visualizer","rhythm","neon"]),
    "teks-kinetik": ("Modern Kinetic Typography", "Motion Graphics",
        ["kinetic typography","text animation","title","modern","bold","letters","intro","dynamic","typography","motion"]),
    "cincin-teknologi": ("Rotating Technology Rings", "Technology",
        ["tech ring","circle","hud","rotating","digital","interface","futuristic","loading","abstract","neon"]),
    "hujan-kode": ("Digital Code Rain", "Technology",
        ["code rain","matrix","digital","programming","data","hacker","technology","falling","binary","cyber"]),
    "gelembung": ("Soft Floating Bubbles", "Backgrounds",
        ["bubbles","floating","soft","abstract","background","air","rising","light","dreamy","clean"]),
    "gradasi-bergerak": ("Flowing Color Gradient", "Backgrounds",
        ["gradient","colorful","abstract","background","flowing","smooth","vibrant","blur","modern","loop"]),
    "lampion-imlek": ("Chinese New Year Lanterns", "Holidays",
        ["chinese new year","lanterns","lunar new year","red lantern","gold coins","celebration","festival","asia","prosperity","fireworks"]),
    "ramadan-masjid": ("Ramadan Mosque Crescent Moon", "Holidays",
        ["ramadan","mosque","crescent moon","islamic","lantern","eid","night sky","stars","religion","celebration"]),
    "kembang-api": ("New Year Fireworks Skyline", "Holidays",
        ["fireworks","new year","celebration","night sky","skyline","party","festival","sparks","midnight","colorful"]),
    "pohon-natal": ("Christmas Tree Snowfall", "Holidays",
        ["christmas tree","christmas","snowfall","ornaments","winter","holiday","gifts","star","celebration","december"]),
    "ketupat-lebaran": ("Eid Ketupat Lanterns", "Holidays",
        ["eid mubarak","ketupat","lebaran","islamic","crescent","mosque","celebration","ramadan","festival","greeting"]),
    "hati-valentine": ("Floating Valentine Hearts", "Holidays",
        ["valentine","hearts","love","romance","pink hearts","floating","wedding","anniversary","bokeh","celebration"]),
    "labu-halloween": ("Halloween Pumpkins Moon", "Holidays",
        ["halloween","pumpkins","jack o lantern","full moon","bats","october","spooky","autumn","night","celebration"]),
    "sakura": ("Cherry Blossom Petals", "Nature",
        ["cherry blossom","sakura","petals","spring","japan","pink flowers","branch","falling petals","nature","hanami"]),
}
KELUARGA_TEMA = {"lampion-imlek","ramadan-masjid","kembang-api","pohon-natal",
    "ketupat-lebaran","hati-valentine","labu-halloween","sakura"}
KATA_TAMBAHAN = ["motion graphics","animation","background video","loop","seamless loop",
    "abstract background","video template","intro","overlay","digital art","full hd","seamless",
    "stock footage","visual effect","design element","presentation background",
    "social media","youtube background","promotional","advertising","screen saver",
    "wallpaper","dynamic","energy","glow","dark background","colorful","modern design",
    "technology background","creative","multimedia","broadcast","streaming","event background",
    "title background","lower third","transition","ambient","calm","elegant"]

RESOLUSI = {"720p": (1280,720), "1080p": (1920,1080), "4k": (3840,2160),
            "vertikal": (1080,1920), "persegi": (1080,1080)}

def slug(teks):
    return re.sub(r"[^a-z0-9]+","-",str(teks).lower()).strip("-")[:60] or "animasi"

def metadata(item, keluarga, warna_nama):
    nama_kel, kategori, kata_inti = KELUARGA[keluarga]
    warna_en = WARNA_EN.get(str(warna_nama).lower(), str(warna_nama).lower())
    tema = str(item.get("tema") or nama_kel).strip()
    judul = str(item.get("judul") or
        f"{warna_en.title()} {nama_kel} Abstract Animated Video Background Loop").strip()
    judul = re.sub(r"\s+"," ",judul)[:200]
    deskripsi = str(item.get("deskripsi") or
        f"{nama_kel} animation in {warna_en} tones on a dark background, "
        f"moving smoothly in a seamless loop. Suitable as an intro, "
        f"presentation, broadcast and social media background. "
        f"Code-rendered motion graphic.").strip()
    kata = []
    for k in list(item.get("keyword") or []) + kata_inti + [warna_en] + KATA_TAMBAHAN:
        k = str(k).strip().lower()
        if any(w in KATA_TERLARANG for w in k.split()):
            continue
        if k and k not in kata:
            kata.append(k)
    kata = kata[:45]
    sidik = hashlib.md5(tema.encode()).hexdigest()[:6]
    return {"filename_base": slug(item.get("nama_berkas") or f"{nama_kel}-{warna_en}-{sidik}"),
            "title": judul, "description": deskripsi, "keywords": kata,
            "category": str(item.get("kategori") or kategori)}

# --- badan animasi canvas per keluarga; P = parameter, T = fase 0..1 (loop) ---
BADAN = {
"countdown-hud": """
 const sisa=Math.max(0,Math.ceil(P.durasi*(1-T)));const cx=W/2,cy=H/2,R=Math.min(W,H)*0.34;
 for(let i=0;i<3;i++){ctx.beginPath();ctx.arc(cx,cy,R*(1-i*0.13),T*6.283*(i%2?-1:1),T*6.283*(i%2?-1:1)+4.2);
  ctx.strokeStyle=P.warna[i%4];ctx.lineWidth=Math.max(3,H*0.008);ctx.shadowColor=P.warna[i%4];ctx.shadowBlur=24;ctx.stroke();}
 ctx.shadowBlur=0;ctx.fillStyle='#fff';ctx.font='700 '+H*0.30+'px Arial';ctx.textAlign='center';ctx.textBaseline='middle';
 ctx.fillText(sisa,cx,cy);teks(P.teks,H*0.86,H*0.045);partikel(50);""",
"partikel-neon": """
 for(let i=0;i<140;i++){const r=acak(i),x=((r[0]+T*0.05*P.kecepatan)%1)*W,
  y=((r[1]-T*0.08*P.kecepatan)%1+1)%1*H,s=(2+r[2]*7)*(H/1080);
  ctx.beginPath();ctx.arc(x,y,s,0,6.283);ctx.fillStyle=P.warna[i%4];
  ctx.globalAlpha=0.35+0.65*Math.abs(Math.sin(6.283*(T+r[3])));ctx.shadowColor=P.warna[i%4];ctx.shadowBlur=18;ctx.fill();}
 ctx.globalAlpha=1;ctx.shadowBlur=0;teks(P.teks,H*0.5,H*0.07);""",
"gelombang-audio": """
 const n=64,bw=W*0.84/n;for(let i=0;i<n;i++){const f=Math.sin(6.283*(T*2*P.kecepatan+i/n*3))*
  Math.sin(6.283*(i/n*1.5-T));const h=H*(0.08+0.30*Math.abs(f));const x=W*0.08+i*bw;
  ctx.fillStyle=P.warna[i%4];ctx.shadowColor=P.warna[i%4];ctx.shadowBlur=14;
  ctx.fillRect(x,H/2-h/2,bw*0.62,h);}ctx.shadowBlur=0;teks(P.teks,H*0.86,H*0.05);""",
"teks-kinetik": """
 const kata=(P.teks||'MOTION').toUpperCase().split(' ');ctx.textAlign='center';ctx.textBaseline='middle';
 kata.forEach((k,i)=>{const f=(T*P.kecepatan+i/kata.length)%1;const skala=0.6+0.7*Math.sin(Math.PI*Math.min(1,f*1.4));
  ctx.save();ctx.translate(W/2,H*(0.5+(i-(kata.length-1)/2)*0.16));ctx.scale(skala,skala);
  ctx.globalAlpha=Math.min(1,f*4);ctx.fillStyle=P.warna[i%4];ctx.shadowColor=P.warna[i%4];ctx.shadowBlur=26;
  ctx.font='900 '+H*0.11+'px Arial';ctx.fillText(k,0,0);ctx.restore();});ctx.globalAlpha=1;partikel(36);""",
"cincin-teknologi": """
 const cx=W/2,cy=H/2;for(let i=0;i<5;i++){const R=Math.min(W,H)*(0.14+i*0.07);
  const arah=i%2?-1:1;for(let j=0;j<3;j++){const a0=6.283*(T*P.kecepatan*arah+j/3+i*0.07);
   ctx.beginPath();ctx.arc(cx,cy,R,a0,a0+1.5);ctx.strokeStyle=P.warna[(i+j)%4];
   ctx.lineWidth=Math.max(2,H*0.006);ctx.shadowColor=P.warna[(i+j)%4];ctx.shadowBlur=16;ctx.stroke();}}
 ctx.shadowBlur=0;ctx.beginPath();ctx.arc(cx,cy,H*0.035,0,6.283);ctx.fillStyle='#fff';ctx.fill();
 teks(P.teks,H*0.88,H*0.045);""",
"hujan-kode": """
 ctx.font='700 '+H*0.028+'px monospace';ctx.textAlign='center';
 const aksara='01<>/{}[]#$%&*+=ABCDEF';const kolom=42;
 for(let i=0;i<kolom;i++){const r=acak(i);const x=W*(0.04+0.92*i/(kolom-1));
  for(let j=0;j<16;j++){const y=(((r[1]+T*P.kecepatan*(0.5+r[0])+j/16)%1))*H;
   ctx.globalAlpha=1-j/16;ctx.fillStyle=j?P.warna[i%4]:'#ffffff';
   ctx.fillText(aksara[Math.floor(acak(i*31+j+Math.floor(T*8))[2]*aksara.length)%aksara.length],x,y);}}
 ctx.globalAlpha=1;teks(P.teks,H*0.5,H*0.065);""",
"gelembung": """
 for(let i=0;i<70;i++){const r=acak(i);const x=(r[0]+0.03*Math.sin(6.283*(T+r[3])))*W;
  const y=(((r[1]-T*0.12*P.kecepatan)%1)+1)%1*H;const s=(8+r[2]*46)*(H/1080);
  ctx.beginPath();ctx.arc(x,y,s,0,6.283);ctx.strokeStyle=P.warna[i%4];ctx.lineWidth=2;
  ctx.globalAlpha=0.25+0.5*r[3];ctx.stroke();
  ctx.beginPath();ctx.arc(x-s*0.35,y-s*0.35,s*0.22,0,6.283);ctx.fillStyle='rgba(255,255,255,.55)';ctx.fill();}
 ctx.globalAlpha=1;teks(P.teks,H*0.5,H*0.065);""",
"gradasi-bergerak": """
 for(let i=0;i<5;i++){const r=acak(i+7);const x=W*(0.5+0.42*Math.sin(6.283*(T*P.kecepatan+r[0])));
  const y=H*(0.5+0.42*Math.cos(6.283*(T*P.kecepatan+r[1])));const R=Math.max(W,H)*0.55;
  const g=ctx.createRadialGradient(x,y,0,x,y,R);g.addColorStop(0,P.warna[i%4]+'cc');
  g.addColorStop(1,'transparent');ctx.globalCompositeOperation='lighter';
  ctx.fillStyle=g;ctx.fillRect(0,0,W,H);}
 ctx.globalCompositeOperation='source-over';teks(P.teks,H*0.5,H*0.07);""",
"lampion-imlek": """
 const g=ctx.createLinearGradient(0,0,0,H);g.addColorStop(0,'#2b0505');g.addColorStop(1,'#5c0a0a');
 ctx.fillStyle=g;ctx.fillRect(0,0,W,H);partikel(40);
 const n=7+Math.floor(acak(1)[0]*4);
 for(let i=0;i<n;i++){const r=acak(i+3);const x=W*(0.08+0.84*i/(n-1))+Math.sin(6.283*(T+r[3]))*W*0.012;
  const tali=H*(0.06+r[1]*0.22),cy=tali+H*0.11,s=H*(0.075+r[2]*0.05);
  ctx.strokeStyle='#ffd54f';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,cy-s*0.8);ctx.stroke();
  const lg=ctx.createRadialGradient(x,cy,2,x,cy,s*1.3);lg.addColorStop(0,'#ff8a65');lg.addColorStop(0.6,'#e53935');lg.addColorStop(1,'#8e0000');
  ctx.fillStyle=lg;ctx.shadowColor='#ff5722';ctx.shadowBlur=34;
  ctx.beginPath();ctx.ellipse(x,cy,s*0.82,s,0,0,6.283);ctx.fill();ctx.shadowBlur=0;
  ctx.strokeStyle='rgba(255,213,79,.75)';ctx.lineWidth=2;
  for(let k=-2;k<=2;k++){ctx.beginPath();ctx.ellipse(x,cy,Math.abs(k)*s*0.3+2,s,0,0,6.283);ctx.stroke();}
  ctx.fillStyle='#ffd54f';ctx.fillRect(x-s*0.3,cy-s*1.06,s*0.6,s*0.16);ctx.fillRect(x-s*0.3,cy+s*0.9,s*0.6,s*0.16);
  ctx.strokeStyle='#ffca28';for(let k=-2;k<=2;k++){ctx.beginPath();ctx.moveTo(x+k*4,cy+s*1.06);
   ctx.lineTo(x+k*6+Math.sin(6.283*(T+r[3]))*6,cy+s*1.55);ctx.stroke();}}
 for(let i=0;i<26;i++){const r=acak(i+40);const x=r[0]*W,y=(((r[1]+T*(0.10+r[2]*0.12))%1))*H,s=H*(0.016+r[3]*0.014);
  ctx.save();ctx.translate(x,y);ctx.rotate(6.283*(T+r[3]));ctx.fillStyle='#ffd54f';ctx.shadowColor='#ffb300';ctx.shadowBlur=12;
  ctx.beginPath();ctx.arc(0,0,s,0,6.283);ctx.fill();ctx.fillStyle='#7f0000';ctx.fillRect(-s*0.32,-s*0.32,s*0.64,s*0.64);ctx.restore();}
 teks(P.teks,H*0.9,H*0.05);""",
"ramadan-masjid": """
 const g=ctx.createLinearGradient(0,0,0,H);g.addColorStop(0,'#04102e');g.addColorStop(0.7,'#0a2a4a');g.addColorStop(1,'#06281e');
 ctx.fillStyle=g;ctx.fillRect(0,0,W,H);
 for(let i=0;i<130;i++){const r=acak(i);ctx.globalAlpha=0.3+0.7*Math.abs(Math.sin(6.283*(T+r[3])));
  ctx.fillStyle='#fff8e1';ctx.beginPath();ctx.arc(r[0]*W,r[1]*H*0.62,1+r[2]*2.2,0,6.283);ctx.fill();}
 ctx.globalAlpha=1;const mx=W*(0.68+acak(2)[0]*0.14),my=H*0.24,mr=H*0.13;
 ctx.fillStyle='#ffe082';ctx.shadowColor='#ffca28';ctx.shadowBlur=46;
 ctx.beginPath();ctx.arc(mx,my,mr,0,6.283);ctx.fill();ctx.shadowBlur=0;
 ctx.fillStyle='#071a3d';ctx.beginPath();ctx.arc(mx+mr*0.42,my-mr*0.18,mr*0.86,0,6.283);ctx.fill();
 ctx.fillStyle='#ffe082';ctx.save();ctx.translate(mx+mr*1.15,my-mr*0.75);ctx.rotate(6.283*T*0.25);
 ctx.beginPath();for(let k=0;k<10;k++){const a=k*Math.PI/5-Math.PI/2,rr=k%2?mr*0.1:mr*0.24;
  ctx[k?'lineTo':'moveTo'](Math.cos(a)*rr,Math.sin(a)*rr);}ctx.closePath();ctx.fill();ctx.restore();
 const n=5+Math.floor(acak(5)[0]*3);
 for(let i=0;i<n;i++){const r=acak(i+11);const x=W*(0.1+0.8*i/(n-1))+Math.sin(6.283*(T+r[3]))*W*0.01;
  const cy=H*(0.16+r[1]*0.16),s=H*(0.045+r[2]*0.03);
  ctx.strokeStyle='#ffca28';ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,cy-s*1.5);ctx.stroke();
  ctx.fillStyle='rgba(255,167,38,.92)';ctx.shadowColor='#ff9800';ctx.shadowBlur=30;
  ctx.beginPath();ctx.moveTo(x-s*0.55,cy-s);ctx.lineTo(x+s*0.55,cy-s);ctx.lineTo(x+s*0.8,cy);
  ctx.lineTo(x+s*0.55,cy+s);ctx.lineTo(x-s*0.55,cy+s);ctx.lineTo(x-s*0.8,cy);ctx.closePath();ctx.fill();ctx.shadowBlur=0;
  ctx.strokeStyle='#6d4c00';ctx.lineWidth=2;ctx.stroke();
  ctx.beginPath();ctx.arc(x,cy,s*0.3,0,6.283);ctx.fillStyle='#fff3e0';ctx.fill();}
 ctx.fillStyle='#020b18';const dasar=H*0.92;
 ctx.fillRect(0,dasar,W,H-dasar);ctx.fillRect(W*0.3,H*0.68,W*0.4,dasar-H*0.68);
 ctx.beginPath();ctx.arc(W*0.5,H*0.68,W*0.13,Math.PI,0);ctx.fill();
 ctx.fillRect(W*0.495,H*0.42,W*0.01,H*0.14);
 ctx.beginPath();ctx.arc(W*0.5,H*0.42,H*0.028,0,6.283);ctx.fill();
 for(const fx of [0.16,0.8]){ctx.fillRect(W*fx,H*0.52,W*0.035,dasar-H*0.52);
  ctx.beginPath();ctx.moveTo(W*fx-W*0.012,H*0.52);ctx.lineTo(W*(fx+0.0175),H*0.4);
  ctx.lineTo(W*(fx+0.047),H*0.52);ctx.closePath();ctx.fill();
  ctx.fillRect(W*fx-W*0.01,H*0.6,W*0.055,H*0.02);}
 ctx.fillStyle='#ffca28';
 for(let i=0;i<9;i++){const wx=W*(0.35+i*0.0375);ctx.globalAlpha=0.65+0.35*Math.sin(6.283*(T+i/9));
  ctx.beginPath();ctx.arc(wx,H*0.8,H*0.016,Math.PI,0);ctx.fillRect(wx-H*0.016,H*0.8,H*0.032,H*0.05);ctx.fill();}
 ctx.globalAlpha=1;teks(P.teks,H*0.1,H*0.05);""",
"kembang-api": """
 const g=ctx.createLinearGradient(0,0,0,H);g.addColorStop(0,'#020617');g.addColorStop(1,'#172554');
 ctx.fillStyle=g;ctx.fillRect(0,0,W,H);partikel(60);
 const ledakan=6+Math.floor(acak(4)[0]*4);
 for(let b=0;b<ledakan;b++){const r=acak(b+21);const fase=(T*(0.7+r[2]*0.5)+r[3])%1;
  const cx=W*(0.1+r[0]*0.8),cy=H*(0.14+r[1]*0.42),R=H*(0.1+r[2]*0.17)*Math.sin(Math.PI*Math.min(1,fase*1.15));
  const warna=P.warna[b%4];ctx.globalAlpha=Math.max(0,1-fase*1.15);
  for(let i=0;i<42;i++){const a=i/42*6.283+r[3];const rr=R*(0.55+0.45*acak(b*50+i)[2]);
   const x=cx+Math.cos(a)*rr,y=cy+Math.sin(a)*rr+fase*fase*H*0.06;
   ctx.strokeStyle=warna;ctx.lineWidth=2.4;ctx.shadowColor=warna;ctx.shadowBlur=13;
   ctx.beginPath();ctx.moveTo(cx+Math.cos(a)*rr*0.82,cy+Math.sin(a)*rr*0.82+fase*fase*H*0.05);ctx.lineTo(x,y);ctx.stroke();
   ctx.fillStyle='#ffffff';ctx.beginPath();ctx.arc(x,y,2.2,0,6.283);ctx.fill();}}
 ctx.globalAlpha=1;ctx.shadowBlur=0;ctx.fillStyle='#010409';
 let x=0;for(let i=0;x<W;i++){const r=acak(i+80);const bw=W*(0.04+r[0]*0.05),bh=H*(0.1+r[1]*0.2);
  ctx.fillRect(x,H-bh,bw,bh);ctx.fillStyle='#ffd54f';
  for(let wy=0;wy<6;wy++)for(let wx=0;wx<3;wx++){if(acak(i*20+wy*3+wx)[2]>0.45)
   ctx.fillRect(x+bw*(0.18+wx*0.28),H-bh+H*0.02+wy*bh*0.14,bw*0.13,H*0.014);}
  ctx.fillStyle='#010409';x+=bw+W*0.006;}
 teks(P.teks,H*0.9,H*0.05);""",
"pohon-natal": """
 const g=ctx.createLinearGradient(0,0,0,H);g.addColorStop(0,'#03182b');g.addColorStop(1,'#0b3d2e');
 ctx.fillStyle=g;ctx.fillRect(0,0,W,H);
 for(let i=0;i<170;i++){const r=acak(i+7);const x=(r[0]+0.02*Math.sin(6.283*(T+r[3])))*W;
  const y=(((r[1]+T*(0.07+r[2]*0.1))%1))*H;ctx.globalAlpha=0.45+0.55*r[3];ctx.fillStyle='#ffffff';
  ctx.beginPath();ctx.arc(x,y,1.4+r[2]*3.2,0,6.283);ctx.fill();}
 ctx.globalAlpha=1;const cx=W*(0.42+acak(3)[0]*0.16),puncak=H*0.14,dasar=H*0.86;
 for(let lapis=0;lapis<4;lapis++){const y0=puncak+lapis*H*0.16,lebar=W*(0.09+lapis*0.055);
  const gg=ctx.createLinearGradient(cx-lebar,0,cx+lebar,0);
  gg.addColorStop(0,'#14532d');gg.addColorStop(0.5,'#22c55e');gg.addColorStop(1,'#14532d');
  ctx.fillStyle=gg;ctx.beginPath();ctx.moveTo(cx,y0);ctx.lineTo(cx+lebar,y0+H*0.24);
  ctx.lineTo(cx-lebar,y0+H*0.24);ctx.closePath();ctx.fill();}
 ctx.fillStyle='#6d4c41';ctx.fillRect(cx-W*0.018,dasar,W*0.036,H*0.07);
 ctx.save();ctx.translate(cx,puncak-H*0.035);ctx.rotate(Math.sin(6.283*T)*0.18);
 ctx.fillStyle='#ffd54f';ctx.shadowColor='#ffb300';ctx.shadowBlur=34;ctx.beginPath();
 for(let k=0;k<10;k++){const a=k*Math.PI/5-Math.PI/2,rr=k%2?H*0.02:H*0.05;
  ctx[k?'lineTo':'moveTo'](Math.cos(a)*rr,Math.sin(a)*rr);}ctx.closePath();ctx.fill();ctx.restore();
 for(let i=0;i<54;i++){const r=acak(i+31);const t=r[1],y=puncak+H*0.06+t*H*0.66;
  const lebar=W*(0.07+t*0.19),x=cx+(r[0]*2-1)*lebar*0.82;
  ctx.globalAlpha=0.45+0.55*Math.abs(Math.sin(6.283*(T*1.6+r[3])));
  ctx.fillStyle=P.warna[i%4];ctx.shadowColor=P.warna[i%4];ctx.shadowBlur=16;
  ctx.beginPath();ctx.arc(x,y,H*(0.01+r[2]*0.011),0,6.283);ctx.fill();}
 ctx.globalAlpha=1;ctx.shadowBlur=0;
 for(let i=0;i<5;i++){const r=acak(i+90);const bw=W*(0.055+r[0]*0.04),bh=H*(0.055+r[1]*0.04);
  const x=cx+(i-2)*W*0.11-bw/2,y=H*0.93-bh;ctx.fillStyle=P.warna[i%4];ctx.fillRect(x,y,bw,bh);
  ctx.fillStyle='#ffffff';ctx.fillRect(x+bw*0.44,y,bw*0.12,bh);ctx.fillRect(x,y+bh*0.42,bw,bh*0.14);}
 teks(P.teks,H*0.08,H*0.05);""",
"ketupat-lebaran": """
 const g=ctx.createLinearGradient(0,0,0,H);g.addColorStop(0,'#052e22');g.addColorStop(1,'#0a4d2e');
 ctx.fillStyle=g;ctx.fillRect(0,0,W,H);partikel(70);
 const mx=W*0.82,my=H*0.2,mr=H*0.1;ctx.fillStyle='#ffe082';ctx.shadowColor='#ffca28';ctx.shadowBlur=38;
 ctx.beginPath();ctx.arc(mx,my,mr,0,6.283);ctx.fill();ctx.shadowBlur=0;
 ctx.fillStyle='#063d2a';ctx.beginPath();ctx.arc(mx+mr*0.42,my-mr*0.16,mr*0.85,0,6.283);ctx.fill();
 const n=6+Math.floor(acak(6)[0]*4);
 for(let i=0;i<n;i++){const r=acak(i+15);const x=W*(0.08+0.72*i/(n-1))+Math.sin(6.283*(T+r[3]))*W*0.012;
  const cy=H*(0.3+r[1]*0.34),s=H*(0.085+r[2]*0.055);
  ctx.strokeStyle='#a7f3d0';ctx.lineWidth=2.5;ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,cy-s);ctx.stroke();
  ctx.save();ctx.translate(x,cy);ctx.rotate(Math.sin(6.283*(T+r[3]))*0.13);
  const kg=ctx.createLinearGradient(-s,-s,s,s);kg.addColorStop(0,'#a3e635');kg.addColorStop(0.55,'#65a30d');kg.addColorStop(1,'#3f6212');
  ctx.fillStyle=kg;ctx.shadowColor='#84cc16';ctx.shadowBlur=22;
  ctx.beginPath();ctx.moveTo(0,-s);ctx.lineTo(s*0.78,0);ctx.lineTo(0,s);ctx.lineTo(-s*0.78,0);ctx.closePath();ctx.fill();
  ctx.shadowBlur=0;ctx.strokeStyle='rgba(236,252,203,.85)';ctx.lineWidth=2.4;ctx.clip();
  for(let k=-3;k<=3;k++){ctx.beginPath();ctx.moveTo(-s,k*s*0.3);ctx.lineTo(s,k*s*0.3-s*0.5);ctx.stroke();
   ctx.beginPath();ctx.moveTo(-s,k*s*0.3-s*0.5);ctx.lineTo(s,k*s*0.3);ctx.stroke();}
  ctx.restore();
  ctx.strokeStyle='#d9f99d';for(const arah of [-1,1]){ctx.beginPath();ctx.moveTo(x,cy+s);
   ctx.quadraticCurveTo(x+arah*s*0.3,cy+s*1.35,x+arah*s*0.16,cy+s*1.62);ctx.stroke();}}
 ctx.fillStyle='rgba(2,20,14,.92)';ctx.fillRect(0,H*0.9,W,H*0.1);
 ctx.beginPath();ctx.arc(W*0.5,H*0.9,W*0.11,Math.PI,0);ctx.fill();
 for(const fx of [0.18,0.79]){ctx.fillRect(W*fx,H*0.68,W*0.03,H*0.22);
  ctx.beginPath();ctx.moveTo(W*fx-W*0.01,H*0.68);ctx.lineTo(W*(fx+0.015),H*0.58);
  ctx.lineTo(W*(fx+0.04),H*0.68);ctx.closePath();ctx.fill();}
 teks(P.teks,H*0.1,H*0.05);""",
"hati-valentine": """
 const g=ctx.createLinearGradient(0,0,0,H);g.addColorStop(0,'#2b0714');g.addColorStop(1,'#5b1030');
 ctx.fillStyle=g;ctx.fillRect(0,0,W,H);
 for(let i=0;i<46;i++){const r=acak(i+50);ctx.globalAlpha=0.1+0.22*r[3];ctx.fillStyle=P.warna[i%4];
  ctx.beginPath();ctx.arc(r[0]*W,r[1]*H,H*(0.02+r[2]*0.07),0,6.283);ctx.fill();}
 ctx.globalAlpha=1;const n=30+Math.floor(acak(8)[0]*18);
 for(let i=0;i<n;i++){const r=acak(i+3);const x=(r[0]+0.025*Math.sin(6.283*(T+r[3])))*W;
  const y=(((r[1]-T*(0.06+r[2]*0.1))%1)+1)%1*H;const s=H*(0.018+r[2]*0.05)*(1+0.08*Math.sin(6.283*(T*2+r[3])));
  ctx.save();ctx.translate(x,y);ctx.rotate(Math.sin(6.283*(T+r[3]))*0.22);
  ctx.fillStyle=P.warna[i%4];ctx.shadowColor=P.warna[i%4];ctx.shadowBlur=20;ctx.globalAlpha=0.72+0.28*r[3];
  ctx.beginPath();ctx.moveTo(0,s*0.95);ctx.bezierCurveTo(-s*1.35,s*0.1,-s*0.72,-s*0.95,0,-s*0.32);
  ctx.bezierCurveTo(s*0.72,-s*0.95,s*1.35,s*0.1,0,s*0.95);ctx.fill();ctx.restore();}
 ctx.globalAlpha=1;teks(P.teks,H*0.5,H*0.065);""",
"labu-halloween": """
 const g=ctx.createLinearGradient(0,0,0,H);g.addColorStop(0,'#12071f');g.addColorStop(1,'#33104a');
 ctx.fillStyle=g;ctx.fillRect(0,0,W,H);partikel(50);
 const mx=W*(0.74+acak(2)[0]*0.1),my=H*0.22,mr=H*0.13;
 ctx.fillStyle='#fef3c7';ctx.shadowColor='#fde68a';ctx.shadowBlur=44;
 ctx.beginPath();ctx.arc(mx,my,mr,0,6.283);ctx.fill();ctx.shadowBlur=0;
 ctx.fillStyle='rgba(217,180,110,.5)';
 for(let i=0;i<7;i++){const r=acak(i+60);ctx.beginPath();
  ctx.arc(mx+(r[0]*2-1)*mr*0.65,my+(r[1]*2-1)*mr*0.65,mr*(0.08+r[2]*0.14),0,6.283);ctx.fill();}
 for(let i=0;i<8;i++){const r=acak(i+70);const x=(((r[0]+T*(0.05+r[2]*0.06))%1))*W;
  const y=H*(0.12+r[1]*0.3)+Math.sin(6.283*(T*2+r[3]))*H*0.02,s=H*(0.018+r[2]*0.018);
  const kepak=Math.sin(6.283*(T*3+r[3]))*0.65;ctx.fillStyle='#050208';
  ctx.beginPath();ctx.ellipse(x,y,s*0.45,s*0.32,0,0,6.283);ctx.fill();
  for(const arah of [-1,1]){ctx.beginPath();ctx.moveTo(x,y);
   ctx.quadraticCurveTo(x+arah*s*1.2,y-s*(0.75+kepak),x+arah*s*2.1,y-s*0.15);
   ctx.quadraticCurveTo(x+arah*s*1.25,y+s*0.18,x,y+s*0.2);ctx.fill();}}
 ctx.fillStyle='#0a0512';ctx.fillRect(0,H*0.84,W,H*0.16);
 const n=5+Math.floor(acak(9)[0]*3);
 for(let i=0;i<n;i++){const r=acak(i+13);const x=W*(0.1+0.8*i/(n-1)),s=H*(0.085+r[2]*0.07);
  const cy=H*0.86-s*0.72;
  const pg=ctx.createRadialGradient(x,cy,2,x,cy,s*1.25);pg.addColorStop(0,'#ffb74d');
  pg.addColorStop(0.65,'#f97316');pg.addColorStop(1,'#9a3412');
  ctx.fillStyle=pg;ctx.shadowColor='#fb923c';ctx.shadowBlur=26;
  ctx.beginPath();ctx.ellipse(x,cy,s,s*0.8,0,0,6.283);ctx.fill();ctx.shadowBlur=0;
  ctx.strokeStyle='rgba(124,45,18,.65)';ctx.lineWidth=2.5;
  for(let k=-2;k<=2;k++){ctx.beginPath();ctx.ellipse(x,cy,Math.abs(k)*s*0.34+2,s*0.8,0,0,6.283);ctx.stroke();}
  ctx.fillStyle='#365314';ctx.fillRect(x-s*0.07,cy-s*0.98,s*0.14,s*0.24);
  ctx.fillStyle='#fef08a';ctx.shadowColor='#facc15';ctx.shadowBlur=18;
  for(const arah of [-1,1]){ctx.beginPath();ctx.moveTo(x+arah*s*0.48,cy-s*0.18);
   ctx.lineTo(x+arah*s*0.16,cy-s*0.42);ctx.lineTo(x+arah*s*0.12,cy-s*0.02);ctx.closePath();ctx.fill();}
  ctx.beginPath();ctx.moveTo(x-s*0.52,cy+s*0.28);
  for(let k=0;k<6;k++)ctx.lineTo(x-s*0.52+(k+0.5)*s*1.04/6,cy+s*(k%2?0.48:0.24));
  ctx.lineTo(x+s*0.52,cy+s*0.28);ctx.lineTo(x+s*0.42,cy+s*0.56);ctx.lineTo(x-s*0.42,cy+s*0.56);
  ctx.closePath();ctx.fill();ctx.shadowBlur=0;}
 teks(P.teks,H*0.08,H*0.05);""",
"sakura": """
 const g=ctx.createLinearGradient(0,0,0,H);g.addColorStop(0,'#2a1025');g.addColorStop(1,'#571f3d');
 ctx.fillStyle=g;ctx.fillRect(0,0,W,H);
 const sx=W*(0.7+acak(2)[0]*0.12),sy=H*0.26;
 ctx.fillStyle='#fbcfe8';ctx.shadowColor='#f9a8d4';ctx.shadowBlur=52;
 ctx.beginPath();ctx.arc(sx,sy,H*0.12,0,6.283);ctx.fill();ctx.shadowBlur=0;
 ctx.strokeStyle='#2f160d';ctx.lineCap='round';
 const cabang=[[0,0.16,0.42,0.3,26],[0.16,0.24,0.5,0.2,16],[0.3,0.27,0.62,0.34,11],[0,0.72,0.36,0.6,18],[0.2,0.66,0.48,0.54,10]];
 for(const c of cabang){ctx.lineWidth=c[4]*(H/1080);ctx.beginPath();ctx.moveTo(W*c[0],H*c[1]);
  ctx.quadraticCurveTo(W*(c[0]+c[2])/2,H*(c[1]+c[3])/2-H*0.05,W*c[2],H*c[3]);ctx.stroke();}
 for(let i=0;i<120;i++){const r=acak(i+25);const c=cabang[i%cabang.length];const t=r[0];
  const x=W*(c[0]+(c[2]-c[0])*t)+(r[1]*2-1)*W*0.045;
  const y=H*(c[1]+(c[3]-c[1])*t)+(r[2]*2-1)*H*0.07;
  ctx.globalAlpha=0.65+0.35*r[3];ctx.fillStyle=i%3?'#f9a8d4':'#fbcfe8';
  ctx.shadowColor='#ec4899';ctx.shadowBlur=12;
  ctx.beginPath();ctx.arc(x,y,H*(0.012+r[3]*0.02),0,6.283);ctx.fill();}
 ctx.globalAlpha=1;ctx.shadowBlur=0;
 for(let i=0;i<85;i++){const r=acak(i+45);
  const x=(((r[0]+T*(0.03+r[2]*0.05)+0.025*Math.sin(6.283*(T*1.5+r[3])))%1))*W;
  const y=(((r[1]+T*(0.07+r[2]*0.09))%1))*H,s=H*(0.009+r[2]*0.016);
  ctx.save();ctx.translate(x,y);ctx.rotate(6.283*(T*(0.6+r[2])+r[3]));
  ctx.fillStyle=i%3?'#f9a8d4':'#fce7f3';ctx.globalAlpha=0.75+0.25*r[3];
  ctx.beginPath();ctx.moveTo(0,-s);ctx.quadraticCurveTo(s*0.85,-s*0.2,0,s);
  ctx.quadraticCurveTo(-s*0.85,-s*0.2,0,-s);ctx.fill();ctx.restore();}
 ctx.globalAlpha=1;teks(P.teks,H*0.9,H*0.05);""",
}

KERANGKA = """<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8"><title>{judul}</title>
<!-- {meta_json} -->
<style>html,body{{margin:0;height:100%;background:#05060f;overflow:hidden}}
canvas{{display:block;width:100vw;height:100vh}}</style></head>
<body><canvas id="c"></canvas><script>
const P={param_json};
const cv=document.getElementById('c'),ctx=cv.getContext('2d');
let W=0,H=0;function ukur(){{W=cv.width=innerWidth;H=cv.height=innerHeight;}}
addEventListener('resize',ukur);ukur();
function acak(i){{let s=(P.seed*2654435761+i*40503)>>>0;const o=[];
 for(let j=0;j<4;j++){{s=(s*1103515245+12345)>>>0;o.push((s%100000)/100000);}}return o;}}
function teks(t,y,ukuran){{if(!t)return;ctx.save();ctx.textAlign='center';ctx.textBaseline='middle';
 ctx.font='800 '+ukuran+'px Arial';const maks=W*0.84;const lebar=ctx.measureText(t).width;
 if(lebar>maks)ctx.font='800 '+(ukuran*maks/lebar)+'px Arial';
 ctx.fillStyle='#ffffff';ctx.shadowColor=P.warna[0];ctx.shadowBlur=22;
 ctx.fillText(t,W/2,Math.min(H*0.92,Math.max(H*0.08,y)));ctx.restore();}}
function partikel(n){{for(let i=0;i<n;i++){{const r=acak(i+99);
 const x=((r[0]+T*0.03)%1)*W,y=((r[1]-T*0.05)%1+1)%1*H;
 ctx.beginPath();ctx.arc(x,y,1.5+r[2]*3,0,6.283);ctx.fillStyle=P.warna[i%4];
 ctx.globalAlpha=0.5;ctx.fill();}}ctx.globalAlpha=1;}}
let T=0;
function gambar(ms){{
 const dur=P.durasi*1000;T=P.loop?((ms%dur)+dur)%dur/dur:Math.min(1,ms/dur);
 ctx.fillStyle='#05060f';ctx.fillRect(0,0,W,H);
 {badan}
}}
function putar(ms){{gambar(ms);requestAnimationFrame(putar);}}
requestAnimationFrame(putar);
</script></body></html>
"""

def buat_animasi(item):
    """Satu item tema -> (html, metadata, parameter render)."""
    keluarga = str(item.get("keluarga") or item.get("gaya") or "partikel-neon").lower()
    if keluarga not in KELUARGA:
        keluarga = "partikel-neon"
    warna_nama = str(item.get("warna") or "neon").lower()
    warna = item.get("palet") or PALET.get(warna_nama, PALET["neon"])
    durasi = min(60.0, max(5.0, float(item.get("durasi", 10))))
    fps = int(item.get("fps", 30))
    if fps not in (25, 30, 60):
        fps = 30
    res = str(item.get("resolusi", "1080p")).lower()
    lebar, tinggi = RESOLUSI.get(res, (1920, 1080))
    if item.get("lebar") and item.get("tinggi"):
        lebar, tinggi = int(item["lebar"]), int(item["tinggi"])
    seed = int(item.get("seed") or int(hashlib.md5(
        json.dumps(item, sort_keys=True).encode()).hexdigest()[:8], 16) % 100000)
    meta = metadata(item, keluarga, warna_nama)
    param = {"warna": warna, "teks": str(item.get("teks") or ""),
             "durasi": durasi, "kecepatan": float(item.get("kecepatan", 1.0)),
             "seed": seed, "loop": bool(item.get("loop", True))}
    html = KERANGKA.format(judul=meta["title"],
        meta_json=json.dumps(meta, ensure_ascii=False),
        param_json=json.dumps(param, ensure_ascii=False),
        badan=BADAN[keluarga])
    render = {"lebar": lebar, "tinggi": tinggi, "fps": fps, "durasi": durasi,
              "keluarga": keluarga, "loop": param["loop"], "seed": seed}
    return html, meta, render

def baca_daftar(path):
    """Daftar tema dari JSON (list / {batch:[...]}) atau CSV."""
    teks = Path(path).read_text(encoding="utf-8-sig")
    if str(path).lower().endswith(".csv"):
        return [dict(r) for r in csv.DictReader(io.StringIO(teks))]
    data = json.loads(teks)
    if isinstance(data, dict):
        data = data.get("batch") or data.get("tema") or [data]
    return data

def csv_metadata(baris):
    """CSV pendamping format umum siap unggah massal microstock."""
    keluar = io.StringIO()
    w = csv.writer(keluar)
    w.writerow(["filename", "title", "description", "keywords", "category"])
    for nama, meta in baris:
        w.writerow([nama, meta["title"], meta["description"],
                    ", ".join(meta["keywords"]), meta["category"]])
    return keluar.getvalue()

# --- ide bebas pengelola -> item batch (tanpa menyentuh kode/API) ---
PETA_IDE = [
    (("imlek","chinese new year","lunar new year","lampion","lantern festival","dragon dance","barongsai"), "lampion-imlek"),
    (("ketupat","lebaran","eid mubarak","idul fitri"), "ketupat-lebaran"),
    (("ramadan","ramadhan","masjid","mosque","fanous","crescent moon","islamic"), "ramadan-masjid"),
    (("natal","christmas","santa","snowman","pohon natal","christmas tree"), "pohon-natal"),
    (("kembang api","fireworks","tahun baru","new year"), "kembang-api"),
    (("valentine","heart","hearts","hati","cinta","romance"), "hati-valentine"),
    (("halloween","pumpkin","labu","jack o lantern"), "labu-halloween"),
    (("sakura","cherry blossom","hanami"), "sakura"),
    (("countdown","hitung mundur","timer"), "countdown-hud"),
    (("partikel","particle","bintang","starfield","stars","sparkle","bokeh","twinkling","leaves","snow","debu"), "partikel-neon"),
    (("musik","music","audio","gelombang","waveform","equalizer","dj","podcast","heartbeat","pulse","pulsing"), "gelombang-audio"),
    (("teks","text","judul","tipografi","typography","kata","promo","sale","diskon","title"), "teks-kinetik"),
    (("teknologi","technology","ai","kecerdasan","digital","cyber","futuristik","futuristic","hud","jaringan","network","geometric","triangles","map","world map","connecting","chart","bar chart","business","prism","rings","circle"), "cincin-teknologi"),
    (("kode","code","hacker","programming","data","matrix","siber","binary"), "hujan-kode"),
    (("gelembung","bubble","bubbles","lembut","soft","gentle","tenang","calm","meditasi","meditation","spa","clouds","mist","sky","sunrise","sunset","twilight","dome","silhouette","landscape","nature","yoga","wellness","health","ribbon","waves","drifting"), "gelembung"),
    (("gradasi","gradient","warna","cair","fluid","abstrak","abstract","rainbow","flowing","colorful","aurora","silk","smoke","ink"), "gradasi-bergerak"),
]
# urutan penting: frasa/warna spesifik dulu, generik belakangan
PETA_WARNA = [("rose pink","pink"),("mint green","mint"),("ice blue","biru"),
    ("sky blue","biru"),("soft blue","biru"),("ruby red","merah"),
    ("emas","emas"),("gold","emas"),("golden","emas"),("amber","amber"),
    ("coral","coral"),("teal","teal"),("mint","mint"),("pink","pink"),
    ("rose","pink"),("purple","ungu"),("violet","ungu"),("ungu","ungu"),
    ("green","hijau"),("hijau","hijau"),("blue","biru"),("biru","biru"),
    ("laut","laut"),("ocean","laut"),("red","merah"),("merah","merah"),
    ("orange","api"),("oranye","api"),("api","api"),("fire","api"),
    ("silver","perak"),("perak","perak"),("white","putih"),("putih","putih"),
    ("yellow","amber"),("kuning","amber"),
    ("ramadan","emas"),("lebaran","hijau"),("natal","merah"),("christmas","merah"),
    ("imlek","merah"),("chinese new year","merah"),("valentine","pink"),("halloween","api"),("sakura","pink"),("kembang api","neon"),("fireworks","neon"),("ketupat","hijau")]
# rotasi ide generik (tanpa kata kunci keluarga): jangan selalu partikel-neon
ROTASI_GENERIK = ["gradasi-bergerak","gelembung","cincin-teknologi",
    "gelombang-audio","partikel-neon","hujan-kode","teks-kinetik","countdown-hud"]
ROTASI_WARNA = ["neon","biru","ungu","emas","teal","pink","hijau","coral"]

def ide_ke_item(ide, preset=None):
    """Ide bebas satu baris -> item batch. Preset produksi bawaan:
    1080p30, 8 detik, loop mulus (jalur tercepat microstock).
    Ide Inggris/Indonesia sama-sama dikenali; ide generik dirotasi
    deterministik dari isi ide agar tidak menumpuk di satu keluarga."""
    preset = preset or {}
    rendah = str(ide).lower()
    keluarga = next((k for kata, k in PETA_IDE
                     if any(re.search(r"\b" + re.escape(w), rendah) for w in kata)), None)
    sidik = int(hashlib.md5(rendah.strip().encode()).hexdigest()[:8], 16)
    if keluarga is None:
        keluarga = ROTASI_GENERIK[sidik % len(ROTASI_GENERIK)]
    warna = next((w for kata, w in PETA_WARNA
                  if re.search(r"\b" + re.escape(kata), rendah)), None)
    if warna is None:
        warna = ROTASI_WARNA[(sidik // 8) % len(ROTASI_WARNA)]
    teks = ""
    m = re.search(r'["\u201c]([^"\u201d]{2,40})["\u201d]', str(ide))
    if m:
        teks = m.group(1).upper()
    elif keluarga == "teks-kinetik":
        teks = re.sub(r"[^A-Za-z ]", "", str(ide)).strip().upper()[:28]
    return {"tema": str(ide).strip(), "teks": teks, "keluarga": keluarga,
            "warna": warna,
            "resolusi": preset.get("resolusi", "1080p"),
            "fps": int(preset.get("fps", 30)),
            "durasi": float(preset.get("durasi", 8)),
            "loop": True}
