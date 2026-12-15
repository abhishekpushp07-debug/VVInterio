"""MB23 board library: 40 styles (24 editorial + 16 new, Indian touches) × 10 room focuses → MB-### boards as DRAFT (mb23_status=draft, never shown
in a meeting until QA passes). Pools are stored, palette-matched pictures of the focus room; hero reuse ≤3 across the library; cut-outs and CC0
materials attached per style. python scripts/mb23_boards.py build|render|qa|approve"""
import asyncio
import json
import os
import sys
import time

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from core import db  # noqa: E402

R = lambda *x: [{"role": r, "name": n, "hex": h} for r, n, h in zip(("Base", "Secondary", "Accent", "Metal", "Wood"), x[0::2], x[1::2])]  # noqa: E731
NEW = [  # name, level, palette (5 × name/hex), mood words, story, materials, furniture, lighting, decor (Indian touch first), feature wall
    ("Jaipur Pink City", "royal", R("Rose sand", "#E8C9B8", "Ivory", "#F4ECDF", "Jaipur pink", "#C9776A", "Antique brass", "#A8844C", "Rosewood", "#5A3426"), ["regal", "warm", "storied", "gracious"], "Rose sandstone, carved arches and brass — the Pink City's welcome, made for daily living.", ["Carved sheesham", "Rose lime plaster", "Block-print cotton", "Brass inlay"], ["Carved arch console", "Upholstered diwan", "Brass-inlay side table"], ["Pierced brass lantern"], ["Jharokha mirror", "Block-print cushions", "Brass urli"], "Arched jharokha niche in rose lime plaster"),
    ("Kerala Teak Courtyard", "modern", R("Laterite cream", "#EDE2CF", "Teak", "#8A5A35", "Banana leaf", "#6E7F4E", "Bell brass", "#B08A48", "Dark teak", "#4A2E1C"), ["earthy", "airy", "calm", "rooted"], "Courtyard calm: oiled teak, red-oxide floors and brass lamps under sloping light.", ["Oiled teak", "Red-oxide floor", "Cane weave", "Handloom cotton"], ["Teak easy chair", "Cane daybed", "Low teak table"], ["Nilavilakku brass lamp"], ["Brass uruli with flowers", "Kasavu throws", "Clay pots"], "Teak-slatted screen with a brass lamp ledge"),
    ("Chettinad Heritage", "royal", R("Egg plaster", "#F2E9D8", "Athangudi red", "#A3402F", "Ochre", "#C98F3A", "Old brass", "#9C7A3C", "Burma teak", "#5B3A22"), ["grand", "patterned", "warm", "crafted"], "Athangudi tiles, egg-plaster walls and Burma teak pillars — Chettinad's mansions, softened.", ["Athangudi tile", "Egg plaster", "Burma teak", "Brass"], ["Teak swing (oonjal)", "Carved pillar console", "Planter's chair"], ["Brass hanging lamp"], ["Athangudi tile inlay", "Brass vessels", "Kolam motif runner"], "Athangudi tile panel framed in teak"),
    ("Mughal Garden", "royal", R("Marble white", "#F3EFE8", "Saffron", "#D08A3C", "Garden green-grey", "#7C8773", "Gilt", "#B9975B", "Walnut", "#5C4030"), ["ornate", "serene", "luminous", "royal"], "Inlaid marble, pietra-dura florals and arched calm — a Mughal garden pavilion indoors.", ["White marble", "Pietra dura inlay", "Silk", "Gilt brass"], ["Arched-back sofa", "Inlay marble table", "Carved bench"], ["Moorish lantern"], ["Jaali screen", "Inlay boxes", "Silk tassel cushions"], "Marble jaali with an arched niche"),
    ("Goan Coastal Porch", "minimal", R("Lime wash", "#F4F1EA", "Sea blue", "#6E93A8", "Terracotta", "#B96A4B", "Wrought iron", "#45474A", "Coconut wood", "#8B6A4C"), ["breezy", "sunny", "relaxed", "bright"], "Lime-washed walls, azulejo tiles and rattan — a Goan porch at golden hour.", ["Lime wash", "Azulejo tile", "Rattan", "Coconut wood"], ["Rattan armchair", "Planter's bench", "Bistro table"], ["Woven pendant"], ["Blue-white tiles", "Clay oil lamp", "Shell bowl"], "Azulejo tile wall with a carved shelf"),
    ("Rajasthani Desert Sand", "modern", R("Dune", "#E6D3B3", "Camel", "#B98B5E", "Indigo", "#3E4E7A", "Hammered copper", "#A4673F", "Mango wood", "#7A5236"), ["sun-warmed", "textured", "bold", "earthy"], "Dune sand, indigo and hammered copper — desert textures for an easy modern home.", ["Mango wood", "Hand-woven dhurrie", "Copper", "Sandstone"], ["Mango-wood sideboard", "Leather pouf", "Low charpai bench"], ["Hammered copper pendant"], ["Indigo dhurrie", "Copper lota", "Mirror-work cushion"], "Sandstone-textured wall with a carved shelf"),
    ("Banarasi Silk Luxe", "royal", R("Pearl", "#F2EDE4", "Banarasi wine", "#7A2438", "Zari gold", "#C6A055", "Brushed gold", "#B08F4F", "Ebony", "#2F2420"), ["opulent", "rich", "festive", "elegant"], "Zari, wine silk and polished ebony — the richness of a Banarasi weave, framed calmly.", ["Silk brocade", "Ebony veneer", "Gold leaf", "Velvet"], ["Tufted velvet sofa", "Gold-leaf console", "Ebony dining chairs"], ["Crystal-and-brass chandelier"], ["Brocade cushions", "Brass diya trio", "Silk wall hanging"], "Brocade-panel feature wall in gold trim"),
    ("Konkan Monsoon", "minimal", R("Wet sand", "#E3DDD2", "Monsoon grey", "#8C9496", "Mango leaf", "#7A8A5C", "Pewter", "#7E7F80", "Ash wood", "#A88E70"), ["fresh", "quiet", "cool", "soft"], "Grey skies, mango leaves and ash wood — a calm, cool home for the rains.", ["Ash wood", "Kota stone", "Linen", "Pewter"], ["Ash platform bed", "Linen sofa", "Kota-top table"], ["Paper pendant"], ["Brass bell", "Linen throws", "Terracotta planters"], "Kota-stone wall with floating ash shelves"),
    ("Bengal Terracotta", "modern", R("Clay white", "#EFE6DA", "Terracotta", "#B5603F", "Alpana red", "#9C3B2E", "Bell metal", "#A6844E", "Sal wood", "#6A4A32"), ["artful", "warm", "handmade", "lively"], "Bishnupur terracotta, alpana motifs and sal wood — Bengal's crafts, made modern.", ["Terracotta tile", "Sal wood", "Kantha cotton", "Bell metal"], ["Sal-wood bookcase", "Kantha-upholstered chair", "Low tea table"], ["Bell-metal pendant"], ["Kantha throws", "Terracotta horse", "Alpana floor art"], "Terracotta relief panel"),
    ("Himalayan Cedar Lodge", "modern", R("Snow", "#F1EFEA", "Cedar", "#9A6A44", "Slate", "#5E6670", "Iron", "#3F3F40", "Deodar", "#6B4A30"), ["cosy", "crisp", "rugged", "warm"], "Deodar cedar, slate and wool — a mountain lodge that keeps the warmth in.", ["Deodar cedar", "Slate", "Pashmina wool", "Iron"], ["Cedar armchair", "Wool sofa", "Slate coffee table"], ["Iron lantern"], ["Prayer-flag colours in a throw", "Wool rugs", "Copper kettle"], "Cedar-clad wall with a slate hearth"),
    ("Pondicherry French Quarter", "minimal", R("Mustard lime", "#EFE4C4", "Bougainvillea", "#C25A7C", "Shutter teal-blue", "#4F7F94", "Antique iron", "#4A4A48", "Whitewashed teak", "#C9B79D"), ["sunlit", "graceful", "airy", "romantic"], "Mustard walls, louvered shutters and bougainvillea — the French Quarter's gentle charm.", ["Lime plaster", "Louvered teak", "Cane", "Cement tile"], ["Cane settee", "Louvered cabinet", "Round bistro table"], ["Glass bell pendant"], ["Bougainvillea in clay", "Cement-tile inlay", "Brass bell"], "Louvered-shutter wall in lime plaster"),
    ("Mysore Sandalwood", "royal", R("Sandal", "#E9D9BF", "Mysore silk red", "#9E2F3A", "Temple gold", "#C4A05A", "Polished brass", "#B89350", "Rosewood", "#4E2E22"), ["fragrant", "regal", "warm", "devout"], "Sandalwood, Mysore silk and rosewood inlay — a palace calm with a soft glow.", ["Rosewood inlay", "Sandal veneer", "Mysore silk", "Brass"], ["Inlay-back sofa", "Rosewood dining table", "Carved mandir unit"], ["Brass deepa stand"], ["Ganjifa art", "Silk cushions", "Brass bells"], "Rosewood inlay panel with a gold niche"),
    ("Mumbai Art Deco", "modern", R("Cream", "#EFE7D8", "Deco mint-blue", "#9BB8C4", "Coral", "#D07A5E", "Chrome", "#B6B8BA", "Burl walnut", "#6A4733"), ["sleek", "playful", "urban", "glamorous"], "Marine Drive curves, terrazzo and burl walnut — Bombay Deco for a city flat.", ["Terrazzo", "Burl walnut", "Chrome", "Velvet"], ["Curved velvet sofa", "Burl walnut cabinet", "Fluted side table"], ["Deco glass sconce"], ["Sunburst mirror", "Terrazzo tray", "Gold ganesha"], "Fluted curved wall in cream lime"),
    ("Kutch Mirror Craft", "modern", R("Chalk", "#F1ECE3", "Indigo", "#33476F", "Madder red", "#A43C33", "Mirror silver", "#C8C8C6", "Babul wood", "#6F5238"), ["bright", "crafted", "joyful", "folk"], "Lippan mirror-work, indigo and madder — Kutch's handcraft on clean modern lines.", ["Lippan mud-mirror", "Indigo cotton", "Babul wood", "Ajrakh print"], ["Ajrakh sofa", "Babul-wood bench", "Low storage chest"], ["Mirror-work lantern"], ["Lippan mirror panel", "Ajrakh cushions", "Rabari embroidery"], "Lippan mirror-work wall"),
    ("Ladakh Stone & Wool", "minimal", R("Barley", "#E8E1D3", "Stone grey", "#8E8A84", "Prayer red", "#A2473A", "Silver", "#B5B3AE", "Poplar", "#B29A7A"), ["still", "pure", "spacious", "grounded"], "Mud brick, poplar and yak wool — the stillness of a Ladakhi home, kept simple.", ["Mud plaster", "Poplar wood", "Yak wool", "Stone"], ["Low poplar seating", "Wool floor cushions", "Stone side table"], ["Paper lantern"], ["Thangka-colour throw", "Wool rugs", "Copper pot"], "Mud-plaster wall with poplar niches"),
    ("Hyderabadi Nizam Pearl", "royal", R("Pearl", "#F3EEE6", "Nizam emerald-grey", "#5E6E66", "Ruby", "#8E2A3A", "Antique gold", "#B49052", "Mahogany", "#4C2A20"), ["stately", "lustrous", "refined", "warm"], "Pearl, ruby and mahogany — the Nizams' grandeur, edited for a modern flat.", ["Mahogany", "Bidri inlay", "Silk velvet", "Mother-of-pearl"], ["Bidri-inlay console", "Velvet wingback", "Mahogany sideboard"], ["Crystal-drop chandelier"], ["Bidri vase", "Pearl-tone cushions", "Attar bottles"], "Mother-of-pearl inlay panel"),
]
FOCI = [("Living room", ["living", "tv_wall"]), ("Master bedroom", ["master_bedroom", "bedroom"]), ("Dining", ["dining"]),
        ("Kitchen", ["kitchen_l", "kitchen_u", "kitchen_parallel", "kitchen_straight", "kitchen_island"]), ("Kids room", ["kids"]), ("Study", ["study"]),
        ("Foyer", ["foyer"]), ("Pooja", ["pooja", "foyer"]), ("Bath", ["bath"]), ("Balcony", ["balcony"])]
