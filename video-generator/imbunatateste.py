"""Imbunatatire foto (doar corectii, fara a schimba realitatea):
balans de alb, niveluri automate, lumina adaptiva, culori, zgomot redus, claritate.
Folosire: python3 imbunatateste.py intrare.jpg iesire.jpg   (sau: dir_in dir_out)"""
import sys, os
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance

def taie_benzi(im, prag=0.10):
    """Taie benzile negre uniforme de pe margini (capturi de telefon)."""
    a = np.asarray(im.convert("L")).astype(np.float32) / 255.0
    r = a.mean(1); c = a.mean(0)
    def lim(v):
        i, j = 0, len(v)
        while i < j and v[i] < prag: i += 1
        while j > i and v[j - 1] < prag: j -= 1
        return i, j
    t, b = lim(r); l, rr = lim(c)
    if (b - t) < 0.3 * len(r) or (rr - l) < 0.3 * len(c): return im
    return im.crop((l, t, rr, b))

def imbunatateste(im):
    im = taie_benzi(im)
    a = np.asarray(im.convert("RGB")).astype(np.float32) / 255.0
    # 1. balans de alb (gray-world, 60% putere, limitat)
    m = a.reshape(-1, 3).mean(0); g = m.mean() / np.maximum(m, 1e-3)
    g = np.clip(1 + 0.35 * (g - 1), 0.93, 1.08); a = a * g
    # 2. niveluri automate pe luminanta (0.4% / 99.6%)
    L = a @ np.array([0.299, 0.587, 0.114], np.float32)
    lo, hi = np.percentile(L, 0.4), np.percentile(L, 99.6)
    hi = max(hi, lo + 0.2); a = np.clip((a - lo) / (hi - lo), 0, 1)
    # 3. lumina adaptiva: tinta medie ~0.50 (gamma limitat 0.75..1.1)
    mean = float((a @ np.array([0.299, 0.587, 0.114], np.float32)).mean())
    gam = np.clip(np.log(0.50) / np.log(max(mean, 1e-3)), 0.75, 1.1); a = a ** gam
    # 4. umbre ridicate usor, lumini protejate (curba S fina)
    a = a + 0.06 * a * (1 - a) * (1 - 2 * a) * -1 + 0.04 * np.sin(np.pi * a) * (a < 0.35)
    out = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    # 5. culori +10%, zgomot redus usor, claritate
    out = ImageEnhance.Color(out).enhance(1.10)
    out = Image.blend(out, out.filter(ImageFilter.MedianFilter(3)), 0.35)
    out = out.filter(ImageFilter.UnsharpMask(radius=1.6, percent=70, threshold=3))
    return out

if __name__ == "__main__":
    s, d = sys.argv[1], sys.argv[2]
    if os.path.isdir(s):
        os.makedirs(d, exist_ok=True)
        for f in sorted(os.listdir(s)):
            if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                imbunatateste(Image.open(os.path.join(s, f))).save(os.path.join(d, os.path.splitext(f)[0] + ".jpg"), quality=92)
    else:
        imbunatateste(Image.open(s)).save(d, quality=92)
