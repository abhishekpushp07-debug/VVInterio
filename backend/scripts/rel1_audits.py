"""REL1 release audits (read-only; never writes family data).
  python scripts/rel1_audits.py lightness|privacy|roles|ai-snap|ai-diff
Reports land in /app/memory/product/rel1/audit_<name>.md (roles) or stdout JSON."""
import inspect
import io
import json
import os
import re
import sys

import httpx
from dotenv import load_dotenv
from pymongo import MongoClient

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(HERE, ".env"))
sys.path.insert(0, HERE)
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
API = "http://localhost:8001/api"
OUT = "/app/memory/product/rel1"
PRICE = re.compile(r"₹|\"(price|mrp|cost|unit_price|amount|rate_per)[a-z_]*\"\s*:\s*[0-9\"]", re.I)


def lightness():
    copied = list(db.vv_items.find({"copied_from": {"$exists": True}}, {"asset_id": 1, "copied_from": 1, "_id": 0}))
    src = {d["id"]: d.get("asset_id") for d in db.vv_items.find({"id": {"$in": [c["copied_from"] for c in copied]}}, {"id": 1, "asset_id": 1})}
    new_bytes = [c for c in copied if c.get("asset_id") and src.get(c["copied_from"]) and c["asset_id"] != src[c["copied_from"]]]
    dup = list(db.assets.aggregate([{"$match": {"sha256": {"$type": "string"}}}, {"$group": {"_id": "$sha256", "n": {"$sum": 1}}}, {"$match": {"n": {"$gt": 1}}}, {"$count": "c"}]))
    live = set(db.assets.distinct("id"))
    groups = list(db.store_files.aggregate([{"$match": {"sha256": {"$type": "string"}}}, {"$group": {"_id": "$sha256", "k": {"$push": "$key"}}}, {"$match": {"k.1": {"$exists": True}}}]))
    asset_of = lambda k: (k.split("/") + ["", "", ""])[2]  # noqa: E731 — catalogue/<area>/<asset_id>/<variant>
    live_dups = [g for g in groups if len({asset_of(k) for k in g["k"] if asset_of(k) in live}) > 1]
    orphans = sorted({asset_of(k) for g in groups for k in g["k"] if asset_of(k) not in live})
    return {"duplicated_stored_files_live": len(live_dups), "orphan_store_rows_from_dropped_fixtures": len(orphans),"copied_or_linked_items": len(copied), "copies_with_new_stored_bytes": len(new_bytes), "assets_sharing_sha256": (dup[0]["c"] if dup else 0)}


def _secrets():
    return [v for k, v in os.environ.items() if re.search(r"KEY|SECRET|TOKEN|PASSWORD", k) and v and len(v) >= 12]


def _text(r):
    if r.headers.get("content-type", "").startswith("application/pdf"):
        import pymupdf
        return "\n".join(pg.get_text() for pg in pymupdf.open(stream=io.BytesIO(r.content), filetype="pdf"))
    return r.text


