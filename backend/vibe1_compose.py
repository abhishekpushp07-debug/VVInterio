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
FAMS = {"marble": r"marble|statuario|calacatta|nero|onyx", "brass": r"brass|gold|gilded|bronze|champagne", "velvet": r"velvet", "fluted": r"flute|fluted|reeded|ribbed|channel",
        "lacquer": r"lacquer|gloss|high-gloss", "mirror": r"mirror|crystal|chandelier", "oak": r"\boak", "teak": r"teak|sheesham|rosewood", "walnut": r"walnut",
        "linen": r"linen|cotton|boucl", "jute": r"jute|sisal|wool|woven|dhurrie", "rattan": r"rattan|cane|wicker|bamboo", "leather": r"leather", "stone": r"stone|travertine|limestone|slate|granite",
        "concrete": r"concrete|cement|microcement", "terrazzo": r"terrazzo", "tiles": r"tile|encaustic|athangudi", "plaster": r"plaster|lime|limewash|venetian", "glass": r"glass",
        "wallpaper": r"wallpaper|wallcovering|silk", "terracotta": r"terracotta|clay|brick", "metal": r"black metal|iron|steel"}
FAMS = {k: re.compile(v, re.I) for k, v in FAMS.items()}
LEVELS = {"royal": {"royal", "luxe"}, "luxe": {"royal", "luxe"}, "modern": {"modern"}, "minimal": {"minimal"}}
CGI = re.compile(r"\b(3d|render(ing|ed)?|cgi|visuali[sz]ation|isolated|white background|cut ?out|mock ?up|png|clipart|vector|illustration)\b", re.I)
ROOM_WORDS = [("Dining", r"\bdining"), ("Kitchen", r"\bkitchen"), ("Master bedroom", r"\bbed ?room|\bbed\b"), ("Bath", r"\bbath(room)?\b|\btoilet|\bshower"),
              ("Living", r"\bliving ?room|\blounge"), ("Study", r"\bstudy\b|\bhome office|\bdesk\b"), ("Balcony", r"\bbalcon|\bterrace|\bpatio"),
              ("Kids room", r"\bkids?\b|\bnursery|\bchild"), ("Foyer", r"\bfoyer|\bentrance|\bhallway"), ("Pooja", r"\bpooja|\bpuja")]
ROOM_WORDS = [(r, re.compile(x, re.I)) for r, x in ROOM_WORDS]
MIN_COHERENCE = 1
REGIONAL = re.compile(r"\b(japan\w*|tatami|shoji|zen|chinese|oriental|moroccan|arabic|victorian|farmhouse|rustic|tropical|mediterranean|cottage|nautical|coastal|boho|bohemian)\b", re.I)
MAX_PAL = 0.15  # palette closeness cap (ΔE/100, share-weighted): a white kitchen does not join a cinnamon board
CAP, LEAD_CAP = 20, 8  # spread usage: a photo appears on at most 20 vibe boards and leads a row on at most 8
AI_CAP, AI_LEAD_CAP = 6, 3  # VIBE2 (root): an AI-made photo on at most 6 vibe boards, leading a row on at most 3 — Luxe boards must not look alike


def is_ai(p):
    return p.get("kind") == "ai" or bool(p.get("ai_made"))


def caps(p):
    return AI_CAP, AI_LEAD_CAP  # V2.8c (root): every picture, free or AI, on ≤ 6 approved vibe boards and leading a row on ≤ 3
MIN_ROOMS = 4
DROPS, WV_OK, SRC_FLAWED = set(), set(), set()  # BC1: (vibe id, room) rows not to fill again; pictures approved in eye review; BC1c: boards whose source-row picture failed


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
    pl = [lab(c["hex"]) for c in pic_pal if c.get("hex")]
    there = sum((c.get("share") or 0) / tot * min(math.dist(lab(c["hex"]), b) for b in bl) for c in pic_pal if c.get("hex"))
    back = sum(min(math.dist(b, x) for x in pl) for b in bl) / len(bl)  # every board colour (cinnamon, rust…) must show up too, not just the cream
    return (there + back) / 200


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
          "test_only": 1, "focal": 1, "materials": 1, "styles": 1, "angle": 1, "kind": 1, "ai_made": 1, "vibe2_prompt": 1, "vibe2_board": 1, "twins": 1}


