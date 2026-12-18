"""VIBE1 composer (REQ-1330..1333): one Home vibe board per approved inspiration board. Sync (pymongo) so the niced worker and dry-run share it.
Source room = the board's own credited pictures; other rooms = approved, credited pictures of the board's styles closest to its palette.
Each picture once per vibe board; usage is spread across boards; < 4 rooms → "Needs more rooms" (unpublished). No AI, no writes to boards."""
import math
import os
import re
from collections import Counter

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

ROWS = [("Living", {"living", "tv_wall"}), ("Master bedroom", {"master_bedroom", "bedroom"}), ("Kids room", {"kids"}),
        ("Kitchen", {"kitchen_l", "kitchen_u", "kitchen_island", "kitchen_parallel", "kitchen_straight"}), ("Dining", {"dining"}),
        ("Study", {"study"}), ("Pooja", {"pooja"}), ("Balcony", {"balcony"})]
EXTRA = {"Bath": {"bath"}, "Foyer": {"foyer"}}
CORE = [r for r, _ in ROWS[:5]]
HERO_ROOM = {"Living room": "Living"}
SHOWN = ("Approved", "Pre-approved")
BAD = re.compile(r"\b(caf[eé]s?|restaurants?|hotels?|lobby|office|shops?|stores?|showrooms?|retail|bar|pub|salon|mall|exhibition|coworking|people|person|man|woman|girl|boy|child|baby|"
                 r"family|couple|face|portrait|logo|sign|text|deity|idol|god|goddess|ganesh\w*|krishna|lakshmi|shiva|hanuman|buddha|mandir|temple|church|mosque)\b", re.I)
NEAR = 6
CAP, LEAD_CAP = 20, 8  # spread usage: a photo appears on at most 20 vibe boards and leads a row on at most 8
MIN_ROOMS = 4