def privacy():
    fams = [f["id"] for f in db.families.find({}, {"id": 1})]
    secrets = _secrets()
    found, checked = [], 0
    sources = [("share_links", ["/public/share/{t}", "/public/share/{t}/book"]), ("fav_shares", ["/public/favourites/{t}"]), ("sel_shares", ["/public/selection/{t}"])]
    with httpx.Client(timeout=60) as c:
        for coll, paths in sources:
            for s in db[coll].find({"token": {"$exists": True}}, {"token": 1, "family_id": 1, "unit_id": 1}).sort("_id", -1).limit(15):
                unit = db.units.find_one({"id": s.get("unit_id")}, {"code": 1}) or {}
                for p in paths:
                    r = c.get(API + p.format(t=s["token"]))
                    if r.status_code != 200:
                        continue
                    checked += 1
                    t = _text(r)
                    bad = []
                    if PRICE.search(t):
                        bad.append("price")
                    if any(f in t for f in fams if f != s.get("family_id")):
                        bad.append("cross-family")
                    if unit.get("code") and len(unit["code"]) >= 3 and unit["code"] in t:
                        bad.append("flat-code")
                    if any(v in t for v in secrets):
                        bad.append("secret")
                    if bad:
                        found.append({"route": p.split("{")[0], "coll": coll, "issues": bad})
        if os.path.exists("/app/.vv_local/rel1/fx.json"):
            sys.path.insert(0, os.path.join(HERE, "e1_tests"))
            from conftest import client_for

            fx = json.load(open("/app/.vv_local/rel1/fx.json"))
            o, sid, code = client_for("owner@vvinterio.test"), fx["session"], "101"
            liv = fx["spaces_marine"]["Living room"]
            surfaces = [("tv", lambda: c.get(f"{API}/public/tv/state", params={"token": fx["tv"]}), True), ("share", lambda: c.get(f"{API}/public/share/{fx['share']}"), True),
                        ("share-book", lambda: c.get(f"{API}/public/share/{fx['share']}/book"), True), ("present", lambda: o.get(f"/present/{sid}"), False),
                        ("inspo", lambda: o.get(f"/card1/{sid}/inspo", params={"space": liv}), False), ("inspirational", lambda: o.get(f"/card1/{sid}/inspirational"), False),
                        ("woa", lambda: o.get(f"/card1/{sid}/woa"), False), ("hub", lambda: o.get(f"/card1/{sid}/hub"), False),
                        ("selections", lambda: o.get(f"/card1/{sid}/selections"), False), ("version", lambda: o.get(f"/card1/{sid}/versions/1"), False),
                        ("version-pdf", lambda: o.get(f"/card1/{sid}/versions/1/pdf"), False)]
            for tab in ("designs", "inspiration", "vibe", "rooms", "colours"):
                surfaces.append((f"cards-{tab}", lambda tab=tab: o.get(f"/card1/{sid}/cards/{tab}", params={"room": liv}), False))
            for label, f, public in surfaces:
                r = f()
                checked += 1
                t, bad = _text(r), []
                if r.status_code != 200:
                    bad.append(f"status {r.status_code}")
                if PRICE.search(t):
                    bad.append("price")
                if any(x in t for x in fams if x != fx["family"]):
                    bad.append("cross-family")
                if public and re.search(rf"(?<![0-9A-Za-z_-]){code}(?![0-9A-Za-z_-])", t):
                    bad.append("flat-code")
                if any(v in t for v in secrets):
                    bad.append("secret")
                if bad:
                    found.append({"route": label, "issues": bad})
        for p in ["/public/site", "/public/brand", "/public/hub", "/public/societies", "/health", "/openapi.json"]:
            r = c.get(API + p)
            checked += 1
            if any(v in r.text for v in secrets):
                found.append({"route": p, "issues": ["secret"]})
    return {"responses_checked": checked, "findings": found}


def _roles_of(call):
    names = [getattr(call, "__qualname__", str(call))]
    for cell in (getattr(call, "__closure__", None) or ()):
        v = cell.cell_contents
        if isinstance(v, (list, tuple, set, frozenset)) and v and all(isinstance(x, str) for x in v):
            names.append("/".join(sorted(v)))
    return " ".join(names).replace(".<locals>", "")


def roles():
    from server import app

    def walk(routes, prefix=""):
        for r in routes:
            if hasattr(r, "original_router"):
                ctx = r.include_context
                yield from walk(r.original_router.routes, prefix + ((ctx.get("prefix") if isinstance(ctx, dict) else getattr(ctx, "prefix", "")) or ""))
            elif hasattr(r, "dependant"):
                yield prefix, r

    rows, public_writes = [], []
    for prefix, r in walk(app.routes):
        deps = []
        stack = list(r.dependant.dependencies)
        while stack:
            d = stack.pop()
            if d.call and not inspect.isclass(d.call):
                deps.append(_roles_of(d.call))
            stack.extend(d.dependencies)
        guard = "; ".join(sorted(set(deps))) or "public"
        for m in sorted(r.methods - {"HEAD", "OPTIONS"}):
            rows.append((prefix + r.path, m, guard))
            if guard == "public" and m != "GET":
                public_writes.append(f"{m} {prefix + r.path}")
    with open(f"{OUT}/audit_roles.md", "w") as f:
        f.write(f"# Role audit — routes × guards ({len(rows)} route-methods)\n\nGenerated by `scripts/rel1_audits.py roles`. `public` = no sign-in dependency (token-in-URL or open by design).\n\n## Public non-GET routes ({len(public_writes)}) — reviewed: tokens, enquiries, pageviews, TV claim, webhooks\n\n")
        f.write("\n".join(f"- `{w}`" for w in public_writes) + "\n\n## Full table\n\n| Route | Method | Guard |\n|---|---|---|\n")
        f.write("\n".join(f"| `{p}` | {m} | {g} |" for p, m, g in sorted(rows)) + "\n")
    return {"route_methods": len(rows), "public": sum(1 for x in rows if x[2] == "public"), "public_non_get": len(public_writes)}


