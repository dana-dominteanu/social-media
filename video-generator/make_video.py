"""Genereaza filmulet vertical 1080x1920 dintr-o lista de poze + texte.
Folosire: python3 make_video.py config.json iesire.mp4
config: {"titlu":..., "pret":..., "detalii":..., "final":..., "slides":[{"img":path,"box":[x0,y0,x1,y1],"text":...}]}
"""
import json, sys, subprocess, tempfile, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 1080, 1920
B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
GOLD = (240, 178, 50); DARK = (22, 24, 32)

def font(p, s): return ImageFont.truetype(p, s)

def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def imbunatateste(img):
    """Corectie realista (nu schimba proprietatea): contrast automat, lumina usor ridicata daca poza e intunecata,
    culori putin mai vii, claritate fina. Acelasi aspect pentru toate pozele."""
    try:
        from imbunatatire import imbunatateste_foto   # tratament complet (OpenCV)
        return imbunatateste_foto(img)
    except ImportError:
        pass
    from PIL import ImageOps, ImageEnhance, ImageStat
    im = ImageOps.autocontrast(img.convert("RGB"), cutoff=1)
    lum = ImageStat.Stat(im.convert("L")).mean[0]
    if lum < 120:                                  # poza intunecata: lumina mai mare, proportional
        im = ImageEnhance.Brightness(im).enhance(min(1.25, 1 + (120 - lum) / 300))
    im = ImageEnhance.Color(im).enhance(1.10)
    im = ImageEnhance.Contrast(im).enhance(1.05)
    return ImageEnhance.Sharpness(im).enhance(1.25)

WM_NUME = "DANA DOMINTEANU"
WM_SUB = "CONSULTANT IMOBILIAR"
WM_TEL = "0762 051 581"
SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SANS = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"

def _spaced(d, xy, text, f, fill, sp, anchor_right=True):
    """Text cu spatiere intre litere (tipografie fina). xy = coltul dreapta-sus daca anchor_right."""
    wtot = sum(d.textlength(c, font=f) for c in text) + sp * (len(text) - 1)
    x = xy[0] - wtot / 2  # centrat pe xy[0]
    for c in text:
        d.text((x, xy[1]), c, font=f, fill=fill); x += d.textlength(c, font=f) + sp
    return wtot

def watermark(img, scale=1.0, ypos=0.5, dreapta=None):
    """Watermark central 'chenar de lux': cadru fin auriu, nume serif spatiat subliniat pe toata latimea
    cu linie aurie, titlu + telefon dedesubt. Semitransparent, acelasi aspect peste tot."""
    im = img.convert("RGBA"); w, h = im.size; u = w * 0.0105 * scale
    f1 = ImageFont.truetype(SERIF, max(12, int(u * 3.0))); f2 = ImageFont.truetype(SANS, max(8, int(u * 1.35)))
    sp1, sp2 = u * 0.5, u * 0.3
    t2 = WM_SUB + "  ·  " + WM_TEL
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    w1 = sum(tmp.textlength(c, font=f1) for c in WM_NUME) + sp1 * (len(WM_NUME) - 1)
    w2 = sum(tmp.textlength(c, font=f2) for c in t2) + sp2 * (len(t2) - 1)
    inner = max(w1, w2); padx = u * 2.2
    bw, bh = inner + padx * 2, u * 10.2
    x0, y0 = (w - bw) / 2, h * ypos - bh / 2
    cx = w / 2
    if dreapta is not None:
        x0 = w - dreapta - bw; cx = x0 + bw / 2
    L = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.rectangle([x0, y0, x0 + bw, y0 + bh], fill=(0, 0, 0, 70), outline=GOLD + (200,), width=max(1, int(u * 0.15)))
    d.rectangle([x0 + u * 0.7, y0 + u * 0.7, x0 + bw - u * 0.7, y0 + bh - u * 0.7], outline=(255, 255, 255, 90), width=1)
    ny = y0 + u * 1.7
    _spaced(d, (cx, ny), WM_NUME, f1, (255, 255, 255, 235), sp1)
    ly = ny + f1.size + u * 0.9                     # linia sublinieaza TOT numele
    d.line([(cx - w1 / 2, ly), (cx + w1 / 2, ly)], fill=GOLD + (235,), width=max(1, int(u * 0.14)))
    _spaced(d, (cx, ly + u * 1.0), t2, f2, (255, 255, 255, 225), sp2)
    return Image.alpha_composite(im, L).convert("RGB")