def load(d):
    """Approved boards (the 423 in the Board library gallery) + every picture they may use."""
    posters = {p["code"]: p for p in d.poster_renders.find({"collection": "Board library"}, {"_id": 0, "code": 1, "id": 1, "title": 1, "colours": 1, "asset_id": 1, "credits": 1})} \
        if "poster_renders" in d.list_collection_names() else {}
    boards = list(d.boards.find({"collection": "Board library", "mb23_status": "approved", "hidden": {"$ne": True}}, {"_id": 0}).sort("code", 1))
    pics = {p["id"]: p for p in d.pictures.find({"status": {"$in": list(SHOWN)}}, FIELDS)}
    return boards, posters, pics


def fams_of(text):
    return {k for k, rx in FAMS.items() if rx.search(text or "")}


def board_fams(b):
    txt = " ".join([*(b.get("materials") or []), *(b.get("furniture") or []), *(b.get("lighting") or []), *(b.get("decor") or []), b.get("feature_wall") or ""])
    return fams_of(txt)


def pic_text(p):
    return f"{p.get('title') or ''} {' '.join(p.get('tags') or [])} {' '.join(p.get('materials') or [])}"


def coherence(p, fams, style_name):
    """No-AI style coherence: material families shared with the board (picture materials + caption + tags); +2 when the picture was made for this very style."""
    sc = len(fams & fams_of(pic_text(p)))
    if style_name and style_name.lower() in (p.get("title") or "").lower():
        sc += 2
    return sc


def level_ok(p, level, styles):
    lv = set(p.get("level_fit") or [])
    if lv:
        return bool(lv & LEVELS.get(level, {level}))
    return any(x.get("id") in styles and (x.get("p") or 0) >= 0.5 for x in p.get("styles") or [])  # untagged level: only a strong style match


def white_void(p):
    """CGI white void / cut-out on a blank background: most of the picture is near-white and colourless."""
    sh = 0.0
    for c in p.get("palette") or []:
        if c.get("hex"):
            L, a, b = lab(c["hex"])
            if L >= 82 and math.hypot(a, b) <= 12:
                sh += c.get("share") or 0
    return sh >= 0.42


def caption_room_ok(p, room):
    """The caption must not name a different room than the row (a dining photo tagged kitchen is skipped)."""
    said = {r for r, rx in ROOM_WORDS if rx.search(f"{p.get('title') or ''} {' '.join(p.get('tags') or [])}")}
    allowed = {room} | ({"Master bedroom"} if room == "Kids room" else set())
    return not said or bool(said & allowed)


def regional_ok(p, board_text):
    """A strongly regional picture (tatami, Moroccan, farmhouse…) only joins a board that names that look itself."""
    return all(w.lower()[:5] in board_text for w in REGIONAL.findall(pic_text(p)))


NOT_BALCONY = re.compile(r"\b(pool|poolside|villa|resort|lawn|backyard|yard|exterior|facade|fa\u00e7ade|driveway|courtyard|estate)\b", re.I)


NOT_APARTMENT = re.compile(r"\b(villa|mansion|cottage|cabin|lodge|farmhouse|(?<!real )estate|beach|seaside|ocean|lake|mountain|countryside|garden|lawn|patio|restaurant|banquet|chalet|resort)s?\b", re.I)
SAME_SHOOT_PAL = 0.09
MOTIF = re.compile(r"\bteepee\b", re.I)  # V2.5: one AI concept (teepee kids room) at most once per poster


WESTERN_LOFT = re.compile(r"\b(loft(?![- ]?beds?)|exposed brick|brick walls?|factory windows?|soho|tribeca|new york|nyc|brooklyn|manhattan|fire escapes?|radiators?|panel heaters?|wall heaters?|chimney breasts?|wood[- ]?burning stoves?|flues?|stove ?pipes?|schuko|european sockets?|hotel (?:rooms?|bathrooms?|suites?|towels?|toiletr(?:y|ies))|toiletry trays?|amenity trays?|office (?:corridors?|spaces?)|brick terraces?|terraced (?:houses?|homes?|streets?)|row houses?|log burners?)\b", re.I)  # V2.5 lofts; BC1 cold-climate heating is not an Indian apartment