def load(fx_path="/app/.vv_local/rel1/fx.json", n=50):
    sys.path.insert(0, os.path.join(HERE, "e1_tests"))
    import time

    from conftest import client_for

    fx = json.load(open(fx_path))
    o = client_for("owner@vvinterio.test")
    sid, liv = fx["session"], fx["spaces_marine"]["Living room"]
    calls = {"pack": lambda: o.get(f"/vv/flats/{fx['unit']}/pack"), "inspo": lambda: o.get(f"/card1/{sid}/inspo", params={"space": liv}),
             "hub": lambda: o.get(f"/card1/{sid}/hub"), "copy_preview": lambda: o.post("/vv/copy/preview", json=fx["copy_body"]),
             "coverage": lambda: o.get("/vv/coverage", params={"project_id": fx["project"]}), "tv_state": lambda: httpx.get(f"{API}/public/tv/state", params={"token": fx["tv"]})}
    out = {}
    for k, f in calls.items():
        ms = []
        for _ in range(n):
            t0 = time.perf_counter()
            r = f()
            ms.append((time.perf_counter() - t0) * 1000)
        ms.sort()
        out[k] = {"status": r.status_code, "p50": round(ms[n // 2]), "p75": round(ms[int(n * 0.75)]), "max": round(ms[-1])}
    return out


ROLE_USERS = {"Owner": "owner@vvinterio.test", "Designer": "designer@vvinterio.test", "Consultant": "consultant@vvinterio.test", "Front desk": "frontdesk@vvinterio.test",
              "Estimator": "estimator@vvinterio.test", "Publisher": "publisher@vvinterio.test", "Finance maker": "finance.maker@vvinterio.test"}


def probe():
    """Every guarded write route: signed-out → 401, and one role outside its list → 401/403 (dummy ids, so nothing real can change)."""
    sys.path.insert(0, os.path.join(HERE, "e1_tests"))
    from conftest import client_for

    rows = [ln.split("|")[1:4] for ln in open(f"{OUT}/audit_roles.md") if ln.startswith("| `")]
    clients = {r: client_for(e) for r, e in ROLE_USERS.items()}
    anon = httpx.Client(base_url=API, timeout=30)
    fails, n = [], 0
    for path, m, guard in ((a.strip(" `"), b.strip(), c.strip()) for a, b, c in rows):
        if m == "GET" or guard == "public" or "limit.dep" in guard:
            continue
        url = re.sub(r"\{[^}]+\}", "rel1-probe", path)[len("/api"):]
        allowed = set(re.findall(r"(?:Owner|Designer|Consultant|Front desk|Estimator|Publisher)", guard.split(".dep", 1)[1])) if ".dep " in guard else ({"Owner"} if "owner_only" in guard else None)
        r = anon.request(m, url, json={})
        n += 1
        if r.status_code != 401:
            fails.append(f"{m} {path} signed-out → {r.status_code}")
        if allowed:
            outsider = next(x for x in ROLE_USERS if x not in allowed)
            r = clients[outsider].request(m, url, json={})
            n += 1
            if r.status_code not in (401, 403):
                fails.append(f"{m} {path} as {outsider} → {r.status_code}")
    return {"requests": n, "refusal_failures": fails}


def _ai():
    return db.ai_calls.count_documents({"mock": {"$ne": True}})


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "ai-snap":
        open("/app/.vv_local/rel1/ai_snap", "w").write(str(_ai()))
        print(json.dumps({"paid_ai_calls": _ai()}))
    elif cmd == "ai-diff":
        print(json.dumps({"paid_ai_calls_added": _ai() - int(open("/app/.vv_local/rel1/ai_snap").read())}))
    else:
        print(json.dumps({"lightness": lightness, "privacy": privacy, "roles": roles, "load": load, "probe": probe}[cmd](), indent=1))
