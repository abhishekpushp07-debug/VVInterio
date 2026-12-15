"""Cycle 8C: richer room pages + one editorial page per distinct editorial board (Minimal / Modern / Luxe) for Selection PDF v2."""
import io

from PIL import Image

from selreview import esc

MAROON, GOLD, ANTIQUE = "#4A1420", "#C8A66A", "#B08D57"
LEVEL = {"minimal": "Minimal", "modern": "Modern", "royal": "Luxe"}


async def asset_jpeg(asset_id, variant="print", cap=1400):
    from media import _serve
    try:
        data, _ = await _serve(asset_id, variant)
    except Exception:  # noqa: BLE001
        if variant == "large":
            return None
        return await asset_jpeg(asset_id, "large", cap)
    im = Image.open(io.BytesIO(data)).convert("RGB")
    im.thumbnail((cap, cap), Image.LANCZOS)
    out = io.BytesIO()
    im.save(out, "JPEG", quality=84)
    return out.getvalue(), im.size


async def add(images, name, asset_id, variant="print"):
    got = asset_id and await asset_jpeg(asset_id, variant)
    if not got:
        return None
    images[name] = got[0]
    return name, got[1][0]


def img(ref, w, style=""):
    """Never upscale: display width ≤ 0.75 × pixel width."""
    if not ref:
        return ""
    name, px = ref
    return f'<img src="{name}" width="{int(min(w, px * 0.75))}" style="{style}"/>'


async def prepare(s, theme_doc, ed_docs, images):
    """Loads approved editorial images (print variant) + every item photo for the room pages."""
    from moods import swatches_for
    ed = {}
    for b in ed_docs:
        ok = {i["slot"]: i for i in b.get("images", []) if i["status"] == "ready" and i.get("approved") is True}
        refs = {}
        for slot, i in ok.items():
            refs[slot] = await add(images, f"ed_{b['code']}_{slot}.jpg", i["asset_id"])
        ed[b["code"]] = {"doc": b, "img": refs, "rooms": [r for r in s["rooms"] if (r["board"] or {}).get("code") == b["code"]]}
    tiles_cache = {}
    for ri, r in enumerate(s["rooms"]):
        code = (r["board"] or {}).get("code")
        e = ed.get(code)
        own = code and code != (theme_doc or {}).get("code")
        r["_hero"] = matching_image(e, r["room"]) or (e and own and e["img"].get("hero"))
        if code not in tiles_cache:
            if e:
                tiles_cache[code] = [(e["img"].get(f"tile{k}"), (e["doc"]["materials"] + [""] * 3)[k - 1]) for k in (1, 2, 3)]
            else:
                from core import db
                bd = code and await db.boards.find_one({"code": code}, {"_id": 0})
                tiles_cache[code] = [(await add(images, f"sw_{code}_{k}.jpg", sw.get("asset_id"), "large"), sw.get("name", "")) for k, sw in enumerate(await swatches_for(bd) if bd else [])][:3]
        r["_tiles"] = tiles_cache[code]
        r["_cards"] = []
        for ci, c in enumerate(r.get("cards") or []):
            ref = None if c.get("retained") else await add(images, f"c{ri}_{ci}.jpg", c.get("asset"), "large")
            r["_cards"].append({**c, "ref": ref})
        if not r["_hero"] and r["_cards"]:
            r["_hero"] = next((c["ref"] for c in r["_cards"] if c["ref"]), None)
        if not r["_hero"] and e:
            r["_hero"] = e["img"].get("hero")
    return ed


TYPES = ("bedroom", "living", "dining", "kitchen", "study", "bath", "washroom", "puja", "pooja", "balcony", "kids", "foyer", "utility")


def room_type(name):
    n = (name or "").lower()
    t = next((k for k in TYPES if k in n), None)
    return {"washroom": "bath", "pooja": "puja"}.get(t, t)


def matching_image(e, room):
    t = room_type(room)
    if not (e and t):
        return None
    for i in e["doc"].get("images", []):
        if i.get("kind") == "room" and room_type(i.get("caption")) == t and e["img"].get(i["slot"]):
            return e["img"][i["slot"]]
    return None


def card_grid(cards, w=104):
    cells = []
    for c in cards:
        if c.get("ref"):
            pic = img(c["ref"], w)
        else:
            pic = f'<div style="background-color:#EFE7DA;padding:30pt 6pt;text-align:center"><span class="small" style="color:{MAROON}">{esc(c["title"])}</span></div>'
        tag = "Yours (retained)" if c.get("retained") else esc(c.get("category") or "")
        rem = f'<br/><i>{esc(c["remarks"])}</i>' if c.get("remarks") else ""
        cells.append(f'<td style="width:25%;border:none;padding:3pt;vertical-align:top">{pic}<p class="small" style="margin:2pt 0 0 0"><b>{esc(c["title"])}</b><br/><span class="muted">{tag}</span>{rem}</p></td>')
    rows = ["".join(cells[i:i + 4]) + '<td style="border:none"></td>' * (4 - len(cells[i:i + 4])) for i in range(0, len(cells), 4)]
    return "".join(f"<table><tr>{r}</tr></table>" for r in rows)


