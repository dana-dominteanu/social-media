"""Carusel 1080x1350 pe brandul Danei (navy + auriu) cu watermark chenar jos-dreapta.
Folosire: python3 -I make_carusel.py out_dir"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_video import B, R, GOLD, DARK, font, wrap, watermark
from PIL import Image, ImageDraw
W, H = 1080, 1350
NAVY = (15, 23, 42)

def slide(et, mare, mic, idx, n, out, cta=False):
    im = Image.new("RGB", (W, H), NAVY); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 14], fill=GOLD)
    if et:
        f = font(B, 46); tw = d.textlength(et, font=f)
        d.rounded_rectangle([80, 130, 80 + tw + 70, 220], 45, fill=GOLD); d.text((115, 148), et, font=f, fill=NAVY)
    y = 330
    fm = font(B, 96 if len(mare) < 28 else 78)
    for l in wrap(d, mare, fm, 920):
        d.text((80, y), l, font=fm, fill=(255, 255, 255)); y += fm.size + 18
    y += 40
    fs = font(R, 50)
    for l in wrap(d, mic, fs, 920):
        d.text((80, y), l, font=fs, fill=(215, 220, 230)); y += fs.size + 14
    d.text((80, 1250), "dana-dominteanu.neocities.org", font=font(R, 34), fill=(190, 198, 215))
    if n > 1:
        t = f"{idx + 1}/{n}"; d.text((W - 80 - d.textlength(t, font=font(B, 38)), 90), t, font=font(B, 38), fill=GOLD)
    watermark(im, 0.8, 1130 / H, 40).save(out, quality=94)

def carusel(nume, slides, out_dir):
    os.makedirs(out_dir, exist_ok=True); n = len(slides)
    for i, (et, mare, mic) in enumerate(slides):
        slide(et, mare, mic, i, n, f"{out_dir}/{nume}_{i + 1:02d}.jpg")

if __name__ == "__main__":
    o = sys.argv[1]
    carusel("o-zi-in-2-ore", [
        ("Devino agent imobiliar", "O zi de agent imobiliar în 2 ore", "Planul real, pe ore. Salvează-l pentru mâine."),
        ("09:00", "Apeluri scurte", "Câteva telefoane către proprietari și clienți. Atât."),
        ("13:00", "Anunțurile, de pe telefon", "Pozezi, scrii anunțurile și le urci online. Cu AI, descrierea se scrie în 2 minute."),
        ("17:30", "O vizionare", "O programare, un om serios, o proprietate arătată bine."),
        ("21:00", "O postare pe social media", "Zece minute, de pe telefon. Rețelele lucrează pentru tine."),
        ("Începe acum", "Scrie AGENT în comentarii", "Sau sună la 0762 051 581 și îți spun cum începi, de acasă, în ritmul tău."),
    ], o + "/o-zi-in-2-ore")
    carusel("fara-facultate", [
        ("Devino agent imobiliar", "„Nu am facultate, deci nu pot.”", "Am auzit asta de atâtea ori. Nu e adevărat."),
        ("Ce îți trebuie de fapt", "Un telefon și un plan simplu", "Restul se învață, pas cu pas."),
        ("Ce primești", "Oameni care te sprijină", "Curs pas cu pas, scripturi gata scrise, promovare plătită de agenție și un comision care crește cu tine."),
        ("Începe acum", "Scrie AGENT în comentarii", "Sau sună la 0762 051 581 și îți arăt primul pas."),
    ], o + "/fara-facultate")