def db():
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def lab(h):
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb(h))
    x, y, z = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047, 0.2126 * r + 0.7152 * g + 0.0722 * b, (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


def pal_dist(board_hex, pic_pal):
    """Share-weighted ΔE76 from each picture colour to the nearest board colour, scaled to ~0..1."""
    bl = [lab(h) for h in board_hex if h]
    if not bl or not pic_pal:
        return 1.0
    tot = sum(c.get("share") or 0 for c in pic_pal) or 1
    return sum((c.get("share") or 0) / tot * min(math.dist(lab(c["hex"]), b) for b in bl) for c in pic_pal if c.get("hex")) / 100


def ham(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count("1") if a and b and len(a) == len(b) else 64


def num(v, d=0.0):
    if isinstance(v, dict):
        v = v.get("score")
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def gate_pic(p):
    """Automatic picture gate: shown + credited + big enough + no people/text/odd/dated signals + confident room tag + no commercial/deity/people words. Returns reason or None."""
    q = p.get("quality") if isinstance(p.get("quality"), dict) else {}
    st = p.get("stored") or {}
    words = f"{p.get('title') or ''} {' '.join(p.get('tags') or [])}"
    checks = [(p.get("status") in SHOWN, "not approved"), (bool(p.get("credit")), "no credit"), (bool(p.get("asset_id")), "no file"),
              (not p.get("reuse_blocked") and not p.get("test_only"), "blocked"), ((st.get("w") or 0) >= 900 and (st.get("h") or 0) >= 600, "too small"),
              (num(q.get("people")) <= 0.02 and num(p.get("people_clip")) <= 0.15, "people"), (num(q.get("text")) <= 0.05 and num(q.get("text_clip")) <= 0.2, "text"),
              (num(p.get("odd_clip")) <= 0.3, "odd"), (num(p.get("dated_clip")) <= 0.4, "dated"), (num(p.get("not_room")) <= 0.3, "not a room"),
              (num(p.get("room_conf"), 1) >= 0.6, "unsure room"), (not BAD.search(words), "commercial/people/deity words")]
    return next((why for ok, why in checks if not ok), None)


FIELDS = {"_id": 0, "id": 1, "status": 1, "credit": 1, "licence": 1, "source": 1, "landing_url": 1, "asset_id": 1, "stored": 1, "quality": 1, "people_clip": 1, "odd_clip": 1,
          "dated_clip": 1, "not_room": 1, "room_conf": 1, "room_class": 1, "title": 1, "tags": 1, "palette": 1, "phash": 1, "style": 1, "level_fit": 1, "reuse_blocked": 1,
          "test_only": 1, "focal": 1}


def load(d):
    """Approved boards (the 423 in the Board library gallery) + every picture they may use."""
    posters = {p["code"]: p for p in d.poster_renders.find({"collection": "Board library"}, {"_id": 0, "code": 1, "id": 1, "title": 1, "colours": 1, "asset_id": 1, "credits": 1})} \
        if "poster_renders" in d.list_collection_names() else {}
    boards = list(d.boards.find({"collection": "Board library", "mb23_status": "approved", "hidden": {"$ne": True}}, {"_id": 0}).sort("code", 1))
    pics = {p["id"]: p for p in d.pictures.find({"status": {"$in": list(SHOWN)}}, FIELDS)}
    return boards, posters, pics


def room_set(name):
    return dict(ROWS).get(name) or EXTRA.get(name) or set()


def compose_all(d=None, codes=None, blocked=frozenset()):
    d = db() if d is None else d
    boards, posters, pics = load(d)
    ok_pics = {k: p for k, p in pics.items() if not gate_pic(p)}
    by_room = {}
    for p in ok_pics.values():
        by_room.setdefault(p.get("room_class"), []).append(p)
    uses, out = (Counter(), Counter()), []
    for b in boards:
        if codes and b["code"] not in codes:
            continue
        out.append(compose(b, posters.get(b["code"]) or {}, pics, ok_pics, by_room, uses, blocked))
    return out


def credit_of(p):
    return {"picture_id": p["id"], "asset_id": p["asset_id"], "source": p.get("source"), "credit": p.get("credit"), "licence": p.get("licence"), "landing_url": p.get("landing_url"),
            "room_class": p.get("room_class"), "style": p.get("style"), "status": p.get("status"), "focal": p.get("focal"), "w": (p.get("stored") or {}).get("w"), "h": (p.get("stored") or {}).get("h")}


def compose(b, poster, pics, ok_pics, by_room, uses, blocked=frozenset()):
    palette = [x.get("hex") for x in (b.get("mb23_palette") or b.get("roles") or []) if x.get("hex")][:5] or (poster.get("colours") or [])[:5]
    own_ids = [x["picture_id"] for x in b.get("mb23_credits") or [] if x.get("picture_id")] + [x for x in b.get("poster_pool") or [] if isinstance(x, str)]
    own = [pics[i] for i in dict.fromkeys(own_ids) if i in pics]
    styles = {p.get("style") for p in own if p.get("style")}
    src_room = HERO_ROOM.get(b.get("hero_room"), b.get("hero_room") or "Living")
    used, hashes, rows, missing, why = set(), [], [], [], {}

    def take(p):
        used.add(p["id"])
        hashes.append(p.get("phash"))

    vid = f"VB-{b['code']}"

    def fresh(p):  # VB2 rejects: a picture rejected on this vibe board ("VB-…") or everywhere ("*") is never picked again
        return p["id"] not in used and (vid, p["id"]) not in blocked and ("*", p["id"]) not in blocked and all(ham(p.get("phash"), h) > NEAR for h in hashes if h)

    src = sorted([p for p in own if p["id"] in ok_pics and p.get("room_class") in room_set(src_room)], key=lambda p: pal_dist(palette, p.get("palette")))
    src_pick = []
    for p in src:
        if len(src_pick) < 2 and fresh(p):
            take(p)
            src_pick.append(p)
    if src_pick:
        rows.append({"room": src_room, "source": True, "pictures": [credit_of(p) for p in src_pick]})
    else:
        why[src_room] = "the board's own pictures of this room did not pass the gate"
    level = b.get("level")
    for room, classes in ROWS:
        if room == src_room:
            continue
        cand = [p for c in classes for p in by_room.get(c, ()) if p.get("style") in styles and fresh(p) and uses[0][p["id"]] < CAP]
        cand.sort(key=lambda p: pal_dist(palette, p.get("palette")) + 0.03 * uses[0][p["id"]] + (0.03 if p.get("status") != "Approved" else 0) - (0.02 if level in (p.get("level_fit") or []) else 0))
        pick = []
        for p in cand:
            if len(pick) < 2 and fresh(p) and (pick or uses[1][p["id"]] < LEAD_CAP):
                take(p)
                pick.append(p)
        if pick:
            rows.append({"room": room, "source": False, "pictures": [credit_of(p) for p in pick]})
        elif room in CORE:
            missing.append(room)
    for r in rows:
        for i, p in enumerate(r["pictures"]):
            uses[0][p["picture_id"]] += 1
            uses[1][p["picture_id"]] += i == 0
    gates = gates_of(rows)
    status = "composed" if len(rows) >= MIN_ROOMS and src_pick and all(gates.values()) else "needs_more_rooms"
    if not src_pick and src_room not in missing:
        missing.insert(0, src_room)
    return {"id": f"VB-{b['code']}", "source_code": b["code"], "render_id": poster.get("id"), "title": b.get("name") or poster.get("title"), "subtitle": b.get("subtitle"),
            "style": b.get("style") or b.get("name"), "styles": sorted(s for s in styles if s), "level": level, "palette": [x for x in (b.get("mb23_palette") or b.get("roles") or []) if x.get("hex")][:5],
            "mood_words": b.get("mood_words") or [], "story": b.get("story"), "materials": b.get("materials") or [], "material_kit": (b.get("material_kit") or [])[:6],
            "source_room": src_room, "rows": rows, "rooms": [r["room"] for r in rows], "missing_rooms": missing if status != "composed" else [], "why": why,
            "gates": gates, "status": status}


def gates_of(rows):
    """Room tag match + no repeat (ids and near-duplicates) — edge and title fit are measured by the renderer."""
    ids = [p["picture_id"] for r in rows for p in r["pictures"]]
    match = all(p["room_class"] in room_set(r["room"]) for r in rows for p in r["pictures"])
    return {"room_tag_match": match, "no_repeat": len(ids) == len(set(ids))}