def room_block(r, b, own, strip, accent, compact=False):
    tiles = [(t, n) for t, n in r["_tiles"] if t]
    hw, tw = (170, 46) if compact else (300, 70)
    col = "".join(f'<p style="margin:0 0 3pt 0">{img(t, tw)} <span class="small">{esc(n)}</span></p>' for t, n in tiles)
    row = (f'<table><tr><td style="border:none;padding:0;width:{hw + 6}pt;vertical-align:top">{img(r["_hero"], hw)}</td><td style="border:none;padding:0 0 0 8pt;vertical-align:top">{col}</td></tr></table>'
           if r.get("_hero") else f'<p>{" ".join(img(t, 90) for t, _ in tiles)}</p>')
    label = f'Room board · {esc(r["board_state"] or "")}' if own else "Whole-flat board"
    return (f'<p class="small" style="margin:0 0 4pt 0"><span style="background-color:{accent(b)}">&#160;&#160;&#160;</span> <b>{esc(b.get("name"))}</b> &#160;'
            f'<span class="muted">{label}</span></p>{strip(b["roles"], 8)}<p style="height:5pt"></p>{row}'
            + (f'<p class="small muted" style="margin:1pt 0 0 0">Materials: {" · ".join(esc(n) for _, n in tiles)}</p>' if tiles and not r.get("_hero") else "")
            + (f'<p style="margin:5pt 0 0 0"><span class="eyebrow">MOOD WORDS</span> &#160; <i style="font-family:Serif;font-size:13pt;color:{MAROON}">{esc(r["mood_words"])}</i></p>' if r["mood_words"] else "")
            + (f'<p class="small" style="margin:3pt 0 0 0"><b>Yours (retained):</b> {esc(r["retained"])}</p>' if r.get("retained") else "")
            + f'<p style="height:6pt"></p>{grouped(r, 90 if compact else 104)}')


def grouped(r, w):
    """PRES3 REQ-844: Furniture · Storage · Finishing touches · Custom items (older snapshots have no groups: one grid, so frozen PDFs stay identical)."""
    cards = r["_cards"]
    if not any(c.get("group") for c in cards):
        return card_grid(cards, w)
    out = "".join(f'<p class="eyebrow" style="margin:6pt 0 2pt 0">{esc(g.upper())} · {n}</p>{card_grid(sub, w)}'
                  for g in ("Furniture", "Storage", "Finishing touches", "Custom items") for sub in [[c for c in cards if c.get("group") == g]] for n in [len(sub)] if sub)
    if r.get("not_taking"):
        out += f'<p class="small muted" style="margin:4pt 0 0 0"><b>Not taking:</b> {" · ".join(esc(x) for x in r["not_taking"])}</p>'
    return out


def short(r):
    return len(r.get("_cards") or []) <= 2


# ---------- editorial pages ----------
def lst(title, items):
    return f'<p class="eyebrow" style="margin:6pt 0 1pt 0">{title}</p><p class="small" style="margin:0">{" · ".join(esc(x) for x in items)}</p>'


def rooms_using(e):
    rs = e["rooms"]
    if not rs:
        return '<p class="small muted">Theme board for the whole selection.</p>'
    plain = [r for r in rs if not r["mood_words"]]
    rs = [r for r in rs if r["mood_words"]]
    mw = lambda r: f' &#160;·&#160; <i style="font-family:Serif;font-size:12pt;color:{MAROON}">{esc(r["mood_words"])}</i>' if r["mood_words"] else ""  # noqa: E731
    return "".join(f'<p style="margin:2pt 0"><b>{esc(r["room"])}</b>{mw(r)}</p>' for r in rs) + (f'<p style="margin:2pt 0">{" · ".join(esc(r["room"]) for r in plain)}</p>' if plain else "")


def chips(b, size=22):
    return "<table><tr>" + "".join(f'<td style="border:none;padding:1pt;width:{100 // len(b["roles"])}%"><div style="background-color:{r["hex"]};height:{size}pt"></div>'
                                   f'<p class="small" style="margin:1pt 0 0 0"><b>{esc(r.get("name"))}</b><br/><span class="muted">{r["hex"]}</span></p></td>' for r in b["roles"]) + "</tr></table>"


def tape(colors):
    return "<table><tr>" + "".join(f'<td style="border:none;padding:0 0 0 {pad}pt"><div style="background-color:{c};height:7pt;width:56pt"></div></td>' for c, pad in colors) + '<td style="border:none"></td></tr></table>'


