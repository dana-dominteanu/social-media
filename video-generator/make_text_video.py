"""Filmulet vertical 1080x1920 cu text (sfaturi, Devino agent, cifre).
Folosire: python3 -I make_text_video.py config.json iesire.mp4
config: {"site":..., "eticheta":..., "fundal": [poze], "slides":[{"mare":..., "mic":...}], "final":..., "cta":...}
"""
import json, sys, subprocess, tempfile, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_video import W, H, B, R, GOLD, DARK, font, wrap, watermark, imbunatateste
from PIL import Image, ImageDraw, ImageFilter

def bg_img(path):
    if path and os.path.exists(path):
        src = imbunatateste(Image.open(path).convert("RGB"))
        s = max(W / src.width, H / src.height)
        src = src.resize((int(src.width * s) + 1, int(src.height * s) + 1))
        x, y = (src.width - W) // 2, (src.height - H) // 2
        bg = src.crop((x, y, x + W, y + H)).filter(ImageFilter.GaussianBlur(18))
        return Image.blend(bg, Image.new("RGB", (W, H), DARK), 0.62)
    return Image.new("RGB", (W, H), DARK)

def lines_centered(d, text, f, y, color, maxw=940, gap=16):
    for l in wrap(d, text, f, maxw):
        tw = d.textlength(l, font=f); d.text(((W - tw) / 2, y), l, font=f, fill=color); y += f.size + gap
    return y

def slide(cfg, s, bgp, idx, n, out):
    im = bg_img(bgp); d = ImageDraw.Draw(im)
    et = cfg.get("eticheta", "")
    if et:
        f = font(B, 40); tw = d.textlength(et, font=f)
        d.rounded_rectangle([(W - tw) / 2 - 30, 150, (W + tw) / 2 + 30, 226], 38, fill=GOLD)
        d.text(((W - tw) / 2, 166), et, font=f, fill=DARK)
    fm = font(B, 84 if len(s["mare"]) < 40 else 70)
    y = lines_centered(d, s["mare"], fm, 640, (255, 255, 255), gap=20)
    if s.get("mic"):
        y = lines_centered(d, s["mic"], font(R, 50), y + 50, (225, 225, 225), gap=14)
    if n > 1:
        f = font(B, 36); t = f"{idx + 1}/{n}"; tw = d.textlength(t, font=f); d.text(((W - tw) / 2, 1700), t, font=f, fill=GOLD)
    f2 = font(R, 36); t = cfg["site"]; tw = d.textlength(t, font=f2); d.text(((W - tw) / 2, 1820), t, font=f2, fill=(235, 235, 235))
    watermark(im, 1.0, 1745 / H, 40).save(out, quality=92)

def end_card(cfg, out):
    im = Image.new("RGB", (W, H), DARK); d = ImageDraw.Draw(im)
    y = lines_centered(d, cfg["final"], font(B, 74), 640, (255, 255, 255), gap=22)
    y = lines_centered(d, cfg.get("cta", ""), font(B, 52), y + 70, GOLD)
    y = lines_centered(d, cfg["site"], font(B, 48), y + 40, (255, 255, 255))
    if cfg.get("telefon"):
        lines_centered(d, "Sună sau WhatsApp:", font(B, 52), y + 70, GOLD)
        lines_centered(d, cfg["telefon"], font(B, 84), y + 150, (255, 255, 255))
    watermark(im, 1.0, 1745 / H, 40).save(out, quality=92)

def main(cfg_path, out_mp4):
    cfg = json.load(open(cfg_path)); tmp = tempfile.mkdtemp(); fundal = cfg.get("fundal", [])
    files = []; n = len(cfg["slides"])
    for i, s in enumerate(cfg["slides"]):
        p = f"{tmp}/s{i}.jpg"; slide(cfg, s, fundal[i % len(fundal)] if fundal else None, i, n, p); files.append(p)
    p = f"{tmp}/end.jpg"; end_card(cfg, p); files.append(p)
    dur, fps, fade = cfg.get("durata", 3.2), 30, 0.5
    inputs, filt = [], []
    for i, f in enumerate(files):
        inputs += ["-loop", "1", "-t", str(dur), "-i", f]
        filt.append(f"[{i}:v]scale=2160:3840,zoompan=z='min(zoom+0.0006,1.05)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={int(dur*fps)}:s={W}x{H}:fps={fps},setsar=1,format=yuv420p[v{i}]")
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
    main(sys.argv[1], sys.argv[2])
