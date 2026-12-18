"""VIBE2 V2.2 free-repository harvest for the gap targets (REQ-1531..1533). Pixabay, Openverse, Wikimedia only (stored copies allowed; licence rules unchanged).
  /root/vv-curation-venv/bin/python scripts/vibe2_free.py harvest N   → pictures_job with targeted queries (niced, background) → Candidates batch vibe2_free
  python scripts/vibe2_free.py pick                                  → VIBE1 pre-filter + dry compose with the candidates: only those a gap board would use
  python scripts/vibe2_free.py sheets [MANIFEST]                                → each picked candidate at its on-poster crop, full resolution (/tmp/v2/f_*.jpg)
  python scripts/vibe2_free.py decide '{"i": "reason"}'               → rejects (reason each); the rest approved into the library + reviewed for VB
Approved pictures: status Approved, tagged room/level/style/materials, credit + licence kept; recorded in vibe_picture_reviews (round "v2.2")."""
import json
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(HERE), ".env"))
JOB, TMP, OUT = "vibe2_free", "/tmp/v2", "/app/memory/product/vibe2"
LEVEL_WORD = {"royal": ["luxury", "elegant"], "modern": ["modern", "contemporary"], "minimal": ["minimalist", "scandinavian"]}
ROOM_WORD = {"Kids room": ("kids", ["kids bedroom", "children bedroom"]), "Kitchen": ("kitchen_l", ["kitchen interior", "kitchen"]),
             "Dining": ("dining", ["dining room", "dining area"]), "Living": ("living", ["living room", "living room interior"]), "Master bedroom": ("master_bedroom", ["bedroom interior", "master bedroom"])}
COLOUR_WORD = {"sage": "sage green", "deep green": "green", "deep plum": "plum", "deep brown": "brown wood", "terracotta": "terracotta", "mustard": "mustard",
               "charcoal": "dark grey", "deep navy": "navy blue", "teal": "teal", "blue": "blue", "pink": "pink", "plum": "plum", "neutral": "beige"}


def now():
    return datetime.now(timezone.utc).isoformat()


def plan():
    t = json.load(open(f"{OUT}/targets.json"))["targets"]
    seen, out = set(), []
    for r in sorted(t, key=lambda r: (r["level"] != "royal", -r["score"]))[:40]:
        rc, rws = ROOM_WORD[r["room"]]
        acc = r["palette_family"].split(" ", 1)[1]
        mat = r["material_family"] if r["material_family"] in ("marble", "brass", "walnut", "oak", "teak", "velvet", "rattan", "terrazzo", "stone", "concrete") else ""
        for q in (f"{LEVEL_WORD[r['level']][0]} {rws[0]}", f"{LEVEL_WORD[r['level']][1]} {COLOUR_WORD.get(acc, '')} {rws[1]}", f"{mat} {rws[0]}" if mat else ""):
            q = " ".join(q.split())
            if q and q not in seen:
                seen.add(q)
                out.append({"style": (r["styles"] or [None])[0], "room": rc, "q": q, "short": q})
    return out


def harvest(n):
    import pictures_job as J
    orig = J.settings
    J.settings = lambda: {**orig(), "pre_approval": False}
    print(J.run(JOB, plan(), target_new=n, providers=["pixabay", "openverse", "wikimedia"]))


