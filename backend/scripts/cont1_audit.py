"""CONT1 step 1 (free, no AI): audit + weakest-first 48-tile sheets for False ceiling (Inspirational / WoA, as shown with the INSP6 swap),
Bedside tables, Beds (+ frames, headboards) and the free-source Home Jewels. Reads only."""
import asyncio
import collections
import io
import json
import os
import sys

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import hj5  # noqa: E402
import pictures_quality as pq  # noqa: E402
import pre4  # noqa: E402
from core import db  # noqa: E402
from starlette.concurrency import run_in_threadpool  # noqa: E402
from storage import get_object  # noqa: E402

OUT = "/app/memory/product/cont1"
FID, UID = "799f08634b6c", "bbc054fa945c"  # REL3 fixture meeting: sees every pool / WoA / other-homes card
FREE = {"unsplash", "pixabay", "wikimedia"}
TEST = ("tscheck", "uitest")
SEM = asyncio.Semaphore(8)


def is_bed(g):
    g = g.lower()
    return g in ("bed", "beds", "bed frames") or "headboard" in g


async def cards(tab):
    return (await pre4.shown_cards(tab, FID, UID))[2]


async def measure(r):
    async with SEM:
        a = await db.assets.find_one({"id": r["asset_id"]}, {"_id": 0, "variants": 1, "width": 1, "height": 1})
        v = (a or {}).get("variants") or {}
        p = (v.get("card") or v.get("w480") or v.get("large") or v.get("original") or {}).get("path")
        if not p:
            r["missing"] = True
            return r
        try:
            data, _ = await run_in_threadpool(get_object, p)
        except Exception:
            r["missing"] = True
            return r
    img = pq.load(data)
    r["_data"] = data
    r["blur"], r["text"], r["phash"] = round(float(pq.blur_score(img)), 1), float(pq.text_score(img)), pq.phash(img)
    r["short"] = min(a.get("width") or img.width, a.get("height") or img.height)
    sc = r.get("score")
    r["q"] = round(min(r["blur"] / 300, 1) * 45 + min(r["short"] / 1200, 1) * 30 + (1 - min(r["text"] / 0.02, 1)) * 15 + (sc / 20 * 10 if sc is not None else 5), 1)
    return r


def dup_groups(rows, bits=6):
    parent = list(range(len(rows)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            if rows[i].get("phash") and rows[j].get("phash") and pq.hamming(rows[i]["phash"], rows[j]["phash"]) <= bits:
                parent[find(i)] = find(j)
    g = collections.defaultdict(list)
    for i in range(len(rows)):
        g[find(i)].append(i)
    n = 0
    for members in g.values():
        if len(members) > 1:
            n += 1
            for i in members:
                rows[i]["dup"] = f"D{n}"
    return n


def row_of(c, tab):
    return {"key": c["key"], "kind": c["kind"], "asset_id": c["asset_id"], "sha": c.get("sha"), "title": c.get("title") or "", "source": c.get("source") or "",
            "group": c["group"][1], "tabs": [tab]}


async def main():
    insp, woa = await cards("inspirational"), await cards("woa")
    sets = {"false_ceiling_inspirational": [row_of(c, "inspirational") for c in insp if pre4._fc(c)],
            "false_ceiling_woa": [row_of(c, "woa") for c in woa if pre4._fc(c)]}
    for name, test in (("bedside_tables", lambda g: "bedside" in g.lower()), ("beds", is_bed)):
        by = {}
        for tab, lst in (("inspirational", insp), ("woa", woa)):
            for c in lst:
                if c.get("asset_id") and test(str(c["group"][1] or "")):
                    k = c.get("sha") or c["key"]
                    if k in by:
                        by[k]["tabs"] = sorted(set(by[k]["tabs"]) | {tab})
                    else:
                        by[k] = row_of(c, tab)
        sets[name] = list(by.values())
    sets["home_jewels_free"] = [{"key": f"jewel:{i['id']}", "kind": "jewel", "item_id": i["id"], "asset_id": i["asset_id"], "sha": i.get("sha256"), "title": i.get("title") or "",
                                 "source": i["source"], "group": i.get("category"), "tabs": ["home_jewels"], "score": i.get("score")}
                                async for i in db.hj_items.find({"status": "approved", "source": {"$in": list(FREE)}, "uitest": {"$ne": True}}, {"_id": 0})]
    audit = {}
    for name, rows in sets.items():
        test = [r for r in rows if r["title"].lower().startswith(TEST)]
        rows = [r for r in rows if r.get("asset_id") and not r["title"].lower().startswith(TEST)]
        rows = await asyncio.gather(*[measure(r) for r in rows])
        miss = [r for r in rows if r.get("missing")]
        rows = sorted([r for r in rows if not r.get("missing")], key=lambda r: r["q"])
        ndup = dup_groups(rows)
        for f in os.listdir(OUT):
            if f.startswith(f"sheet_{name}_"):
                os.remove(f"{OUT}/{f}")
        sheets = []
        for k in range(0, len(rows), 48):
            part = rows[k:k + 48]
            tiles = [(n, r["_data"], f"q{r['q']:.0f} {r['source'][:10]}{' ' + r['dup'] if r.get('dup') else ''}") for n, r in enumerate(part, 1)]
            nm = f"sheet_{name}_{k // 48 + 1}"
            hj5.sheet(tiles, f"{OUT}/{nm}.png")
            json.dump([{"tile": n, **{x: r.get(x) for x in ("key", "kind", "item_id", "asset_id", "sha", "title", "source", "group", "tabs", "q", "blur", "text", "short", "score", "dup")}}
                       for n, r in enumerate(part, 1)], open(f"{OUT}/{nm}.json", "w"), indent=1)
            sheets.append(nm)
        qs = [r["q"] for r in rows]
        audit[name] = {"shown": len(rows), "test_fixtures": len(test), "missing_picture": len(miss), "sources": dict(collections.Counter(r["source"] for r in rows).most_common()),
                       "groups": dict(collections.Counter(r["group"] for r in rows).most_common()), "tabs": dict(collections.Counter(",".join(r["tabs"]) for r in rows)),
                       "q_min": min(qs, default=None), "q_median": sorted(qs)[len(qs) // 2] if qs else None, "q_under_50": sum(q < 50 for q in qs),
                       "blurry_under_60": sum(r["blur"] < 60 for r in rows), "small_under_800": sum(r["short"] < 800 for r in rows), "texty": sum(r["text"] >= 0.01 for r in rows),
                       "dup_groups": ndup, "in_dup_groups": sum(1 for r in rows if r.get("dup")), "sheets": sheets}
        print(name, json.dumps({k: v for k, v in audit[name].items() if k not in ("groups", "sheets")}), flush=True)
    json.dump(audit, open(f"{OUT}/audit.json", "w"), indent=1)


asyncio.run(main())
