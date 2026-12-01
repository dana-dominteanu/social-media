"""Imbunatatire foto imobiliara (realista, fara sa schimbe proprietatea):
balans de alb, recuperare umbre/lumini (HDR discret), contrast local (CLAHE), culori vii dar naturale,
reducere zgomot, claritate, indreptare usoara a orizontului/verticalelor."""
import cv2, numpy as np
from PIL import Image

def _straighten(bgr):
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    e = cv2.Canny(cv2.GaussianBlur(g, (5, 5), 0), 60, 160)
    L = cv2.HoughLinesP(e, 1, np.pi / 720, 120, minLineLength=bgr.shape[1] // 5, maxLineGap=12)
    if L is None: return bgr
    dev = []
    for x1, y1, x2, y2 in L.reshape(-1, 4):
        a = np.degrees(np.arctan2(y2 - y1, x2 - x1))
        d = ((a + 45) % 90) - 45          # abaterea fata de orizontala/verticala
        if abs(d) < 4: dev.append(d)
    if len(dev) < 6: return bgr
    ang = float(np.median(dev))
    if abs(ang) < 0.4: return bgr
    h, w = bgr.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.0)
    r = cv2.warpAffine(bgr, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    c = int(np.ceil(abs(ang) * 0.03 * max(w, h) / 1.0 / 2)) + 2   # taiere marginile
    return r[c:h - c, c:w - c]

def imbunatateste_foto(pil, indreptare=True):
    bgr = cv2.cvtColor(np.array(pil.convert("RGB")), cv2.COLOR_RGB2BGR)
    if indreptare: bgr = _straighten(bgr)
    f = bgr.astype(np.float32)
    # 1. balans de alb (gray-world, doar 60% ca sa ramana natural)
    m = f.reshape(-1, 3).mean(0); g = m.mean()
    # balans de alb din percentila 90 (zonele luminoase = de obicei albe), doar 35% corectie, plafon +-8%
    p = np.percentile(f.reshape(-1, 3), 92, axis=0); k = np.clip(p.mean() / p, 0.92, 1.08)
    f = np.clip(f * (1 + 0.35 * (k - 1)), 0, 255)
    bgr = f.astype(np.uint8)
    # 2. umbre/lumini (HDR discret) pe canalul L
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB); Lc = lab[:, :, 0].astype(np.float32) / 255
    blur = cv2.GaussianBlur(Lc, (0, 0), 25)
    sh = np.clip(0.6 - blur, 0, 1) / 0.6        # cat de intunecata e zona
    hi = np.clip(blur - 0.65, 0, 1) / 0.35      # cat de arsa e zona
    Lc = Lc + 0.18 * sh * (1 - Lc) * (1 - 0.3 * hi) - 0.10 * hi * Lc
    Lc = np.clip(Lc, 0, 1)
    lab[:, :, 0] = (Lc * 255).astype(np.uint8)
    # 3. contrast local
    cl = cv2.createCLAHE(clipLimit=1.4, tileGridSize=(8, 8))
    lab[:, :, 0] = cl.apply(lab[:, :, 0])
    bgr = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    # 4. stretch global
    lo, hi_ = np.percentile(bgr, 0.5), np.percentile(bgr, 99.5)
    bgr = np.clip((bgr.astype(np.float32) - lo) * 255 / max(hi_ - lo, 1), 0, 255).astype(np.uint8)
    # 5. culori vii natural (+22% saturatie, +vibrance)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    s = hsv[:, :, 1] / 255
    hsv[:, :, 1] = np.clip(255 * (s + 0.16 * (1 - s) * s * 2 + 0.04), 0, 255)
    bgr = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    # 6. zgomot + claritate
    bgr = cv2.fastNlMeansDenoisingColored(cv2.bilateralFilter(bgr, 7, 28, 7), None, 6, 6, 5, 15)
    bl = cv2.GaussianBlur(bgr, (0, 0), 2.0)
    bgr = cv2.addWeighted(bgr, 1.35, bl, -0.35, 0)
    return Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))

if __name__ == "__main__":
    import sys
    imbunatateste_foto(Image.open(sys.argv[1])).save(sys.argv[2], quality=93)