def head(b, kind, upper=False, script="#8A6B52"):
    t = esc(b["name"].upper() if upper else b["name"])
    return (f'<p class="eyebrow">EDITORIAL BOARD · {kind}</p><h1 style="letter-spacing:{2 if upper else 0}pt">{t}</h1>'
            f'<p style="font-family:Serif;font-style:italic;font-size:16pt;color:{script};margin:0 0 6pt 0">{esc(b["subtitle"])}</p>')


def ed_minimal(e):
    b, i = e["doc"], e["img"]
    return (f'<div style="background-color:#F7F3EC;padding:10pt">{head(b, "MINIMAL", True)}{chips(b, 12)}<p style="height:4pt"></p>'
            f'{tape([(b["roles"][1]["hex"], 30), (b["roles"][2]["hex"], 190)])}'
            f'<div style="background-color:#FFFFFF;padding:6pt 6pt 4pt 6pt">{img(i.get("hero"), 250)} {img(i.get("flatlay"), 176)}'
            f'<p class="small muted" style="margin:3pt 0 0 0">AI concept — VV Interio</p></div><p style="height:6pt"></p>'
            f'<p>{" ".join(img(i.get(f"tile{k}"), 56) for k in (1, 2, 3, 4, 5, 6))}</p>'
            f'<p style="font-family:Serif;font-style:italic;font-size:11.5pt">{esc(b["story"])}</p>'
            f'{lst("MATERIALS & FINISHES", b["materials"])}{lst("FURNITURE DIRECTION", b["furniture"])}{lst("LIGHTING", b["lighting"])}'
            f'<p class="eyebrow" style="margin-top:8pt">ROOMS USING THIS BOARD</p>{rooms_using(e)}</div>')


def ed_modern(e):
    b, i = e["doc"], e["img"]
    return (f'{head(b, "MODERN", script="#5E5157")}{chips(b, 26)}<p style="height:6pt"></p>'
            f'<p>{img(i.get("hero"), 300)} {img(i.get("flatlay"), 172)}</p>'
            f'<p>{" ".join(img(i.get(f"tile{k}"), 64) for k in (1, 2, 3))} {img(i.get("room2"), 136)} {img(i.get("room3"), 136)}</p>'
            f'<p style="font-family:Serif;font-style:italic;font-size:11pt">{esc(b["story"])}</p>'
            f'{lst("MATERIALS & FINISHES", b["materials"])}{lst("FURNITURE DIRECTION", b["furniture"])}{lst("FEATURE WALL", [b["feature_wall"]])}'
            f'<p class="eyebrow" style="margin-top:8pt">ROOMS USING THIS BOARD</p>{rooms_using(e)}')


def sec(title):
    return f'<p style="font-family:Serif;font-size:11.5pt;letter-spacing:1.5pt;color:#5A1A28;margin:5pt 0 0 0;border-bottom:0.6pt solid {GOLD}">{title}</p>'


def ed_luxe(e):
    b, i = e["doc"], e["img"]
    cell = lambda k, m: f'<td style="border:none;padding:1.5pt;width:12%">{img(i.get(f"tile{k + 1}"), 50)}<p class="small" style="margin:0">{esc(m)}</p></td>'  # noqa: E731
    mats = "".join(cell(k, m) for k, m in enumerate(b["materials"][:8])) + '<td style="border:none"></td>' * (8 - len(b["materials"][:8]))
    return (f'<div style="border:0.8pt solid {GOLD};padding:10pt">{head(b, "LUXE", True, "#7A5A2E")}'
            f'<p>{img(i.get("hero"), 250)} {img(i.get("room2"), 176)}</p>{sec("COLOUR PALETTE")}{chips(b, 10)}'
            f'{sec("MATERIALS &amp; FINISHES")}<table><tr>{mats}</tr></table>'
            f'{sec("FURNITURE DIRECTION · LIGHTING")}<p>{img(i.get("furn1"), 78)} {img(i.get("furn2"), 78)} {img(i.get("light1"), 64)}</p>'
            f'<p class="small" style="margin:0">{" · ".join(esc(x) for x in b["furniture"] + b["lighting"])}</p>'
            f'{sec("FEATURE WALL · DECOR")}<p class="small" style="margin:0">{esc(b["feature_wall"])}. Decor: {" · ".join(esc(x) for x in b["decor"])}</p>'
            f'<p class="eyebrow" style="margin-top:8pt">ROOMS USING THIS BOARD</p>{rooms_using(e)}</div>')


def editorial_pages(s, theme):
    out = []
    for e in (s.get("_editorial") or {}).values():
        b = e["doc"]
        out.append({"royal": ed_luxe, "modern": ed_modern}.get(b.get("level"), ed_minimal)(e))
    return out
