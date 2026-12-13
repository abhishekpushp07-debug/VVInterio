"""Export the production seed bundle (seed_data/vv_seed_bundle.json.gz) from the preview DB: verified master data only.
Excludes test residue (tscheck / TEST / archived / test-category subtrees), demo records, families (client), leads, visits, outbox, sessions, users, AI logs.
Run: cd /app/backend && python seed_data/export_bundle.py"""
import gzip
import json
import os
import re
import sys
from datetime import datetime, timezone

from bson import json_util
from dotenv import load_dotenv
from pymongo import MongoClient

VERSION = 1
HERE = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(HERE, "..", ".env"))
d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
TEST = re.compile(r"^(tscheck|test[\s_\-0-9]|test$|e2e|zz)", re.I)
REAL_SITES = ["Aranya Heights", "Green Meadows"]
NOID = {"_id": 0}


def clean(q=None):
    return {"archived": {"$ne": True}, "demo": {"$ne": True}, **(q or {})}


def named_ok(doc, *fields):
    return not any(TEST.match(str(doc.get(f) or "")) for f in fields)


def rows(coll, q=None, *fields):
    return [x for x in d[coll].find(clean(q), NOID) if named_ok(x, *fields)]


def categories():
    cats = list(d.categories.find({}, NOID))
    bad = {c["id"] for c in cats if TEST.match(c.get("name") or "")}
    changed = True
    while changed:
        changed = False
        for c in cats:
            if c["id"] not in bad and c.get("parent_id") in bad:
                bad.add(c["id"])
                changed = True
    return [c for c in cats if c["id"] not in bad and not c.get("archived")], bad


def build():
    out = {}
    cats, bad_cats = categories()
    out["categories"] = cats
    out["items"] = [x for x in rows("items", None, "title") if x.get("category_id") not in bad_cats]
    out["families"] = rows("families", None, "name", "key")
    out["tree_meta"] = list(d.tree_meta.find({"id": "legacy_seeded"}, NOID))
    for c in ("proposed_families", "research_topics", "guides", "checklist", "free_refs", "free_models", "indesign_styles", "themes", "area_types",
              "fit_data", "source_routes", "price_bands", "item_bands", "site_content", "why_vv", "pitch_settings", "visit_settings", "growth_settings",
              "pockets", "pockets_v4", "seed_marks", "rate_meta"):
        out[c] = list(d[c].find({}, NOID))
    out["concepts"] = rows("concepts", {"status": "approved"}, "title")
    out["room_styles"] = rows("room_styles")
    out["design_specs"] = rows("design_specs", None, "title", "key")
    out["boards"] = rows("boards", None, "name", "code")
    out["films"] = rows("films", None, "title")
    cur = (d.rate_meta.find_one({"id": "rates"}) or {}).get("current")
    out["rate_books"] = list(d.rate_books.find({"version": cur}, NOID))
    sites = list(d.sites.find({"name": {"$in": REAL_SITES}}, NOID))
    for s in sites:
        s["show_on_website"] = s["name"] == "Green Meadows"
    sids = [s["id"] for s in sites]
    out["sites"] = sites
    for c in ("towers", "units", "floors"):
        out[c] = list(d[c].find({"site_id": {"$in": sids}}, NOID))
    out["layouts"] = rows("layouts", {"site_id": {"$in": sids}}, "name")
    lids = [x["id"] for x in out["layouts"]]
    out["layout_revs"] = list(d.layout_revs.find({"layout_id": {"$in": lids}}, NOID))
    out["packages"] = rows("packages", {"layout_id": {"$in": lids}}, "name")
    pids = [x["id"] for x in out["packages"]]
    out["package_revs"] = list(d.package_revs.find({"package_id": {"$in": pids}}, NOID))
    out["look_films"] = list(d.look_films.find({"package_id": {"$in": pids}, "status": "ready"}, NOID))
    blob = json_util.dumps(out)
    ids = set(re.findall(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|[0-9a-f]{32}", blob))
    out["assets"] = [a for a in d.assets.find({}, NOID) if a["id"] in ids]
    return out


if __name__ == "__main__":
    data = build()
    path = os.path.join(HERE, "vv_seed_bundle.json.gz")
    with gzip.open(path, "wt", encoding="utf-8", compresslevel=9) as f:
        f.write(json_util.dumps({"version": VERSION, "exported_at": datetime.now(timezone.utc).isoformat(), "collections": data}))
    counts = {k: len(v) for k, v in data.items()}
    json.dump({"version": VERSION, "counts": counts, "bytes": os.path.getsize(path)}, open(os.path.join(HERE, "bundle_manifest.json"), "w"), indent=1)
    print(os.path.getsize(path), counts, file=sys.stdout)