def apartment_ok(p):
    """V2.7 apartment truth (every row): VV homes are Indian apartments — no villas, lodges, gardens/lawns, sea/hill views, restaurants. AI photos are prompted as apartments."""
    return is_ai(p) or not (NOT_APARTMENT.search(pic_text(p)) or WESTERN_LOFT.search(pic_text(p)))


def hexes(p):
    return [x["hex"] if isinstance(x, dict) else x for x in p.get("palette") or []][:5]


def same_shoot(p, q):
    """V2.7: two photos of one room/shoot (same photographer, near-identical colours) never sit on one poster."""
    a, b = (p.get("credit") or {}).get("name"), (q.get("credit") or {}).get("name")
    if q.get("id") in (p.get("twins") or []) or p.get("id") in (q.get("twins") or []):  # V2.5: eye-review marked near-identical scenes
        return True
    if p.get("room_class") == q.get("room_class") and MOTIF.search(p.get("vibe2_prompt") or "") and MOTIF.search(q.get("vibe2_prompt") or ""):
        return True
    return (bool(a) and a == b and not is_ai(p) and not is_ai(q) and p.get("room_class") == q.get("room_class")
            and pal_dist(hexes(q), p.get("palette")) <= SAME_SHOOT_PAL)


def fits_row(p, room):
    if room == "Balcony" and NOT_BALCONY.search(pic_text(p)):  # an apartment balcony or terrace, never a villa pool deck, resort garden or house exterior
        return False
    return not white_void(p) and not CGI.search(pic_text(p)) and p.get("angle") != "detail" and caption_room_ok(p, room) and num(p.get("room_conf"), 1) >= 0.7


def room_set(name):
    return dict(ROWS).get(name) or EXTRA.get(name) or set()


def room_board_pics(d):
    """V2.9: library pictures already used on approved MB room boards (their credited slots)."""
    return {x["picture_id"] for b in d.boards.find({"mb23_status": "approved", "hidden": {"$ne": True}}, {"_id": 0, "mb23_credits": 1})
            for x in b.get("mb23_credits") or [] if x.get("picture_id")}


def note_row_reject(d, pid, now, reason=None):
    """BC1 rule: count a rejection against every waiting/approved board row that held this picture in a pulled-in slot;
    the 2nd one on the same board+room stops further pulls there (non-source row dropped, source row keeps its own first picture)."""
    for vb in d.vibe_boards.find({"status": {"$in": ["composed", "approved"]}, "rows.pictures.picture_id": pid}, {"_id": 0, "id": 1, "rows": 1, "source_code": 1}):
        own = {x.get("picture_id") for x in (d.boards.find_one({"code": vb.get("source_code")}, {"_id": 0, "mb23_credits": 1}) or {}).get("mb23_credits") or []}
        for r in vb["rows"]:
            ids = [x["picture_id"] for x in r["pictures"]]
            if pid in ids and r.get("source") and pid in own and ids.index(pid) == 0:  # BC1c (REQ-1545): the room board's own lead source picture is flawed → Needs more rooms
                d.vibe_source_flawed.update_one({"vibe_id": vb["id"], "picture_id": pid}, {"$set": {"room": r["room"], "reason": reason, "at": now}}, upsert=True)
            if pid in ids and (not r.get("source") or ids.index(pid) > 0):
                c = d.vibe_row_rejects.find_one_and_update({"vibe_id": vb["id"], "room": r["room"]}, {"$addToSet": {"pictures": pid}, "$set": {"at": now}},
                                                          upsert=True, return_document=True)
                if len(c.get("pictures") or []) >= 2:
                    d.vibe_row_drops.update_one({"vibe_id": vb["id"], "room": r["room"]}, {"$set": {"source": bool(r.get("source")), "at": now,
                                                                                                    "reason": "pulled-in picture rejected twice on this board"}}, upsert=True)


def row_pic_ok(p, rb):
    """REQ-1545 (BC1c): non-source rows take only AI photos that passed review (vibe2/vibe3/MBR) — free pictures only in the board's own source row."""
    return is_ai(p) and p.get("status") == "Approved"