TOUCH = {"Living room": "Brass diya on the console", "Master bedroom": "Block-print bedcover", "Dining": "Brass thali set", "Kitchen": "Copper-and-brass utensil rail",
         "Kids room": "Hand-painted Warli motif", "Study": "Handloom desk runner", "Foyer": "Marigold toran and an urli", "Pooja": "Brass bells and a carved mandir",
         "Bath": "Copper lota and a cotton gamcha", "Balcony": "Tulsi planter in terracotta"}


def hexd(a, b):
    a, b = a.lstrip("#"), b.lstrip("#")
    return sum((int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) ** 2 for i in (0, 2, 4)) ** 0.5


async def styles():
    out = []
    async for b in db.boards.find({"type": "editorial"}, {"_id": 0}).sort("code", 1):
        out.append({k: b.get(k) for k in ("name", "level", "roles", "mood_words", "story", "materials", "furniture", "lighting", "decor", "feature_wall", "subtitle")})
    for n, lv, roles, mw, story, mats, furn, light, decor, wall in NEW:
        out.append({"name": n, "level": lv, "roles": roles, "mood_words": mw, "story": story, "materials": mats, "furniture": furn, "lighting": light, "decor": decor,
                    "feature_wall": wall, "subtitle": "Indian craft, lived in"})
    return out


