"""ID1 local OpenCLIP + SigLIP (CPU). OPS1: torch lives ONLY in the separate curation env (VV_CURATION_VENV, default /root/vv-curation-venv,
recreate with backend/curation_env/make_env.sh); model code runs in a separate process started with CURATION_PY. Weights cached in VV_MODEL_DIR."""
import os
import subprocess

import numpy as np

import pictures_taxonomy as T

MODEL_DIR = os.environ.get("VV_MODEL_DIR") or "/root/.cache/vv_models"
CURATION_VENV = os.environ.get("VV_CURATION_VENV") or "/root/vv-curation-venv"
CURATION_PY = os.path.join(CURATION_VENV, "bin", "python")
NOT_INSTALLED = "Picture models not installed on this server"
_M = {}


def available():
    """True when the curation env exists with the model packages (file check only; the main process never imports torch)."""
    sp = os.path.join(CURATION_VENV, "lib", "python3.11", "site-packages")
    return os.path.isfile(CURATION_PY) and all(os.path.isdir(os.path.join(sp, p)) for p in ("torch", "open_clip"))


def verify():
    """Slow check: the curation env really imports the models (child process)."""
    try:
        return subprocess.run([CURATION_PY, "-c", "import torch, open_clip"], capture_output=True, timeout=120).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _model():
    if "m" not in _M:
        try:
            import open_clip  # noqa: F401
        except ImportError as e:
            raise RuntimeError(f"{NOT_INSTALLED} — run this script with {CURATION_PY}") from e
        os.environ.setdefault("HF_HOME", MODEL_DIR)
        if os.path.isdir(os.path.join(MODEL_DIR, "models--laion--CLIP-ViT-B-32-laion2B-s34B-b79K")):
            pass  # weights cached; the hub is still reachable for the SigLIP tokenizer (preview only)
        import open_clip
        import torch
        torch.set_num_threads(max(1, (os.cpu_count() or 4) - 2))
        m, _, pre = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k", cache_dir=MODEL_DIR)
        m.eval()
        _M.update(m=m, pre=pre, tok=open_clip.get_tokenizer("ViT-B-32"), torch=torch, txt={})
    return _M


def _text(prompts):
    M = _model()
    key = tuple(prompts)
    if key not in M["txt"]:
        with M["torch"].no_grad():
            f = M["m"].encode_text(M["tok"](list(prompts)))
        M["txt"][key] = (f / f.norm(dim=-1, keepdim=True)).numpy()
    return M["txt"][key]


def _group(prompt_groups):
    """Average the normalised features of each group's prompts."""
    flat = [p for g in prompt_groups for p in g]
    f = _text(flat)
    out, i = [], 0
    for g in prompt_groups:
        v = f[i:i + len(g)].mean(0)
        out.append(v / np.linalg.norm(v))
        i += len(g)
    return np.stack(out)


def _soft(x):
    e = np.exp(x - x.max(-1, keepdims=True))
    return e / e.sum(-1, keepdims=True)


def embed(images):
    M = _model()
    with M["torch"].no_grad():
        x = M["torch"].stack([M["pre"](im) for im in images])
        f = M["m"].encode_image(x)
    f = (f / f.norm(dim=-1, keepdim=True)).numpy()
    return f


def rooms_from_emb(E):
    """Room class only, from stored embeddings (re-classification without re-downloading)."""
    rooms = _group([r[4] for r in T.ROOM_CLASSES] + [[p] for p in T.NOT_ROOM])
    out = []
    nr = len(T.ROOM_CLASSES)
    for e in E:
        pr = _soft(100 * rooms @ e)
        room_p = pr[:nr] / pr[:nr].sum()
        top = np.argsort(-room_p)[:3]
        out.append({"room": [{"id": T.ROOM_IDS[i], "p": round(float(room_p[i]), 3)} for i in top], "not_room": round(float(pr[nr:].sum()), 3)})
    return out