def frozen_approved(d, blocked=frozenset()):
    """VIBE2: approved vibe boards stay exactly as reviewed unless a review rejects one of their pictures, or keeping them would put an
    AI-made photo over its cap (6 boards / 3 leads) — those recompose."""
    out, ai = {}, {p["id"] for p in d.pictures.find({"$or": [{"kind": "ai"}, {"ai_made": True}]}, {"_id": 0, "id": 1})}
    use, lead = Counter(), Counter()
    vbs = list(d.vibe_boards.find({"status": "approved"}, {"_id": 0, "id": 1, "rows": 1}).sort("id", 1))
    P = {p["id"]: p for p in d.pictures.find({"id": {"$in": list({p["picture_id"] for vb in vbs for r in vb["rows"] for p in r["pictures"]})}}, FIELDS)}
    rb = room_board_pics(d)
    flawed = {x["vibe_id"] for x in d.vibe_source_flawed.find({}, {"_id": 0, "vibe_id": 1})}
    own = {b["code"]: {x.get("picture_id") for x in b.get("mb23_credits") or []} | set(b.get("poster_pool") or [])
           for b in d.boards.find({"code": {"$in": [vb["id"][3:] for vb in vbs]}}, {"_id": 0, "code": 1, "mb23_credits": 1, "poster_pool": 1})}
    for vb in vbs:
        if vb["id"] in flawed:
            continue
        src = next((r for r in vb["rows"] if r.get("source")), None)
        if src and not all(p["picture_id"] in own.get(vb["id"][3:], ()) for p in src["pictures"]):  # MBR6/BC2b: room-board source row changed → recompose
            continue
        pics = [(p["picture_id"], i == 0) for r in vb["rows"] for i, p in enumerate(r["pictures"])]
        if any(not r.get("source") and not row_pic_ok(P.get(p["picture_id"]) or {"id": p["picture_id"]}, rb) for r in vb["rows"] for p in r["pictures"]):  # V2.9
            continue
        if any(("*", i) in blocked or (vb["id"], i) in blocked for i, _ in pics):
            continue
        ps = [P[i] for i, _ in pics if i in P]
        if any(not apartment_ok(p) for p in ps) or any(same_shoot(a, b) for k, a in enumerate(ps) for b in ps[k + 1:]):  # V2.7 rules recompose old boards
            continue
        if any(use[i] >= AI_CAP or (first and lead[i] >= AI_LEAD_CAP) for i, first in pics):  # V2.8c: cap applies to all pictures
            continue
        for i, first in pics:
            use[i] += 1
            lead[i] += first
        out[vb["id"]] = vb
    return out


def compose_all(d=None, codes=None, blocked=frozenset(), frozen=None):
    d = db() if d is None else d
    boards, posters, pics = load(d)
    ok_pics = {k: p for k, p in pics.items() if not gate_pic(p)}
    by_room = {}
    for p in ok_pics.values():
        by_room.setdefault(p.get("room_class"), []).append(p)
    uses, out = (Counter(), Counter()), []
    rb = room_board_pics(d)
    global DROPS, WV_OK, SRC_FLAWED
    SRC_FLAWED = {x["vibe_id"] for x in d.vibe_source_flawed.find({}, {"_id": 0, "vibe_id": 1})}
    DROPS = {(x["vibe_id"], x["room"]) for x in d.vibe_row_drops.find({}, {"_id": 0, "vibe_id": 1, "room": 1})}
    WV_OK = {x["picture_id"] for x in d.vibe_picture_reviews.find({"decision": "approved"}, {"_id": 0, "picture_id": 1})}
    for vb in (frozen or {}).values():  # frozen boards keep their pictures and count first toward the usage caps; they are not recomposed or returned
        for r in vb["rows"]:
            for i, p in enumerate(r["pictures"]):
                uses[0][p["picture_id"]] += 1
                uses[1][p["picture_id"]] += i == 0
    for b in boards:
        if (codes and b["code"] not in codes) or f"VB-{b['code']}" in (frozen or {}):
            continue
        out.append(compose(b, posters.get(b["code"]) or {}, pics, ok_pics, by_room, uses, blocked, rb))
    return out


def credit_of(p):
    return {"picture_id": p["id"], "asset_id": p["asset_id"], "source": p.get("source"), "credit": p.get("credit"), "licence": p.get("licence"), "landing_url": p.get("landing_url"),
            "room_class": p.get("room_class"), "style": p.get("style"), "status": p.get("status"), "focal": p.get("focal"), "w": (p.get("stored") or {}).get("w"), "h": (p.get("stored") or {}).get("h")}