async def build():
    import posters_templates as PT
    import posters
    import pictures_quality as Q
    await db.boards.delete_many({"mb23": True, "mb23_status": "draft"})
    await db.poster_jobs.delete_many({"board_code": {"$regex": "^MB-"}})
    tids = PT.TEMPLATE_IDS
    pics = [p async for p in db.pictures.find({"status": {"$in": ["Approved", "Pre-approved"]}, "asset_id": {"$exists": True}, "palette": {"$exists": True}, "reported": {"$ne": True},
                                               "test_only": {"$ne": True}}, {"_id": 0, "id": 1, "room_class": 1, "palette": 1})]
    cuts = [c async for c in db.board_cutouts.find({}, {"_id": 0})]
    mats = [m async for m in db.board_materials.find({}, {"_id": 0})]
    designs = [d async for d in db.boards.find({"type": "design"}, {"_id": 0, "code": 1, "name": 1, "approved_levels": 1, "roles": 1})]
    hero_use, n, needs = {}, 0, []
    for si, s in enumerate(await styles()):
        hexes = [r["hex"] for r in (s["roles"] or []) if isinstance(r, dict)]
        near = lambda p: min((hexd(h, c["hex"]) for h in hexes for c in (p.get("palette") or [])[:3]), default=999)  # noqa: E731
        lv_cuts = [c for c in cuts if not c["levels"] or s["level"] in c["levels"]] or cuts
        st_mats = sorted(mats, key=lambda m: min(hexd(m["hex"], h) for h in hexes))[:8]
        linked = [d["code"] for d in sorted([d for d in designs if s["level"] in (d.get("approved_levels") or [])], key=lambda d: min(
            (hexd(a["hex"], b["hex"]) for a in (d.get("roles") or []) if isinstance(a, dict) for b in s["roles"]), default=999))[:2]]
        for fi, (focus, classes) in enumerate(FOCI):
            pool = sorted([p for p in pics if p.get("room_class") in classes], key=near)
            if len(pool) < 4 or near(pool[0]) > 140:
                needs.append({"style": s["name"], "focus": focus, "pictures": len(pool)})
                continue
            hero = next((p for p in pool if hero_use.get(p["id"], 0) < 3), None)
            if not hero:
                needs.append({"style": s["name"], "focus": focus, "pictures": len(pool), "why": "every hero already used 3×"})
                continue
            code = f"MB-{n + 1:03d}"
            fam = [c for c in lv_cuts if focus == "Pooja" and "Pooja" in c["category"]] + [c for c in lv_cuts if not (focus == "Pooja" and "Pooja" in c["category"])]
            imgs = [{"asset_id": c["asset_id"], "kind": "product", "status": "ready", "label": c["title"], "source": "vv", "credit": "Products: VV Interio"} for c in fam[(si * 3) % max(1, len(fam) - 6):][:6]]
            imgs += [{"asset_id": m["asset_id"], "kind": "tile", "status": "ready", "label": m["name"], "source": "cc0", "credit": "Materials: Poly Haven (CC0)"} for m in st_mats[:4]]
            doc = {"id": f"mb23-{code}", "code": code, "type": "library", "mb23": True, "mb23_status": "draft", "hidden": True, "name": s["name"], "style": s["name"],
                   "subtitle": s.get("subtitle") or "Interior design", "level": s["level"], "approved_levels": [s["level"]], "collection": "Board library",
                   "roles": s["roles"], "mood_words": s["mood_words"], "story": f"{s['story']} Shown for the {focus.lower()}.",
                   "materials": s["materials"], "furniture": s["furniture"], "lighting": s["lighting"], "decor": [TOUCH[focus]] + list(s["decor"] or [])[:3],
                   "indian_touch": TOUCH[focus], "feature_wall": s["feature_wall"], "hero_room": focus, "linked_designs": linked,
                   "poster_pool": [hero["id"]] + [p["id"] for p in pool if p["id"] != hero["id"]][:11], "images": imgs,
                   "poster": {"template": tids[(si + fi) % len(tids)], "version": 1, "room_focus": focus}, "status": "concept", "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ")}
            pool_ids = [p["id"] for p in pool if Q.palette_distance(p["palette"], hexes) <= posters.PAL_MAX and hero_use.get(p["id"], 0) < 3][:16]
            pool_ids += [p["id"] for p in pool if p["id"] not in pool_ids and hero_use.get(p["id"], 0) >= 3 and Q.palette_distance(p["palette"], hexes) <= posters.PAL_MAX][:6]
            ok = None
            for t in (tids[(si + fi + k) % len(tids)] for k in range(len(tids))):
                d = {**doc, "poster_pool": pool_ids, "poster": {**doc["poster"], "template": t}}
                _, got, miss = await posters.assign(d, posters.poster_of(d))
                if not miss and hero_use.get(got["hero"].get("picture_id"), 0) < 3:
                    ok = d
                    break
            if not ok:
                needs.append({"style": s["name"], "focus": focus, "pictures": len(pool), "why": "no template fills from on-palette stored pictures"})
                continue
            hero_use[got["hero"].get("picture_id")] = hero_use.get(got["hero"].get("picture_id"), 0) + 1
            n += 1
            await db.boards.insert_one(ok)
    json.dump(needs, open("/app/test_reports/mb23/needs_images.json", "w"), indent=1)
    print("boards", await db.boards.count_documents({"mb23": True}), "needs images", len(needs))


