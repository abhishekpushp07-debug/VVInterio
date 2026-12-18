"""VB5 report only (changes nothing): do each approved room board's swatch tiles plausibly match its material names?
Heuristic, no AI: each swatch's texture family (from its Poly Haven source key) vs the families the names call for;
rough swatches (brick, plank siding, weathered/raw planks, peeling or stone-rubble plaster, facade tiles) under refined names are flagged.
  python scripts/vibe1_swatch_report.py   → /app/memory/product/vibe1/swatch_mismatch.csv + counts"""
import csv
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import vibe1_compose as V  # noqa: E402

OUT = "/app/memory/product/vibe1/swatch_mismatch.csv"
SWATCH = [  # (source-key pattern, family, rough)
    (r"marble", "marble", False), (r"granite|stone_tiles|stone_embedded", "stone", False), (r"stone_brick|plastered_stone", "stone", True),
    (r"plaster_brick|brick", "brick", True), (r"white_rough_plaster", "plaster", True), (r"plaster|beige_wall", "plaster", False),
    (r"concrete", "concrete", False), (r"terrazzo", "terrazzo", False), (r"terracotta", "terracotta", False), (r"facade_tiles", "tile", True),
    (r"tiles", "tile", False), (r"veneer|parquet|laminate|wood_floor$|plank_flooring", "wood", False),
    (r"weathered|raw_plank|planks_grey|dark_wooden|deck|painted_planks", "wood", True), (r"planks", "wood", False),
    (r"velvet|velour", "velvet", False), (r"leather", "leather", False), (r"linen|jersey|wool|denim|denmin|fabric", "fabric", False)]
NAMES = [  # (name pattern, family)
    (r"marble|statuario|carrara|marquina|onyx|calacatta", "marble"), (r"travertine|sandstone|kota|stone|granite|slate|limestone|quartz", "stone"),
    (r"terrazzo", "terrazzo"), (r"terracotta|clay tile|cotto", "terracotta"), (r"tile|ceramic|zellige|mosaic", "tile"),
    (r"plaster|limewash|lime wash|tadelakt", "plaster"), (r"microcement|concrete|cement", "concrete"), (r"brick", "brick"),
    (r"oak|walnut|teak|ash|mango|wood|veneer|parquet|sheesham|rosewood|timber|laminate|cane|rattan|bamboo|plank|joinery|panel", "wood"),
    (r"velvet|silk|brocade", "velvet"), (r"leather|suede", "leather"),
    (r"linen|cotton|jute|boucl|wool|fabric|handloom|khadi|weave|felt|textile|upholster", "fabric")]
RUSTIC = re.compile(r"brick|reclaimed|weathered|rough|raw|rustic|distressed|exposed|rubble|barn|aged wood|driftwood|siding", re.I)
REFINED = re.compile(r"marble|statuario|carrara|marquina|onyx|lacquer|gloss|velvet|silk|brocade|brass|gold|veneer|mirror|terrazzo|fluted|boucl|travertine|champagne|inlay|leaf", re.I)


def swatch(key):
    for rx, fam, rough in SWATCH:
        if re.search(rx, key):
            return fam, rough
    return "other", False


def name_families(names):
    fams = set()
    for n in names:
        fams |= {f for rx, f in NAMES if re.search(rx, n, re.I)}
    if fams & {"plaster", "concrete"}:
        fams |= {"plaster", "concrete"}
    return fams


def run():
    d = V.db()
    boards = list(d.boards.find({"mb23_status": "approved", "hidden": {"$ne": True}}, {"_id": 0, "code": 1, "name": 1, "level": 1, "materials": 1, "material_kit": 1}).sort("code", 1))
    keys = {a["id"]: a.get("source_key") or "" for a in d.assets.find({"id": {"$in": list({k for b in boards for k in b.get("material_kit") or []})}}, {"_id": 0, "id": 1, "source_key": 1})}
    vibe = {v["source_code"]: v["status"] for v in d.vibe_boards.find({}, {"_id": 0, "source_code": 1, "status": 1})}
    rows, n = [], Counter()
    for b in boards:
        names = b.get("materials") or []
        fams = name_families(names)
        refined = bool(REFINED.search(" ".join(names)))
        tiles = [(keys.get(k, "").replace("polyhaven/", ""),) + swatch(keys.get(k, "")) for k in b.get("material_kit") or []]
        rustic = bool(RUSTIC.search(" ".join(names)))
        rough_bad = [t[0] for t in tiles if t[2] and not rustic]  # a rough texture only fits names that ask for a rough look
        matched = [t for t in tiles if t[1] in fams and t[0] not in rough_bad]
        share = len(matched) / len(tiles) if tiles else 0
        verdict = "mismatch" if (refined and rough_bad) or share < 0.5 else ("partial" if share < 1 or rough_bad else "match")
        why = []
        if rough_bad:
            why.append(f"rough swatches under {'refined' if refined else 'plain'} names: {', '.join(rough_bad)}")
        unmatched = [t[0] for t in tiles if t[1] not in fams and t[0] not in rough_bad]
        if unmatched:
            why.append(f"swatches no name calls for: {', '.join(unmatched)}")
        n[verdict] += 1
        rows.append({"code": b["code"], "title": b.get("name"), "level": b.get("level"), "vibe_status": vibe.get(b["code"], ""), "verdict": verdict,
                     "swatches": len(tiles), "matching": len(matched), "rough_under_names": len(rough_bad), "material_names": " · ".join(names),
                     "swatch_textures": " · ".join(t[0] for t in tiles), "why": "; ".join(why)})
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print({"boards": len(rows), **n, "approved_vibe_mismatch": sum(1 for r in rows if r["verdict"] == "mismatch" and r["vibe_status"] == "approved")})


if __name__ == "__main__":
    run()
