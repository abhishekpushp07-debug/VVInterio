"""ID1 deploy-safe picture metrics (numpy + OpenCV only, no AI): blur, text/watermark heuristic, perceptual hash, 5-colour palette, focal point, size class."""
import io

import cv2
import numpy as np
from PIL import Image, ImageOps

NAMED = [("Ivory", "#FFFFF0"), ("Linen", "#EFE6D8"), ("Sand", "#D9C7A7"), ("Oat", "#CDBBA1"), ("Taupe", "#A39280"), ("Greige", "#B8AFA3"), ("Stone grey", "#8E8C86"),
         ("Charcoal", "#3A3A3A"), ("Ink", "#16161A"), ("Caramel", "#B9804F"), ("Teak", "#8B5A2B"), ("Walnut", "#5B3A29"), ("Terracotta", "#C0603E"), ("Rust", "#9C4321"),
         ("Mustard", "#D1A93B"), ("Brass", "#B5944C"), ("Sage", "#9CAF88"), ("Olive", "#6B7044"), ("Forest", "#2F4A3A"), ("Teal", "#2D6A6A"), ("Powder blue", "#B8CCDA"),
         ("Navy", "#1F3050"), ("Cobalt", "#2747A0"), ("Blush", "#E7C3B8"), ("Ruby", "#8E1F2F"), ("Plum", "#5A2A4A"), ("White", "#F7F7F5"), ("Black", "#0B0B0B"), ("Concrete", "#A7A7A1")]
_NAMED_RGB = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for _, h in NAMED], dtype=float)


def load(data: bytes, max_side=None) -> Image.Image:
    """Decode for analysis; max_side decodes JPEGs at reduced size (keeps memory flat on huge originals)."""
    img = Image.open(io.BytesIO(data))
    if max_side and img.format == "JPEG":
        img.draft("RGB", (max_side, max_side))
    img = ImageOps.exif_transpose(img).convert("RGB")
    if max_side:
        img.thumbnail((max_side, max_side))
    return img


def _small(img, side=512):
    im = img.copy()
    im.thumbnail((side, side))
    return np.asarray(im)


def blur_score(img) -> float:
    g = cv2.cvtColor(_small(img), cv2.COLOR_RGB2GRAY)
    return float(cv2.Laplacian(g, cv2.CV_64F).var())


def text_score(img) -> float:
    """Share of the frame covered by dense small high-contrast strokes (overlay text / watermarks)."""
    g = cv2.cvtColor(_small(img, 768), cv2.COLOR_RGB2GRAY)
    grad = cv2.morphologyEx(g, cv2.MORPH_GRADIENT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    _, bw = cv2.threshold(grad, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    joined = cv2.morphologyEx(bw, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (9, 1)))
    n, _, stats, _ = cv2.connectedComponentsWithStats(joined)
    h, w = g.shape
    area = 0
    for x, y, cw, ch, a in stats[1:]:
        if 6 <= ch <= h * 0.06 and cw >= ch * 2.5 and a / (cw * ch) > 0.45:
            area += cw * ch
    return round(area / (h * w), 4)


def phash(img) -> str:
    g = cv2.cvtColor(np.asarray(img.resize((32, 32), Image.LANCZOS)), cv2.COLOR_RGB2GRAY).astype(np.float32)
    d = cv2.dct(g)[:8, :8]
    bits = (d > np.median(d[1:].ravel())).ravel()
    return f"{int(''.join('1' if b else '0' for b in bits), 2):016x}"


def hamming(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def palette(img, k=5):
    px = _small(img, 96).reshape(-1, 3).astype(np.float32)
    _, labels, centers = cv2.kmeans(px, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 3, cv2.KMEANS_PP_CENTERS)
    share = np.bincount(labels.ravel(), minlength=k) / len(labels)
    out = []
    for i in np.argsort(-share):
        c = centers[i]
        name = NAMED[int(np.argmin(((_NAMED_RGB - c) ** 2).sum(1)))][0]
        out.append({"hex": "#%02X%02X%02X" % tuple(int(v) for v in c), "name": name, "share": round(float(share[i]), 3)})
    return out


def focal_point(img):
    """Spectral-residual saliency → weighted centroid (0..1)."""
    g = cv2.cvtColor(_small(img, 128), cv2.COLOR_RGB2GRAY).astype(np.float32)
    f = np.fft.fft2(g)
    log_amp, phase = np.log(np.abs(f) + 1e-6), np.angle(f)
    resid = log_amp - cv2.blur(log_amp, (3, 3))
    sal = np.abs(np.fft.ifft2(np.exp(resid + 1j * phase))) ** 2
    sal = cv2.GaussianBlur(sal, (9, 9), 2.5)
    sal = sal * (sal > np.percentile(sal, 85))
    ys, xs = np.mgrid[0:sal.shape[0], 0:sal.shape[1]]
    t = sal.sum() or 1
    return {"x": round(float((xs * sal).sum() / t / sal.shape[1]), 3), "y": round(float((ys * sal).sum() / t / sal.shape[0]), 3)}


def size_class(w, h):
    s = max(w, h)
    return "XL" if s >= 3000 else "L" if s >= 2000 else "M" if s >= 1600 else "S"


def palette_distance(pal, style_hex):
    """Mean nearest-colour distance (0 = identical, ~1 = far) between an image palette and a style palette."""
    if not style_hex:
        return None
    a = np.array([[int(p["hex"][i:i + 2], 16) for i in (1, 3, 5)] for p in pal], float)
    b = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in style_hex], float)
    d = np.sqrt(((a[:, None] - b[None]) ** 2).sum(-1)).min(1)
    w = np.array([p["share"] for p in pal])
    return round(float((d * w).sum() / w.sum() / 441.7), 3)


def metrics(img):
    w, h = img.size
    return {"blur": round(blur_score(img), 1), "text": text_score(img), "phash": phash(img), "palette": palette(img), "focal": focal_point(img), "aspect": round(w / h, 3)}