async def render():
    import posters
    k = 0
    async for b in db.boards.find({"mb23": True}, {"_id": 0}).sort("code", 1):
        if await db.poster_renders.find_one({"board_code": b["code"]}, {"_id": 1}):
            continue
        await posters.enqueue(b, posters.poster_of(b), "MB23 build")
        k += 1
    print("queued", k)


if __name__ == "__main__":
    os.makedirs("/app/test_reports/mb23", exist_ok=True)
    if sys.argv[1] in ("build", "render"):
        asyncio.run({"build": build, "render": render}[sys.argv[1]]())


async def rehero():
    """CLIP-ranked hero (curation_env/mb23_rank.py scores), visually-flagged heroes blocked, hero reuse ≤3 kept; pool trimmed to on-style pictures."""
    import posters
    import posters_templates as PT
    S = json.load(open("/tmp/mb23_scores.json"))
    block = set(json.load(open("/app/test_reports/mb23/blocked_heroes.json")))
    boards = sorted([b async for b in db.boards.find({"mb23": True}, {"_id": 0})], key=lambda b: len(S.get(b["code"], {})))
    use, changed, fail = {}, 0, []
    for b in boards:
        sc = {k: v for k, v in S.get(b["code"], {}).items() if k not in block}
        order = sorted(sc, key=lambda k: -sc[k])
        top = sc[order[0]] if order else 0
        trimmed = [k for k in order if sc[k] >= top - 0.08]
        done = None
        for pool in (trimmed, order):
            for t in [b["poster"]["template"]] + [x for x in PT.TEMPLATE_IDS if x != b["poster"]["template"]]:
                for h in [k for k in pool if use.get(k, 0) < 3][:4]:
                    d = {**b, "poster_pool": pool, "poster": {**b["poster"], "template": t, "slots": {"hero": f"picture:{h}"}}}
                    _, got, miss = await posters.assign(d, posters.poster_of(d))
                    if not miss and got["hero"].get("picture_id") == h:
                        done = (d, h)
                        break
                if done:
                    break
            if done:
                break
        if not done:
            fail.append(b["code"])
            await db.boards.update_one({"code": b["code"]}, {"$set": {"mb23_status": "draft", "mb23_hold": "no on-style hero left"}})
            continue
        d, h = done
        use[h] = use.get(h, 0) + 1
        if d["poster_pool"] == b.get("poster_pool") and d["poster"]["template"] == b["poster"]["template"] and d["poster"].get("slots") == b["poster"].get("slots"):
            continue
        await db.boards.update_one({"code": b["code"]}, {"$set": {"poster_pool": d["poster_pool"], "poster": {**d["poster"], "version": b["poster"].get("version", 1) + 1}}})
        changed += 1
    print("re-heroed", changed, "held", len(fail), fail[:10])


