"""EXP6 X2: Marine media route (MIME, Range 206, ETag/304, cache) and preview-only mediaBase (REQ-1704..1707)."""
import hashlib
import json
import pathlib

import httpx

API = "http://localhost:8001/api"
MANIFEST = pathlib.Path("/app/memory/product/exp6/manifest.json")


def _variant(name):
    d = json.loads(MANIFEST.read_text())
    return next(v for a in d["assets"] for v in a["variants"] if v["file"] == name)


def test_glb_mime_etag_cache():
    v = _variant("residence.glb")
    r = httpx.head(f"{API}/exp/media/marine/residence.glb", timeout=60)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("model/gltf-binary")
    assert r.headers["etag"].strip('"') == v["sha256"]
    assert "max-age=31536000" in r.headers["cache-control"]
    assert int(r.headers["content-length"]) == v["bytes"]


def test_range_206_and_bytes_match():
    v = _variant("d0.jpg")
    r = httpx.get(f"{API}/exp/media/marine/d0.jpg", headers={"Range": "bytes=0-99"}, timeout=60)
    assert r.status_code == 206 and len(r.content) == 100
    assert r.headers["content-range"].startswith("bytes 0-99/")
    full = httpx.get(f"{API}/exp/media/marine/d0.jpg", timeout=60)
    assert full.headers["content-type"] == "image/jpeg"
    assert hashlib.sha256(full.content).hexdigest() == v["sha256"]


def test_if_none_match_304():
    v = _variant("d0.jpg")
    r = httpx.get(f"{API}/exp/media/marine/d0.jpg", headers={"If-None-Match": f'"{v["sha256"]}"'}, timeout=60)
    assert r.status_code == 304


def test_unknown_and_traversal_404():
    assert httpx.get(f"{API}/exp/media/marine/nope.jpg", timeout=30).status_code == 404
    assert httpx.get(f"{API}/exp/media/marine/..%2F..%2Fserver.py", timeout=30).status_code == 404



def test_six_originals_stored_61_of_61():  # EXP6b (021): rebuilt 1080p under its stable ID, 720p + four PDFs
    v = _variant("Marine-1080p.mp4")
    r = httpx.head(f"{API}/exp/media/marine/Marine-1080p.mp4", timeout=60)
    assert r.status_code == 200 and int(r.headers["content-length"]) == v["bytes"] == 83956951 and r.headers["etag"].strip('"') == v["sha256"]
    for f in ("Marine-720p.mp4", "Marine_360_Plan.pdf", "Marine_Start_Here.pdf", "VV_Interio_Marine_Details.pdf", "VV_Interio_Marine_Interiors.pdf"):
        assert httpx.head(f"{API}/exp/media/marine/{f}", timeout=60).headers["etag"].strip('"') == _variant(f)["sha256"]
    d = json.loads(MANIFEST.read_text())
    assert sum(1 for a in d["assets"] for _ in a["variants"]) == 61


def test_production_host_media_base_stays_empty():
    r = httpx.get(f"{API}/public/site", headers={"Host": "b2bpe.com", "X-Forwarded-Host": "b2bpe.com"}, timeout=30).json()
    exp = r.get("experience") or {}
    assert not exp.get("media_base") and exp.get("mode", "off") == "off"