def classify(images):
    """→ list of dicts: room (top 3 with probabilities), not-room share, style scores, Indian fit, angle, people / text checks, materials, embedding (float16 bytes)."""
    E = embed(images)
    rooms = _group([r[4] for r in T.ROOM_CLASSES] + [[p] for p in T.NOT_ROOM])
    styles = _group([[s[4]] for s in T.STYLES])
    fit = _group([T.INDIAN_FIT[0], T.INDIAN_FIT[1]])
    ang = _group([[v] for v in T.ANGLES.values()])
    mats = _group([[f"an interior featuring {m}"] for m in T.MATERIALS] + [["an interior photo"]])
    checks = {k: _group([a, b]) for k, (a, b) in T.CHECKS.items()}
    out = []
    for e in E:
        pr = _soft(100 * rooms @ e)
        nr = len(T.ROOM_CLASSES)
        room_p = pr[:nr] / pr[:nr].sum()
        top = np.argsort(-room_p)[:3]
        sp = _soft(100 * styles @ e)
        stop = np.argsort(-sp)[:5]
        ap = _soft(100 * ang @ e)
        mp = _soft(100 * mats @ e)[:-1]
        out.append({
            "room": [{"id": T.ROOM_IDS[i], "p": round(float(room_p[i]), 3)} for i in top],
            "not_room": round(float(pr[nr:].sum()), 3),
            "styles": [{"id": T.STYLE_IDS[i], "p": round(float(sp[i]), 3)} for i in stop],
            "indian_fit": round(float(_soft(100 * fit @ e)[0]), 3),
            "angle": list(T.ANGLES)[int(np.argmax(ap))], "angle_p": round(float(ap.max()), 3),
            "people": round(float(_soft(100 * checks["people"] @ e)[0]), 3),
            "text_clip": round(float(_soft(100 * checks["text"] @ e)[0]), 3),
            "materials": [T.MATERIALS[i] for i in np.argsort(-mp)[:3] if mp[i] > 0.08],
            "emb": e.astype(np.float16).tobytes(),
        })
    return out


_S = {}


def rooms_siglip(images):
    """Second local model (SigLIP ViT-B-16, webli) — room class top-1 + probability; loaded once, CPU only."""
    if "m" not in _S:
        _model()
        import open_clip
        import torch
        os.environ.setdefault("HF_HOME", MODEL_DIR)
        os.environ.pop("HF_HUB_OFFLINE", None)  # the SigLIP tokenizer is fetched once from the hub (preview only)
        m, _, pre = open_clip.create_model_and_transforms("ViT-B-16-SigLIP", pretrained="webli", cache_dir=MODEL_DIR)
        m.eval()
        tok = open_clip.get_tokenizer("ViT-B-16-SigLIP")
        prompts = [r[4] for r in T.ROOM_CLASSES] + [[p] for p in T.NOT_ROOM]
        flat = [p for g in prompts for p in g]
        with torch.no_grad():
            f = m.encode_text(tok(flat))
        f = (f / f.norm(dim=-1, keepdim=True)).numpy()
        out, i = [], 0
        for g in prompts:
            v = f[i:i + len(g)].mean(0)
            out.append(v / np.linalg.norm(v))
            i += len(g)
        _S.update(m=m, pre=pre, torch=torch, txt=np.stack(out), scale=float(m.logit_scale.exp()))
    with _S["torch"].no_grad():
        e = _S["m"].encode_image(_S["torch"].stack([_S["pre"](im) for im in images]))
    e = (e / e.norm(dim=-1, keepdim=True)).numpy()
    nr = len(T.ROOM_CLASSES)
    res = []
    for v in e:
        pr = _soft(min(_S["scale"], 100.0) * (_S["txt"] @ v))
        rp = pr[:nr] / pr[:nr].sum()
        i = int(np.argmax(rp))
        res.append({"room": T.ROOM_IDS[i], "p": round(float(rp[i]), 3), "not_room": round(float(pr[nr:].sum()), 3)})
    return res