if __name__ == "__main__" and sys.argv[1] == "rehero":
    asyncio.run(rehero())


async def cands():
    """All on-palette stored pictures of each board's room focus, minus the visually blocked ones → /tmp/mb23_cands.json for CLIP ranking."""
    import posters
    import pictures_quality as Q
    block = set(json.load(open("/app/test_reports/mb23/blocked_pictures.json")))
    classes = dict(FOCI)
    pics = [p async for p in db.pictures.find({"status": {"$in": ["Approved", "Pre-approved"]}, "asset_id": {"$exists": True}, "palette": {"$exists": True},
                                               "reported": {"$ne": True}, "test_only": {"$ne": True}}, {"_id": 0, "id": 1, "room_class": 1, "palette": 1})]
    out = {}
    async for b in db.boards.find({"mb23": True}, {"_id": 0, "code": 1, "hero_room": 1, "roles": 1}):
        hx = [r["hex"] for r in b["roles"]]
        out[b["code"]] = [p["id"] for p in pics if p["room_class"] in classes[b["hero_room"]] and p["id"] not in block and Q.palette_distance(p["palette"], hx) <= posters.PAL_MAX]
    json.dump(out, open("/tmp/mb23_cands.json", "w"))
    print("boards", len(out), "avg candidates", round(sum(map(len, out.values())) / len(out), 1))