def pick():
    import vibe1_compose as V
    d = V.db()
    cands = {p["id"]: p for p in d.pictures.find({"batch_id": JOB, "status": "Candidate"}, V.FIELDS)}
    pre = {}
    for p in cands.values():
        p["status"] = "Approved"  # dry run only: as if approved
        why = V.gate_pic(p) or (V.white_void(p) and "white void") or (V.CGI.search(V.pic_text(p)) and "CGI words") or (p.get("angle") == "detail" and "detail shot")
        pre[p["id"]] = why
    ok = {k: p for k, p in cands.items() if not pre[k]}
    blocked = {(r["vibe_id"], r["picture_id"]) for r in d.vibe_rejects.find({}, {"_id": 0, "vibe_id": 1, "picture_id": 1})}
    boards, posters, pics = V.load(d)
    pics.update(ok)
    okp = {k: p for k, p in pics.items() if not V.gate_pic(p)}
    by_room = {}
    for p in okp.values():
        by_room.setdefault(p.get("room_class"), []).append(p)
    from collections import Counter
    uses, use = (Counter(), Counter()), {}
    frozen = V.frozen_approved(d, blocked)
    for vb in frozen.values():
        for r in vb["rows"]:
            for i, p in enumerate(r["pictures"]):
                uses[0][p["picture_id"]] += 1
                uses[1][p["picture_id"]] += i == 0
    for b in boards:
        if f"VB-{b['code']}" in frozen:
            continue
        v = V.compose(b, posters.get(b["code"]) or {}, pics, okp, by_room, uses, blocked)
        if v["status"] != "composed":
            continue
        for r in v["rows"]:
            for p in r["pictures"]:
                if p["picture_id"] in ok:
                    use.setdefault(p["picture_id"], []).append((v["id"], r["room"]))
    man = [{"picture_id": k, "room": u[0][1], "boards": [x[0] for x in u]} for k, u in sorted(use.items(), key=lambda kv: -len(kv[1]))]
    json.dump({"picked": man, "pre_rejects": {k: v for k, v in pre.items() if v}, "at": now()}, open(f"{OUT}/free_pick.json", "w"), indent=1)
    print(json.dumps({"candidates": len(cands), "pre_filter_out": sum(1 for v in pre.values() if v), "passed": len(ok), "used_by_a_composed_board": len(man),
                      "boards_touched": len({b for m in man for b in m["boards"]})}))


def sheets(name="free_pick"):
    import vibe1_render as R
    from vibe1_review import D, fetch
    man = json.load(open(f"{OUT}/{name}.json"))["picked"]
    os.makedirs(TMP, exist_ok=True)
    for f in os.listdir(TMP):
        if f.startswith("f_"):
            os.remove(os.path.join(TMP, f))
    from PIL import Image, ImageDraw
    for i, m in enumerate(man):
        p = D.pictures.find_one({"id": m["picture_id"]}, {"_id": 0, "asset_id": 1, "focal": 1, "title": 1, "source": 1})
        w, h = R.W - 2 * R.M, (R.W - 2 * R.M) * 9 // 16  # the largest box a non-source picture gets on a poster (full-width row)
        sheet = Image.new("RGB", (w, h + 40), (245, 240, 232))
        ImageDraw.Draw(sheet).text((4, 8), f"#{i}  {m['room']}  ·  {m['picture_id']}  ·  {p.get('source')}  ·  {len(m['boards'])} boards", font=R.font(R.SANSB, 18), fill=(31, 26, 20))
        sheet.paste(R.crop(fetch(p["asset_id"]), w, h, p.get("focal")), (0, 40))
        sheet.save(f"{TMP}/f_{i:02d}.jpg", quality=88)
    print(len(man))


def decide(rejects, name="free_pick"):
    from vibe1_review import D
    man = json.load(open(f"{OUT}/{name}.json"))["picked"]
    rnd = "v2.2" if name == "free_pick" else f"v2.{name}"
    n = {"approved": 0, "rejected": 0}
    for i, m in enumerate(man):
        pid, why = m["picture_id"], rejects.get(str(i))
        if why:
            D.pictures.update_one({"id": pid}, {"$set": {"status": "Rejected", "reject_reason": f"VIBE2 review: {why}", "decided_by": "builder VIBE2 eye review (full resolution)", "decided_at": now()}})
            n["rejected"] += 1
        else:
            D.pictures.update_one({"id": pid}, {"$set": {"status": "Approved", "vibe2": D.pictures.find_one({"id": pid}).get("vibe2") or "free", "decided_by": "builder VIBE2 eye review (full resolution)", "decided_at": now()}})
            D.assets.update_one({"id": D.pictures.find_one({"id": pid})["asset_id"]}, {"$set": {"classification": "approved"}})
            n["approved"] += 1
        D.vibe_picture_reviews.update_one({"picture_id": pid}, {"$set": {"picture_id": pid, "decision": "rejected" if why else "approved", "reason": why or "", "round": rnd,
                                                                         "by": "builder VIBE2 eye review (full resolution, on-poster crop)", "at": now()}}, upsert=True)
        if why:
            D.vibe_rejects.update_one({"vibe_id": "*", "picture_id": pid}, {"$set": {"reason": why, "round": rnd, "at": now()}}, upsert=True)
    print(json.dumps(n))


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "plan":
        print(json.dumps(plan(), indent=0))
    elif c == "harvest":
        harvest(int(sys.argv[2]))
    elif c == "pick":
        pick()
    elif c == "sheets":
        sheets(*sys.argv[2:3])
    elif c == "decide":
        decide(json.loads(sys.argv[2]), *sys.argv[3:4])
