"""Writes frontend/src/experience/media.json from a v2 manifest: stableVariantId -> CURRENT listed file, plus aliases
(any listed or previous filename -> stableVariantId). Public filenames only; the full manifest stays out of the bundle.
Run: python3 build_media_index.py [/tmp/marine/v2/manifest.json]"""
import json
import sys

m = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "/tmp/marine/v2/manifest.json"))
files, aliases = {}, {}
for a in m["assets"]:
    if a.get("retired"):
        continue
    for v in a["variants"]:
        k = v["stableVariantId"]
        files[k] = v["file"]
        for f in [v["file"], *(v.get("previousFiles") or [])]:
            aliases[f] = k
out = {"collection": m["collection"], "revision": m["revision"], "files": files, "aliases": aliases}
json.dump(out, open("/app/frontend/src/experience/media.json", "w"), indent=1, ensure_ascii=False)
print("revision", m["revision"], "keys", len(files), "aliases", len(aliases))