def compose(b, poster, pics, ok_pics, by_room, uses, blocked=frozenset(), rb=None):
    palette = [x.get("hex") for x in (b.get("mb23_palette") or b.get("roles") or []) if x.get("hex")][:5] or (poster.get("colours") or [])[:5]
    own_ids = [x["picture_id"] for x in b.get("mb23_credits") or [] if x.get("picture_id")] + [x for x in b.get("poster_pool") or [] if isinstance(x, str)]
    own = [pics[i] for i in dict.fromkeys(own_ids) if i in pics]
    sc = Counter(p.get("style") for p in own if p.get("style"))
    styles = set(sc)  # the board's own pictures' styles
    src_room = HERO_ROOM.get(b.get("hero_room"), b.get("hero_room") or "Living")
    used, hashes, rows, missing, why, taken = set(), [], [], [], {}, []

    def take(p):
        used.add(p["id"])
        hashes.append(p.get("phash"))
        taken.append(p)

    vid = f"VB-{b['code']}"

    def fresh(p):  # VB2 rejects: a picture rejected on this vibe board ("VB-…") or everywhere ("*") is never picked again
        return p["id"] not in used and (vid, p["id"]) not in blocked and ("*", p["id"]) not in blocked and all(ham(p.get("phash"), h) > NEAR for h in hashes if h) \
            and apartment_ok(p) and not any(same_shoot(p, q) for q in taken)

    src = [] if vid in SRC_FLAWED else sorted([p for p in own if p["id"] in ok_pics and p.get("room_class") in room_set(src_room)], key=lambda p: pal_dist(palette, p.get("palette")))
    src_pick = []
    for p in src:
        if len(src_pick) < (1 if (vid, src_room) in DROPS else 2) and fresh(p) and uses[0][p["id"]] < caps(p)[0] and (src_pick or uses[1][p["id"]] < caps(p)[1]):  # V2.8c cap covers source rows too
            take(p)
            src_pick.append(p)
    if src_pick:
        rows.append({"room": src_room, "source": True, "pictures": [credit_of(p) for p in src_pick]})
    else:
        why[src_room] = "the board's own pictures of this room did not pass the gate"
    level, fams, sname = b.get("level"), board_fams(b), (b.get("name") or "")
    btxt = " ".join(str(x) for x in (b.get("name"), b.get("subtitle"), b.get("story"), *(b.get("mood_words") or []), *(b.get("materials") or []))).lower()
    for room, classes in ROWS:
        if room == src_room or (vid, room) in DROPS:  # BC1: a row whose pulled-in pictures failed twice on this board is dropped
            continue
        cand = [p for c in classes for p in by_room.get(c, ()) if (rb is None or row_pic_ok(p, rb)) and p.get("style") in styles and fresh(p) and uses[0][p["id"]] < caps(p)[0]
                and level_ok(p, level, styles) and fits_row(p, room) and regional_ok(p, btxt) and coherence(p, fams, sname) >= MIN_COHERENCE
                and (pal_dist(palette, p.get("palette")) <= MAX_PAL or (is_ai(p) and p.get("vibe2_board") == b["code"]))  # BC1c: an AI photo prompted from this board's exact palette fits it
                and (room != "Balcony" or is_ai(p) or p["id"] in WV_OK)]  # BC1: free balconies only when already window-view approved
        cand.sort(key=lambda p: (-0.05 if room == "Balcony" and is_ai(p) else 0) - 0.08 * min(coherence(p, fams, sname), 4) + pal_dist(palette, p.get("palette")) + 0.03 * uses[0][p["id"]] + (0.03 if p.get("status") != "Approved" else 0) - (0.02 if level in (p.get("level_fit") or []) else 0))
        pick = []
        for p in cand:
            if len(pick) < 2 and fresh(p) and (pick or uses[1][p["id"]] < caps(p)[1]):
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
    if vid in SRC_FLAWED:  # BC1c (REQ-1545): its own source picture failed review — no source row, listed in vibe2/source_flawed.json
        why[src_room] = "source picture flawed"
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
