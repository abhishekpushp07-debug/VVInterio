"""CONT1 Owner steer (free, no AI): drop over-the-top designs by their prompt, keep ONE best image per design-matrix cell (silhouette / layout),
drop pHash look-alikes, re-check the 9 pilots. Writes sheet_<cat>_steer.png + steer.json in cont1/scale."""
import io
import json
import sys

sys.path.insert(0, "/app/backend")
import hj5  # noqa: E402
import pictures_quality as pq  # noqa: E402
from PIL import Image  # noqa: E402

D = "/app/memory/product/cont1"
OUT_OF_BRIEF = {"mother-of-pearl": "bone / mother-of-pearl inlay", "canopy": "canopy bed", "carved indian": "carved palace look", "stitched leather": "leather hotel bed",
                "organic layered": "organic blob ceiling", "stretch-fabric": "stretch-ceiling gimmick", "ivory and gold": "heavy gold"}
CELL = {"bedside": ["fluted walnut", "cane", "brass inlay", "marble top", "travertine", "lacquer", "boucle", "floating", "pill", "two-tone", "sculpted"],
        "ceiling": ["perimeter cove", "coffered", "rafter", "panelled", "pop false ceiling with fine brass", "layered tray"],
        "bed": ["channel-tufted", "wingback", "cane", "panelled", "platform", "arched", "boucle"]}


def judge(r):
    p = r["prompt"].lower()
    bad = next((why for k, why in OUT_OF_BRIEF.items() if k in p), None)
    cell = next((c for c in CELL[r["cat"]] if c in p), None)
    return bad, cell


def main():
    scale = json.load(open(f"{D}/scale/scale.json"))
    pilot = {r["id"]: r for r in json.load(open(f"{D}/pilot/pilot.json"))}
    approved_pilot = [f"{c}_{i}" for c in ("ceiling", "bedside", "bed") for i in (1, 3, 5)]
    rows = [{**r, "where": "scale"} for r in scale.values() if r.get("size") and not r.get("dropped")] + [{**pilot[i], "where": "pilot"} for i in approved_pilot]
    out = {"dropped": [], "kept": []}
    for cat in ("bedside", "ceiling", "bed"):
        best = {}
        for r in [r for r in rows if r["cat"] == cat]:
            bad, cell = judge(r)
            if bad or not cell:
                out["dropped"].append({"id": r["id"], "where": r["where"], "why": bad or "not in the design matrix"})
                continue
            sc = (r["qa"].get("premium") or 0) + (r["qa"].get("photoreal") or 0) + (1 if r["where"] == "pilot" else 0)  # approved pilots win a tie
            if cell not in best or sc > best[cell][0]:
                if cell in best:
                    out["dropped"].append({"id": best[cell][1]["id"], "where": best[cell][1]["where"], "why": f"same {cell} as another — kept the better one"})
                best[cell] = (sc, r)
            else:
                out["dropped"].append({"id": r["id"], "where": r["where"], "why": f"same {cell} as another — kept the better one"})
        keep = []
        for _, r in sorted(best.values(), key=lambda x: -x[0]):
            img = Image.open(f"{D}/{r['where']}/{r['id']}.png")
            ph = pq.phash(img)
            twin = next((k for k in keep if pq.hamming(k["phash"], ph) <= 10), None)
            if twin:
                out["dropped"].append({"id": r["id"], "where": r["where"], "why": f"looks like {twin['id']}"})
                continue
            keep.append({**r, "phash": ph, "cell": judge(r)[1]})
        tiles = []
        for n, r in enumerate(keep, 1):
            b = io.BytesIO()
            Image.open(f"{D}/{r['where']}/{r['id']}.png").convert("RGB").save(b, "JPEG", quality=85)
            tiles.append((n, b.getvalue(), f"{r['where'][0].upper()}:{r['id']} {r['cell'][:12]}"))
        hj5.sheet(tiles, f"{D}/scale/sheet_{cat}_steer.png")
        out["kept"] += [{"tile": n, "cat": cat, "id": r["id"], "where": r["where"], "cell": r["cell"]} for n, r in enumerate(keep, 1)]
        print(cat, "kept", len(keep), [r["id"] for r in keep])
    json.dump(out, open(f"{D}/scale/steer.json", "w"), indent=1)
    print("dropped", len(out["dropped"]), "pilot dropped", [d for d in out["dropped"] if d["where"] == "pilot"])


main()