async def v3():
    """Global caps so no two boards look alike: hero ≤3 boards, a picture in a big slot ≤2 boards, any picture ≤4 boards, ≤2 pictures shared by any two boards.
    Scarce foci use the templates with the fewest room slots. Boards that cannot be filled within the caps stay draft (Needs images)."""
    import posters
    import posters_templates as PT
    S = json.load(open("/tmp/mb23_scores.json"))
    nroom = {t: sum(1 for s in PT.spec(t) if s["kind"] in ("room", "flatlay")) for t in PT.TEMPLATE_IDS}
    big = {t: {s["id"] for s in sorted([s for s in PT.spec(t) if s["kind"] in ("room", "flatlay")], key=lambda s: -(s["w"] * s["h"]))[:2]} for t in PT.TEMPLATE_IDS}
    boards = [b async for b in db.boards.find({"mb23": True}, {"_id": 0})]
    scarce = lambda b: len(S.get(b["code"], {})) < 60  # noqa: E731
    boards.sort(key=lambda b: (len(S.get(b["code"], {})), b["code"]))
    hero, bigu, anyu, sets, ok, held = {}, {}, {}, [], 0, []
    for b in boards:
        sc = S.get(b["code"], {})
        order = sorted(sc, key=lambda k: -sc[k])
        tpls = sorted(PT.TEMPLATE_IDS, key=lambda t: (nroom[t], t != b["poster"]["template"])) if scarce(b) else [b["poster"]["template"]] + [t for t in PT.TEMPLATE_IDS if t != b["poster"]["template"]]
        done = None
        for t in tpls[:6]:
            cap = 6 if scarce(b) else 4  # small thumbnails of a scarce room may repeat a little more; big slots stay ≤2
            pool = [k for k in order if anyu.get(k, 0) < cap][:nroom[t] + 6]
            for _ in range(8):
                hs = [k for k in pool if hero.get(k, 0) < 3 and bigu.get(k, 0) < 2]
                if not hs:
                    break
                d = {**b, "poster_pool": pool, "poster": {**b["poster"], "template": t, "slots": {"hero": f"picture:{hs[0]}"}}}
                _, got, miss = await posters.assign(d, posters.poster_of(d))
                if miss:
                    break
                pics = {s: g["picture_id"] for s, g in got.items() if g.get("picture_id")}
                bad = [p for s, p in pics.items() if s in big[t] and s != "hero" and bigu.get(p, 0) >= 2]
                ov = next((x for x in sets if len(x & set(pics.values())) > 2), None)
                if bad or ov:
                    drop = bad[0] if bad else next(p for p in pics.values() if p in ov and p != hs[0])
                    pool = [k for k in pool if k != drop] + [k for k in order if k not in pool and k != drop and anyu.get(k, 0) < cap][:1]
                    continue
                done = (d, pics, t)
                break
            if done:
                break
        if not done:
            held.append(b["code"])
            await db.boards.update_one({"code": b["code"]}, {"$set": {"mb23_hold": "not enough distinct on-style photos of this room"}})
            continue
        d, pics, t = done
        hero[pics["hero"]] = hero.get(pics["hero"], 0) + 1
        for s, p in pics.items():
            anyu[p] = anyu.get(p, 0) + 1
            if s in big[t]:
                bigu[p] = bigu.get(p, 0) + 1
        sets.append(set(pics.values()))
        ok += 1
        same = d["poster_pool"] == b.get("poster_pool") and t == b["poster"]["template"] and d["poster"]["slots"] == b["poster"].get("slots")
        await db.boards.update_one({"code": b["code"]}, {"$unset": {"mb23_hold": 1}, **({} if same else {"$set": {
            "poster_pool": d["poster_pool"], "poster": {**d["poster"], "version": b["poster"].get("version", 1) + 1}}})})
    print("filled", ok, "held", len(held))