def text_block(d, text, f, y, fill=(255,255,255), maxw=960, pad=18, bg=(0,0,0,150)):
    lines = wrap(d, text, f, maxw)
    lh = f.size + 14
    h = lh * len(lines) + pad * 2
    d.rounded_rectangle([40, y, W - 40, y + h], 28, fill=bg)
    for i, l in enumerate(lines):
        tw = d.textlength(l, font=f)
        d.text(((W - tw) / 2, y + pad + i * lh), l, font=f, fill=fill)
    return y + h

def slide(img_path, box, caption, cfg, out):
    src = imbunatateste(Image.open(img_path).convert("RGB"))
    if box: src = src.crop(tuple(box))
    bg = src.resize((W, H)).filter(ImageFilter.GaussianBlur(40))
    bg = Image.blend(bg, Image.new("RGB", (W, H), DARK), 0.45)
    s = min(1000 / src.width, 1100 / src.height)
    ph = src.resize((int(src.width * s), int(src.height * s)), Image.LANCZOS)
    bg.paste(ph, ((W - ph.width) // 2, 430 + (1100 - ph.height) // 2))
    im = bg.convert("RGBA"); ov = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(ov)
    text_block(d, cfg["titlu"], font(B, 58), 110)
    d.rounded_rectangle([W/2-260, 330, W/2+260, 430], 50, fill=GOLD + (255,))
    pf = font(B, 60); tw = d.textlength(cfg["pret"], font=pf)
    d.text(((W - tw) / 2, 346), cfg["pret"], font=pf, fill=DARK)
    if caption: text_block(d, caption, font(B, 50), 1560)
    f2 = font(R, 36); t = cfg["site"]; tw = d.textlength(t, font=f2)
    d.text(((W - tw) / 2, 1830), t, font=f2, fill=(235, 235, 235))
    watermark(Image.alpha_composite(im, ov).convert("RGB"), 1.0, 1450 / H, 40).save(out, quality=92)

def end_card(cfg, out):
    im = Image.new("RGB", (W, H), DARK); d = ImageDraw.Draw(im)
    y = 560
    for line, f, c in [(cfg["final"], font(B, 72), (255,255,255)),
                       (cfg["detalii"], font(R, 46), (210,210,210)),
                       ("Programează o vizionare:", font(B, 50), GOLD),
                       (cfg["site"], font(B, 46), (255,255,255))] + ([("Sună sau WhatsApp: " + cfg["telefon"], font(B, 58), GOLD)] if cfg.get("telefon") else []):
        for l in wrap(d, line, f, 960):
            tw = d.textlength(l, font=f); d.text(((W - tw) / 2, y), l, font=f, fill=c); y += f.size + 22
        y += 50
    watermark(im, 1.0, 1745 / H, 40).save(out, quality=92)

def main(cfg_path, out_mp4):
    cfg = json.load(open(cfg_path)); tmp = tempfile.mkdtemp()
    files = []
    for i, s in enumerate(cfg["slides"]):
        p = f"{tmp}/s{i}.jpg"; slide(s["img"], s.get("box"), s.get("text", ""), cfg, p); files.append(p)
    p = f"{tmp}/end.jpg"; end_card(cfg, p); files.append(p)
    dur, fps, fade = 2.6, 30, 0.5
    inputs, filt = [], []
    for i, f in enumerate(files):
        inputs += ["-loop", "1", "-t", str(dur), "-i", f]
        z = "min(zoom+0.0009,1.08)" if i % 2 == 0 else "if(eq(on,0),1.08,max(zoom-0.0009,1.0))"
        filt.append(f"[{i}:v]scale=2160:3840,zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={int(dur*fps)}:s={W}x{H}:fps={fps},setsar=1,format=yuv420p[v{i}]")
    last, off = "v0", dur - fade
    for i in range(1, len(files)):
        filt.append(f"[{last}][v{i}]xfade=transition=fade:duration={fade}:offset={off:.2f}[x{i}]"); last = f"x{i}"; off += dur - fade
    total = off + fade
    cmd = ["ffmpeg", "-y", "-loglevel", "error", *inputs, "-f", "lavfi", "-t", f"{total:.2f}", "-i", "anullsrc=r=44100:cl=stereo",
           "-filter_complex", ";".join(filt), "-map", f"[{last}]", "-map", f"{len(files)}:a",
           "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", "-movflags", "+faststart", out_mp4]
    subprocess.run(cmd, check=True)
    print(out_mp4, f"{total:.1f}s")

if __name__ == "__main__":
    if sys.argv[1] == "--poza":  # python3 make_video.py --poza in.jpg out.jpg  (poza statica pentru postari/carusele)
        watermark(imbunatateste(Image.open(sys.argv[2]).convert("RGB"))).save(sys.argv[3], quality=93)
    else:
        main(sys.argv[1], sys.argv[2])
