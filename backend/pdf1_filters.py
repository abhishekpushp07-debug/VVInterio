"""PDF1 filters (pure): a numpy-DCT perceptual hash and the review-set rules — small, near-duplicate, repeated logo/header."""
import numpy as np
from PIL import Image

MIN_SIDE, REPEAT = 300, 0.30
NEAR = {"embedded": 6, "page": 2}  # whole pages share layout, so only near-identical pages count as duplicates
_C = np.cos(np.pi * np.outer(np.arange(32), 2 * np.arange(32) + 1) / 64)


def phash(img):
    """64-bit pHash: 32×32 grey → 2-D DCT → 8×8 low frequencies above their median; hex string."""
    g = np.asarray(img.convert("L").resize((32, 32), Image.LANCZOS), dtype=float)
    low = (_C @ g @ _C.T)[:8, :8].flatten()
    bits = low > np.median(low[1:])
    return f"{int(''.join('1' if b else '0' for b in bits), 2):016x}"


def dist(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def classify(cands, pages):
    """Mark filtered candidates in place with a plain reason; nothing is dropped."""
    for c in cands:
        side = 160 if c.get("split") else MIN_SIDE  # PDF power-up: a crop cut from a 150 dpi scan is a real product at 160 px
        if c["kind"] == "embedded" and min(c["w"], c["h"]) < side:
            c.update(status="filtered", reason=f"Smaller than {side} px ({c['w']}×{c['h']})")
    clusters = []
    for c in sorted(cands, key=lambda c: (c["kind"], c["page"], -c["w"] * c["h"])):
        cl = next((k for k in clusters if k["kind"] == c["kind"] and dist(k["rep"]["phash"], c["phash"]) <= NEAR[c["kind"]]), None)
        if cl:
            cl["members"].append(c)
        else:
            clusters.append({"kind": c["kind"], "rep": c, "members": [c]})
    for cl in clusters:
        on = sorted({m["page"] for m in cl["members"]})
        if cl["kind"] == "embedded" and len(on) >= 2 and len(on) > REPEAT * pages:
            for m in cl["members"]:
                m.update(status="filtered", reason=f"Repeats on {len(on)} of {pages} pages — a logo or header")
            continue
        keep = next((m for m in cl["members"] if m["status"] != "filtered"), None)
        for m in cl["members"]:
            if keep and m is not keep and m["status"] != "filtered":
                m.update(status="filtered", reason=f"Near-duplicate of a picture on p. {keep['page']}")
    return cands