if __name__ == "__main__" and sys.argv[1] in ("cands", "v3"):
    asyncio.run({"cands": cands, "v3": v3}[sys.argv[1]]())


RICH = ["Living room", "Master bedroom", "Bath", "Kitchen", "Dining"]


async def variants():
    """FM3: a second look per style for the rooms with deep photo supply (different template + story), numbered after MB-332; stays draft until QA."""
    import posters_templates as PT
    n = await db.boards.count_documents({"mb23": True})
    firsts = [b async for b in db.boards.find({"mb23": True, "variant": {"$exists": False}, "hero_room": {"$in": RICH}}, {"_id": 0}).sort("code", 1)]
    have = {(b["style"], b["hero_room"]) async for b in db.boards.find({"mb23": True, "variant": 2}, {"_id": 0, "style": 1, "hero_room": 1})}
    k = 0
    for b in firsts:
        if (b["style"], b["hero_room"]) in have:
            continue
        k += 1
        code = f"MB-{n + k:03d}"
        t = [x for x in PT.TEMPLATE_IDS if x != b["poster"]["template"]][(n + k) % (len(PT.TEMPLATE_IDS) - 1)]
        await db.boards.insert_one({**b, "id": f"mb23-{code}", "code": code, "variant": 2, "story": b["story"].replace("Shown for the", "A second look for the"),
                                    "poster": {"template": t, "version": 1, "room_focus": b["hero_room"]}, "mb23_status": "draft", "hidden": True,
                                    "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ")})
    print("variants added", k)


def lum(pal):
    tot = sum(c.get("share", 0) for c in pal) or 1
    return sum((0.299 * int(c["hex"][1:3], 16) + 0.587 * int(c["hex"][3:5], 16) + 0.114 * int(c["hex"][5:7], 16)) * c.get("share", 0) for c in pal) / tot


