"""FM2b review sheets: 50 Similar-look placements across 3 flat types (with the ±12% check) and 20 judge-passed generated pictures."""
import io
import json
import sys

import requests
from dotenv import dotenv_values
from PIL import Image, ImageDraw, ImageFont, ImageOps
from pymongo import MongoClient

E = dotenv_values("/app/backend/.env")
db = MongoClient(E["MONGO_URL"])[E["DB_NAME"]]
BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"]
H = {"Authorization": "Bearer " + requests.post(f"{BASE}/api/auth/login", json={"email": "designer@vvinterio.test", "password": E["SEED_STAFF_PASSWORD"]}).json()["token"]}
F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
FB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 13)
OUT = "/app/test_reports/fm2b_review"
LV = {"minimal": "Minimal", "modern": "Modern", "royal": "Luxe"}


def img(p):
    u = p["display"]["card"]
    return Image.open(io.BytesIO(requests.get(u if u.startswith("http") else BASE + u, headers=H, timeout=60).content)).convert("RGB")


def sheet(rows, title, path, lines):
    cols, w, ph, th = 5, 360, 230, 78
    s = Image.new("RGB", (cols * w + 20, ((len(rows) + cols - 1) // cols) * (ph + th) + 60), "#f6f3ee")
    d = ImageDraw.Draw(s)
    d.text((12, 14), title, font=FB, fill="#222")
    for i, r in enumerate(rows):
        x, y = 10 + (i % cols) * w, 46 + (i // cols) * (ph + th)
        try:
            s.paste(ImageOps.fit(img(r["picture"]), (w - 10, ph), Image.LANCZOS), (x, y))
        except Exception as e:  # noqa: BLE001
            d.text((x + 8, y + 100), f"picture missing {e}"[:48], font=F, fill="#a00")
        for k, t in enumerate(lines(i, r)):
            d.text((x, y + ph + 4 + 17 * k), t[:52], font=FB if k == 0 else F, fill="#222" if k == 0 else "#555")
    s.save(path, quality=82)
    return path


def similar(lids):
    rows = []
    for lid in lids:
        d = requests.get(f"{BASE}/api/fit/layouts/{lid}", headers=H, timeout=180).json()
        for r in d["rooms"]:
            g = db.fit_rooms.find_one({"id": r["group_id"]}, {"_id": 0, "kind": 1, "room_def.L": 1, "room_def.W": 1})
            area = g["room_def"]["L"] * g["room_def"]["W"]
            for c in r["categories"]:
                for o in c["options"]:
                    if o["source"] != "Similar look":
                        continue
                    p = db.eng0_pictures.find_one({"id": o["picture"]["id"]}, {"_id": 0, "slot_id": 1, "room": 1, "room_area": 1, "room_kind": 1, "level": 1, "category": 1, "tags": 1})
                    pa = p.get("room_area")
                    if not pa:
                        import fit as FIT
                        gg = db.fit_rooms.find_one({"id": FIT.group_of_option(p["slot_id"])}, {"_id": 0, "kind": 1, "room_def.L": 1, "room_def.W": 1})
                        pa, p["room_kind"] = gg["room_def"]["L"] * gg["room_def"]["W"], gg["kind"]
                    rows.append({"flat": d["flat_type"]["code"], "room": r["name"], "size": r["size"], "kind": g["kind"], "area": round(area, 1), "category": c["label"], "level": o["level"],
                                 "type": o["type"], "picture": o["picture"], "pic_room": p["room"], "pic_kind": p["room_kind"], "pic_area": round(pa, 1), "pic_level": p["level"], "pic_cat": p["category"],
                                 "delta_pct": round(100 * (pa - area) / area, 1), "room_ok": p["room_kind"] == g["kind"], "level_ok": p["level"] == o["level"],
                                 "size_ok": abs(pa - area) <= 0.12 * area, "category_ok": p["category"] == c["category"] if "category" in c else True})
    return rows


if __name__ == "__main__":
    lids = sys.argv[1:]
    rows = similar(lids)
    by = {}
    for r in rows:
        by.setdefault(r["flat"], []).append(r)
    pick = []
    while len(pick) < 50 and any(by.values()):  # spread across the 3 flat types
        for k in list(by):
            if by[k] and len(pick) < 50:
                pick.append(by[k].pop(0))
    ok = sum(1 for r in pick if r["room_ok"] and r["level_ok"] and r["size_ok"])
    json.dump({"total_similar": len(rows), "checked": len(pick), "auto_ok": ok, "rows": [{**{k: v for k, v in r.items() if k != "picture"}, "picture_id": r["picture"]["id"]} for r in pick]},
              open(f"{OUT}/similar_check.json", "w"), indent=1, ensure_ascii=False)
    sheet(pick, f"FM2b · {len(pick)} Similar-look placements · room / level / size ±12% auto-check {ok}/{len(pick)} — option (top) ← picture made for (bottom)",
          f"{OUT}/similar_sheet.jpg", lambda i, r: [f"{i + 1}. {r['flat']} · {r['room']} {r['size']} · {r['category']}", f"option: {r['type']} · {LV[r['level']]} · {r['area']} sq ft",
                                                    f"picture: {r['pic_room']} · {LV[r['pic_level']]} · {r['pic_area']} sq ft", f"Δ size {r['delta_pct']:+}% · {'OK' if r['room_ok'] and r['level_ok'] and r['size_ok'] else 'CHECK'}"])
    passed = list(db.eng0_pictures.find({"fm2b": True, "judge.pass": True}, {"_id": 0}).sort("created_at", 1))
    sel = passed[:: max(1, len(passed) // 20)][:20]
    import fit as FIT
    rows2 = [{**p, "picture": FIT.vv_pic(p)} for p in sel]
    json.dump([{k: p.get(k) for k in ("id", "slot_id", "room", "category", "level", "tags", "judge", "attempt", "layout_id")} for p in sel], open(f"{OUT}/judge_passed.json", "w"), indent=1,
              ensure_ascii=False, default=str)
    sheet(rows2, f"FM2b · {len(sel)} of {len(passed)} judge-passed pictures (Claude Opus 5.5) · gpt-image-2 · labelled grey-box + wall-by-wall", f"{OUT}/judge_passed_sheet.jpg",
          lambda i, p: [f"{i + 1}. {p['room']} {p['tags']['size']} · {p['tags']['category']}", f"{p['tags']['type']} · {LV[p['level']]} · try {p.get('attempt')}",
                        f"judge mean {p['judge']['mean']} · min {min(p['judge']['scores'].values())}", (p["judge"].get("reasons") or [""])[0][:52]])
    print(json.dumps({"similar_total": len(rows), "similar_checked": len(pick), "similar_auto_ok": ok, "passed_total": len(passed), "passed_sheet": len(sel)}))