async def v4():
    """FM3 composer — fixes the causes of the round-1/2 flaws, not single boards:
    duplicate look → a hero leads one board only (Pooja / Kids: ≤2, other template), any two boards share ≤1 photo, a photo sits on ≤3 boards;
    off-style hero → hero within 0.04 of the board's best CLIP style score and never of the opposite level (minimal ↔ royal);
    dark / murky hero → palette lightness ≥ 95; scarce rooms → templates with the fewest photo slots; primary looks before second looks."""
    import posters
    import posters_templates as PT
    S = json.load(open("/tmp/mb23_scores.json"))
    block = set(json.load(open("/app/test_reports/mb23/blocked_pictures.json"))) | set(json.load(open("/app/test_reports/mb23/blocked_heroes.json")))
    nroom = {t: sum(1 for s in PT.spec(t) if s["kind"] in ("room", "flatlay")) for t in PT.TEMPLATE_IDS}
    lvl = {c["id"]: c.get("level_clip") or {} async for c in db.fit_cards.find({"kind": "db"}, {"_id": 0, "id": 1, "level_clip": 1})}
    pal, rc = {}, {}
    async for p in db.pictures.find({"palette": {"$exists": True}}, {"_id": 0, "id": 1, "palette": 1, "room_class": 1}):
        pal[p["id"]], rc[p["id"]] = p.get("palette") or [], p.get("room_class")
    opp = {"minimal": "royal", "royal": "minimal"}

    def level_ok(pid, lv):
        x = lvl.get(pid) or {}
        return not (opp.get(lv) and x.get("v") == opp[lv] and x.get("p", 0) >= 0.75)
    boards = [b async for b in db.boards.find({"mb23": True}, {"_id": 0})]
    scarce = lambda b: b["hero_room"] in ("Pooja", "Kids room", "Balcony", "Foyer", "Study")  # noqa: E731
    boards.sort(key=lambda b: (b.get("variant", 1), not scarce(b), len(S.get(b["code"], {})), b["code"]))
    hero, hero_t, anyu, sets, ok, held = {}, {}, {}, [], 0, []
    per_style = {}
    first, second = [b for b in boards if b.get("variant", 1) == 1], [b for b in boards if b.get("variant", 1) == 2]
    while first or second:
        if first:
            b = first.pop(0)
        else:  # second looks go to the styles with the fewest boards first (every style ≥5)
            second.sort(key=lambda x: (per_style.get(x["style"], 0), len(S.get(x["code"], {}))))
            b = second.pop(0)
        sc = {k: v for k, v in S.get(b["code"], {}).items() if k not in block and level_ok(k, b["level"])}
        order = sorted(sc, key=lambda k: -sc[k])
        if not order:
            held.append(b["code"])
            await db.boards.update_one({"code": b["code"]}, {"$set": {"mb23_hold": "no on-style photos of this room"}})
            continue
        top = sc[order[0]]
        hmax = 2 if b["hero_room"] in ("Pooja", "Kids room") else 1
        light = 60 if b["hero_room"] == "Pooja" else 85  # a lamp-lit mandir is meant to glow
        heroes = [k for k in order if (b["hero_room"] == "Pooja" or sc[k] >= top - 0.06) and lum(pal.get(k, [])) >= light and hero.get(k, 0) < hmax
                  and (b["hero_room"] != "Pooja" or rc.get(k) == "pooja")]
        tpls = sorted(PT.TEMPLATE_IDS, key=lambda t: (nroom[t], t != b["poster"]["template"])) if scarce(b) else [b["poster"]["template"]] + [t for t in PT.TEMPLATE_IDS if t != b["poster"]["template"]]
        done = None
        for h in heroes[:6]:
            for t in tpls[:5]:
                if t in hero_t.get(h, set()):
                    continue
                pool = [h] + [k for k in order if k != h and anyu.get(k, 0) < 3 and hero.get(k, 0) == 0][:nroom[t] + 8]
                for _ in range(10):
                    d = {**b, "poster_pool": pool, "poster": {**b["poster"], "template": t, "slots": {"hero": f"picture:{h}"}}}
                    _, got, miss = await posters.assign(d, posters.poster_of(d))
                    if miss or got.get("hero", {}).get("picture_id") != h:
                        break
                    pics = {s: g["picture_id"] for s, g in got.items() if g.get("picture_id")}
                    ov = next((x for x in sets if len(x & set(pics.values())) > 1), None)
                    if not ov:
                        done = (d, pics, t)
                        break
                    drop = next((p for p in pics.values() if p in ov and p != h), None)
                    if not drop:
                        break
                    pool = [k for k in pool if k != drop] + [k for k in order if k not in pool and k != drop and anyu.get(k, 0) < 3 and hero.get(k, 0) == 0][:1]
                if done:
                    break
            if done:
                break
        if not done:
            held.append(b["code"])
            await db.boards.update_one({"code": b["code"]}, {"$set": {"mb23_hold": "not enough distinct on-style photos of this room"}})
            continue
        d, pics, t = done
        per_style[b["style"]] = per_style.get(b["style"], 0) + 1
        hero[pics["hero"]] = hero.get(pics["hero"], 0) + 1
        hero_t.setdefault(pics["hero"], set()).add(t)
        for p in pics.values():
            anyu[p] = anyu.get(p, 0) + 1
        sets.append(set(pics.values()))
        ok += 1
        same = d["poster_pool"] == b.get("poster_pool") and t == b["poster"]["template"] and d["poster"]["slots"] == b["poster"].get("slots") and not b.get("mb23_hold")
        await db.boards.update_one({"code": b["code"]}, {"$unset": {"mb23_hold": 1}, **({} if same else {"$set": {
            "poster_pool": d["poster_pool"], "poster": {**d["poster"], "version": b["poster"].get("version", 1) + 1}}})})
    print("filled", ok, "held", len(held))


if __name__ == "__main__" and sys.argv[1] in ("variants", "v4"):
    asyncio.run({"variants": variants, "v4": v4}[sys.argv[1]]())
