import os
import hashlib
import io
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

import pymupdf
import qrcode
from fastapi import APIRouter, Depends, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from PIL import Image

from core import AppError, db, now_iso, public_origin
from designs import label_of
from families import display_name, front, ist, log
from media import _serve
from moods import rooms_view
from selection import context, customise_view, favourites_of, indesign_view, write
from selprice import LABEL, engine, public_view, rupees
from storage import get_object, put_object

router = APIRouter(prefix="/api", tags=["Review, remarks & Selection PDF (cycle 7)"])
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
NEXT = "Next step: book site measurement"
DISCLAIMER = ("Indicative price range for design selection only, GST extra. Final quotation follows the site measurement and may change with "
              "actual dimensions, site conditions and material availability. Images show the design direction; finishes may vary slightly.")
SHARE_EXPIRED = "This selection link has expired — ask the studio for a new one"


async def snapshot(c, user):
    sel, f = c["sel"], c["f"]
    cz = await customise_view(c, public=True)
    v = await indesign_view(c, sel["chosen"]["theme"], public=True, show_prices=False)
    st = next((s for s in v["styles"] if s["style_id"] == sel["chosen"]["style_id"]), None) or {}
    boards = {r["room_id"]: r for r in (await rooms_view(c))["rooms"]}
    favs = await favourites_of(f["id"], c["u"]["id"], public=True)
    e = public_view(await engine(c))
    import meetings
    plan = ((await meetings.plans_for(f["id"], c["u"]["id"])) or {}).get("plan2d")
    fl = c["flat"]
    rooms = []
    for r in cz["rooms"]:
        b = boards.get(r["room_id"]) or {}
        pics = [x for x in dict.fromkeys((l["item"] or {}).get("hero_asset") for l in r["lines"] if not l["retained"] and not l.get("off")) if x][:2]
        rows = ([{"key": l["key"], "title": r["retained"] if l["retained"] else (l["item"] or {}).get("title"), "category": l.get("slot"), "group": l["group"],
                  "asset": None if l["retained"] else (l["item"] or {}).get("hero_asset"), "retained": bool(l["retained"]), "off": l["off"]} for l in r["lines"]]
                + [{"key": x["id"], "title": x["item"]["title"], "category": f"Added · {x['item'].get('family_name')}" if x.get("source") == "add" else "Extra", "group": x["group"],
                    "asset": x["item"].get("hero_asset"), "retained": False, "off": x["off"]} for x in r["extras"] if x.get("item")]
                + [{"key": t["key"], "title": t["item"]["title"], "category": t["group"], "group": "Finishing touches", "asset": t["item"].get("hero_asset"), "retained": False, "off": t["off"]}
                   for t in r.get("touches", [])]
                + [{"key": x["id"], "title": x["name"], "category": "Custom item", "group": "Custom items", "asset": x.get("asset_id"), "remarks": x.get("remarks"), "retained": False,
                    "custom": True, "off": x["off"]} for x in r.get("custom", [])])
        rows = [x for x in rows if x["title"]]
        cards = [{k: v for k, v in x.items() if k not in ("key", "off")} for x in rows if not x["off"]]  # PRES3 REQ-838/845: switched-off items stay out of the new PDF
        groups = [{"group": g, "items": [x for x in rows if x["group"] == g]} for g in ("Furniture", "Storage", "Finishing touches", "Custom items")]
        rooms.append({"room": r["name"], "size": f"{r['L']} × {r['W']} ft", "retained": r["retained"], "cards": cards,
                      "groups": [g for g in groups if g["items"]], "not_taking": [x["title"] for x in rows if x["off"]],
                      "items": [(f"Yours (retained): {x['title']}" if x["retained"] else x["title"] if x["group"] != "Custom items" else f"Custom: {x['title']}") for x in rows if not x["off"]],
                      "pictures": pics, "board": b.get("board") and {k: b["board"].get(k) for k in ("code", "name", "roles", "material_direction", "collection")}, "board_state": b.get("state"), "board_from": b.get("inherits"),
                      "mood_words": b.get("mood_words", ""), "palette": (sel.get("palettes") or {}).get(r["room_id"]), "room_id": r["room_id"]})
    cats = {k: [{"title": x["title"], "room": x["room"], "final": x["final"]} for x in rows] for k, rows in favs["by_category"].items()}
    return {"family": display_name(f["family"]["name"]), "family_ref": f["ref"], "consultant": user["name"], "city": f["family"].get("city") or "",
            "flat": {"project": (fl.get("project") or {}).get("name"), "label": fl["label"], "flat_type": (fl.get("flat_type") or {}).get("name"),
                     "bhk": (fl.get("flat_type") or {}).get("bhk"), "carpet": (fl.get("flat_type") or {}).get("carpet_sqft")},
            "style": {"name": st.get("name"), "label": label_of(st), "category": LABEL.get(sel["chosen"]["theme"]), "story": st.get("story", []), "palette": st.get("palette", []), "rev": sel["chosen"]["rev"]},
            "rooms": rooms, "favourites": cats, "remarks": sel["remarks"], **(await loved_and_hearts(sel)),
            "lines": [{k: x[k] for k in ("room", "slot", "item")} for x in (e or {}).get("lines", [])],  # PRES4 REQ-850: no price in a new Selection
            "plan2d": plan and {k: plan[k] for k in ("asset_id", "mirrored", "label", "from")}}


def diff(old, new):
    out = []
    if old["style"]["name"] != new["style"]["name"]:
        out.append(f"Style: {old['style']['name']} → {new['style']['name']}")
    o = {(x["room"], x["slot"]): x["item"] for x in old.get("lines") or (old.get("price") or {}).get("lines", [])}
    n = {(x["room"], x["slot"]): x["item"] for x in new.get("lines") or (new.get("price") or {}).get("lines", [])}
    for k in sorted(set(o) | set(n)):
        if o.get(k) != n.get(k):
            out.append(f"{k[0]} · {k[1]}: {o.get(k) or '—'} → {n.get(k) or '—'}")
    ob = {r["room"]: (r["board"] or {}).get("name") for r in old["rooms"]}
    for r in new["rooms"]:
        if ob.get(r["room"]) != (r["board"] or {}).get("name"):
            out.append(f"{r['room']} mood board: {ob.get(r['room']) or '—'} → {(r['board'] or {}).get('name')}")
    op_ = {r["room"]: [x["name"] for x in (r.get("palette") or {}).get("colours", [])] for r in old["rooms"]}
    for r in new["rooms"]:
        np_ = [x["name"] for x in (r.get("palette") or {}).get("colours", [])]
        if op_.get(r["room"], []) != np_:
            out.append(f"{r['room']} colours: {', '.join(op_.get(r['room']) or []) or '—'} → {', '.join(np_) or '—'}")
    if old["remarks"] != new["remarks"]:
        out.append("Remarks updated")
    return out or ["No changes to items, boards or remarks"]


# ---------- PDF ----------
CSS = """
@font-face { font-family: Serif; src: url(Cormorant_Garamond_wght_500.ttf); }
@font-face { font-family: Serif; font-style: italic; src: url(Cormorant_Garamond_ital_wght_1_500.ttf); }
@font-face { font-family: Sans; src: url(Manrope_wght_400.ttf); }
@font-face { font-family: Sans; font-weight: bold; src: url(Manrope_wght_600.ttf); }
body { font-variant-ligatures: none; font-family: Sans; font-size: 9.5pt; color: #1F2A37; line-height: 1.45; }
h1 { font-family: Serif; font-size: 34pt; font-weight: normal; margin: 0 0 4pt 0; color: #1F2A37; }
h2 { font-family: Serif; font-size: 20pt; font-weight: normal; margin: 0 0 8pt 0; color: #1F2A37; }
h3 { font-family: Serif; font-size: 13.5pt; font-weight: normal; margin: 10pt 0 3pt 0; }
.eyebrow { font-size: 7pt; letter-spacing: 2pt; text-transform: uppercase; color: #5E7A8C; font-weight: bold; }
.muted { color: #5B6573; } .small { font-size: 8pt; }
table { border-collapse: collapse; width: 100%; } td, th { padding: 3pt 4pt; border-bottom: 0.5pt solid #D9E6EA; text-align: left; vertical-align: top; }
th { font-size: 7pt; letter-spacing: 1pt; text-transform: uppercase; color: #5B6573; }
.right { text-align: right; } .chip { background-color: #FDF3F6; padding: 1pt 4pt; }
.rule { border-bottom: 0.6pt solid #B9CBD2; height: 17pt; }
.total { font-family: Serif; font-size: 22pt; }
"""


def esc(t):
    return (str(t or "")).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def swatch_row(roles):
    return "<table><tr>" + "".join(f'<td style="width:20%;border:none;padding:1pt"><div style="background-color:{r["hex"]};height:22pt"></div>'
                                   f'<div class="small">{esc(r.get("name"))}<br/><span class="muted">{r["hex"]}</span></div></td>' for r in roles) + "</tr></table>"


def render_pdf(s, ref, images, qr_png, appendix=None):
    arch = pymupdf.Archive(FONTS)
    for name, data in images.items():
        arch.add((data, name))
    fl, st, p = s["flat"], s["style"], s.get("price") or {}
    secs = []
    secs.append(f"""<p class="eyebrow">VV Interio · Selection</p><p style="height:110pt"></p><h1>{esc(s['family'])}</h1>
      <p class="muted" style="font-size:12pt">{esc(fl['project'])} · {esc(fl['label'])} · {esc(fl['flat_type'])}</p><p style="height:20pt"></p>
      <p class="eyebrow">InDesign style</p><h2>{esc(st['name'])} <span class="muted" style="font-size:12pt">· {esc(st['category'])}</span></h2>
      <p style="font-family:Serif;font-style:italic;font-size:13pt">{esc(' '.join(st['story']))}</p>
      {swatch_row([{'hex': h, 'name': ''} for h in st['palette']])}
      <p style="height:30pt"></p><p class="eyebrow">Reference</p><p style="font-size:13pt"><b>{esc(ref)}</b></p>
      <p class="muted">Prepared by {esc(s['consultant'])} · {esc(s['date'])}</p>""")
    rows = "".join(f"<tr><td>{esc(r['room'])}</td><td>{esc(r['size'])}</td><td>{esc((r['board'] or {}).get('name'))}</td><td>{esc(r['retained'] or '—')}</td></tr>" for r in s["rooms"])
    pal = [r for r in s["rooms"] if r.get("palette")]  # PRES2 REQ-829: a colours line per room (older snapshots have none)
    if pal:
        rows += "".join(f"<tr><td colspan='4' class='small'><b>Colours · {esc(r['room'])}:</b> {esc(', '.join(x['name'] for x in r['palette']['colours']))} <span class='muted'>({esc(r['palette']['board_name'])})</span></td></tr>" for r in pal)
    secs.append(f"""<p class="eyebrow">Your flat</p><h2>{esc(fl['label'])} · {esc(fl['flat_type'])}</h2>
      <p class="muted">{esc(fl['project'])} · {esc(fl.get('bhk'))} · {esc(f"{fl['carpet']:,}" if fl.get('carpet') else '—')} sq ft carpet · {esc(s['city'])}</p>
      <table><tr><th>Room</th><th>Size</th><th>Mood board</th><th>Keeping</th></tr>{rows}</table>""")
    pics = []
    for r in s["rooms"]:
        imgs = "".join(f'<img src="{n}" width="{w}"/> ' for n, w in r["_imgs"])
        pics.append(f"""<h3>{esc(r['room'])} <span class="muted small">{esc(r['size'])}</span></h3>{swatch_row(r['palette']['colours']) if r.get('palette') else ''}{imgs}
          <p class="small muted">{esc(' · '.join(i for i in r['items'] if i))}</p>""")
    secs.append(f'<p class="eyebrow">Style pictures</p><h2>{esc(st["name"])}, room by room</h2>' + "".join(pics))
    fav = "".join(f"<h3>{esc(cat)}</h3><table>" + "".join(f"<tr><td>{esc(x['title'])}</td><td class='muted'>{esc(x['room'])}</td><td>{'Final pick' if x['final'] else ''}</td></tr>" for x in rows) + "</table>"
                  for cat, rows in s["favourites"].items()) or '<p class="muted">No favourites saved.</p>'
    secs.append(f'<p class="eyebrow">Favourites by category</p><h2>Pieces you loved</h2>{fav}')
    groups = {}
    for r in s["rooms"]:
        groups.setdefault((r["board"] or {}).get("name"), []).append(r)
    mb = "".join(f"""<h3>{esc(name)} <span class="muted small">{esc((rs[0]['board'] or {}).get('collection'))}</span></h3>
        {swatch_row((rs[0]['board'] or {}).get('roles', []))}<p class="small">{esc((rs[0]['board'] or {}).get('material_direction'))}</p>
        {''.join(f"<p style='margin:3pt 0 0 0'><b>{esc(r['room'])}</b> <span class='muted small'>{esc(r['board_state'])}</span>{(' &#160;·&#160; <i style=' + chr(39) + 'font-family:Serif;font-size:11.5pt' + chr(39) + '>' + esc(r['mood_words']) + '</i>') if r['mood_words'] else ''}</p>" for r in rs)}"""
                 for name, rs in groups.items())
    secs.append(f'<p class="eyebrow">Mood boards & colour</p><h2>Colour, room by room</h2><p class="small muted">Mood words per room</p>{mb}')
    pr = "".join(f"<tr><td>{esc(k)}</td><td class='right'>{rupees(v['low'])} – {rupees(v['high'])}</td></tr>" for k, v in p.get("by_room", {}).items())
    rem = "".join(f"<p>{esc(line) or '&#160;'}</p>" for line in s["remarks"].split("\n")) if s["remarks"].strip() else "".join('<div class="rule"></div>' for _ in range(7))
    secs.append(f"""<p class="eyebrow">Price range</p><h2>Indicative range · {esc(p.get('label', 'GST extra'))}</h2>
      <p class="total">{rupees(p['total']['low'])} – {rupees(p['total']['high'])} <span class="muted" style="font-size:11pt">GST extra</span></p>
      <table><tr><th>Room</th><th class="right">Range</th></tr>{pr}</table><p class="small muted">{esc(DISCLAIMER)}</p>
      <p style="height:14pt"></p><p class="eyebrow">Remarks</p>{rem}
      <p style="height:24pt"></p><table><tr><td style="border:none;width:50%"><div class="rule"></div><p class="small muted">Family signature &amp; date</p></td>
      <td style="border:none;width:50%"><div class="rule"></div><p class="small muted">Consultant · {esc(s['consultant'])}</p></td></tr></table>""")
    if appendix:
        secs.append('<p class="eyebrow">Appendix</p><h2>Changes since the previous version</h2>' + "".join(f"<p>· {esc(x)}</p>" for x in appendix))
    buf = io.BytesIO()
    w = pymupdf.DocumentWriter(buf)
    a4 = pymupdf.paper_rect("a4")
    for html in secs:
        story = pymupdf.Story(html=f"<body>{html}</body>", user_css=CSS, archive=arch)
        more = 1
        while more:
            dev = w.begin_page(a4)
            more, _ = story.place(a4 + (54, 70, -54, -60))
            story.draw(dev)
            w.end_page()
    w.close()
    doc = pymupdf.open("pdf", buf.getvalue())
    n = doc.page_count
    for i, pg in enumerate(doc):
        pg.draw_rect(pg.rect, color=None, fill=(0.992, 0.988, 0.980), overlay=False)
        pg.draw_rect(pymupdf.Rect(0, 0, a4.width, 6), color=None, fill=(0.80, 0.93, 0.92), overlay=False)
        pg.insert_text((54, a4.height - 30), f"VV Interio · {ref} · {i + 1} / {n}", fontsize=7, color=(0.36, 0.40, 0.45))
    doc[0].insert_image(pymupdf.Rect(a4.width - 54 - 84, a4.height - 60 - 84, a4.width - 54, a4.height - 60), stream=qr_png)
    doc.set_metadata({"title": f"Selection {ref}", "author": "VV Interio", "creator": "VV Interio", "producer": "VV Interio", "creationDate": "", "modDate": ""})
    return doc.tobytes(garbage=3, deflate=True, no_new_id=True)


async def jpeg(asset_id):
    try:
        data, _ = await _serve(asset_id, "large")
    except Exception:  # noqa: BLE001
        return None
    im = Image.open(io.BytesIO(data)).convert("RGB")
    out = io.BytesIO()
    im.save(out, "JPEG", quality=88)
    return out.getvalue(), im.size


async def build_pdf(s, ref, link, appendix=None):
    images = {}
    for ri, r in enumerate(s["rooms"]):
        r["_imgs"] = []
        n = len(r["pictures"]) or 1
        for pi, a in enumerate(r["pictures"]):
            got = await jpeg(a)
            if not got:
                continue
            name = f"r{ri}_{pi}.jpg"
            images[name] = got[0]
            r["_imgs"].append((name, int(min(470 / n - 6, got[1][0] * 0.75))))
    q = qrcode.QRCode(border=1, box_size=8)
    q.add_data(link)
    buf = io.BytesIO()
    q.make_image(fill_color="#1F2A37", back_color="white").save(buf, "PNG")
    return await run_in_threadpool(render_pdf, s, ref, images, buf.getvalue(), appendix)


# ---------- endpoints ----------
@router.get("/families/{fid}/review", summary="Review chapter: flat, chosen style with pictures, favourites by room & category, boards with mood words, remarks, price analysis, versions")
async def review(fid: str, unit_id: Optional[str] = None, user=Depends(front)):
    c = await context(fid, unit_id)
    sel = c["sel"]
    if not sel.get("chosen"):
        return {"chosen": None, "message": "Choose an InDesign style first", "version": sel["version"], **(await loved_and_hearts(sel))}  # INSP2 REQ-1410: hearts show before a design is chosen
    s = await snapshot(c, user)
    vers = [{k: x[k] for k in ("v", "ref", "at", "by", "pdf_hash")} | {"ist": ist(x["at"]), "template_version": x.get("template_version", "v1")} for x in sel["versions"]]
    return {**s, "version": sel["version"], "unit_id": c["u"]["id"], "versions": vers, "status": c["f"].get("status"), "next_step": NEXT if vers else None}


@router.post("/families/{fid}/confirm", summary="Confirm: freeze Selection vN (SEL-2026-xxxxx-vN), store the PDF bytes, status Confirmed, timeline entry")
async def confirm(fid: str, request: Request, unit_id: Optional[str] = None, user=Depends(front)):
    c = await context(fid, unit_id)
    sel = c["sel"]
    if not sel.get("chosen"):
        raise AppError(400, "Choose an InDesign style first")
    s = await snapshot(c, user)
    n = len(sel["versions"]) + 1
    ref = f"SEL-2026-{c['f']['ref'].split('-')[-1]}-v{n}"
    s["date"] = ist(now_iso())
    appendix = diff(sel["versions"][-1]["snapshot"], s) if sel["versions"] else None
    origin = public_origin(request)
    from selpdf_v2 import build_v2
    data, tmeta = await build_v2({**s, "rooms": [dict(r) for r in s["rooms"]]}, ref, f"{origin}/families/{fid}", appendix)
    h = hashlib.sha256(data).hexdigest()
    path = f"selections/{fid}/{ref}.pdf"
    await run_in_threadpool(put_object, path, data, "application/pdf")
    sel["versions"].append({"v": n, "ref": ref, "at": now_iso(), "by": user["name"], "snapshot": s, "pdf_path": path, "pdf_hash": h, "bytes": len(data), "appendix": appendix, "template_version": "v2", "template_meta": tmeta})
    await write(fid, c["u"]["id"], sel["version"], sel)
    await db.projects.update_one({"id": fid}, {"$set": {"status": "Confirmed"}})
    await log(fid, user["name"], f"Selection {ref} confirmed")
    return {"ref": ref, "v": n, "pdf_hash": h, "template_version": "v2", "status": "Confirmed", "next_step": NEXT, "appendix": appendix}


async def version_of(fid, ref, unit_id=None):
    c = await context(fid, unit_id)
    v = next((x for x in c["sel"]["versions"] if x["ref"] == ref), None)
    if not v:
        raise AppError(404, "Selection version not found")
    return v


async def pdf_bytes(v):
    data, _ = await run_in_threadpool(get_object, v["pdf_path"])
    return data


def pdf_response(data, ref):
    return Response(content=data, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{ref}.pdf"', "Cache-Control": "private, max-age=0"})


@router.get("/families/{fid}/selections/{ref}/pdf", summary="Frozen Selection PDF — the stored bytes (identical hash on every reopen)")
async def get_pdf(fid: str, ref: str, unit_id: Optional[str] = None, user=Depends(front)):
    return pdf_response(await pdf_bytes(await version_of(fid, ref, unit_id)), ref)


@router.post("/families/{fid}/selections/{ref}/share", summary="Expiring (7 days) link to the frozen PDF + WhatsApp share text in the test outbox (nothing is sent)")
async def share(fid: str, ref: str, request: Request, unit_id: Optional[str] = None, user=Depends(front)):
    await version_of(fid, ref, unit_id)
    f = await db.projects.find_one({"id": fid}, {"_id": 0, "family": 1})
    tok = secrets.token_urlsafe(18)
    exp = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    await db.sel_shares.insert_one({"token": tok, "family_id": fid, "unit_id": unit_id, "ref": ref, "expires_at": exp, "revoked": False, "by": user["name"], "at": now_iso()})
    origin = public_origin(request)
    url = f"{origin}/api/public/selection/{tok}"
    studio = (await db.brand.find_one({"id": "brand"}) or {}).get("studio_name") or "VV Interio"
    text = f"Namaste {display_name(f['family']['name'])}! Your {studio} selection {ref} is ready: {url} (link valid 7 days). Next step: book site measurement."
    mob = re.sub(r"\D", "", f["family"].get("mobile", ""))[-10:]
    await db.outbox.insert_one({"id": uid_hex(), "channel": "whatsapp", "to": f"+91{mob}", "subject": f"Selection {ref}", "body": text, "status": "Not sent — test outbox", "created_at": now_iso()})
    return {"token": tok, "url": url, "expires_at": exp, "whatsapp_text": text}


def uid_hex():
    return secrets.token_hex(16)


@router.get("/public/selection/{token}", summary="Public, expiring link to a frozen Selection PDF")
async def public_pdf(token: str):
    s = await db.sel_shares.find_one({"token": token}, {"_id": 0})
    if not s or s["revoked"] or s["expires_at"] < datetime.now(timezone.utc).isoformat():
        raise AppError(410, SHARE_EXPIRED)
    return pdf_response(await pdf_bytes(await version_of(s["family_id"], s["ref"], s.get("unit_id"))), s["ref"])


async def loved_and_hearts(sel):
    """SIM2 REQ-984: Summary keeps the designs the family loved and the pictures / posters they hearted."""
    ids = [k for k, v in (sel.get("reactions") or {}).items() if v == "love"]
    ds = {d["id"]: d async for d in db.indesign_styles.find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "name": 1, "theme": 1, "code": 1})}
    loved = [{"style_id": i, "name": ds[i]["name"], "category": LABEL.get(ds[i].get("theme"), "")} for i in ids if i in ds]
    hearts = [{"kind": v.get("kind"), "title": v.get("title") or "Inspiration", "asset_id": v.get("asset_id"), "picture_id": v.get("picture_id"), "img": v.get("img")} for v in (sel.get("insp_hearts") or {}).values()]  # POOL1: linked photos
    pics = [v for v in (sel.get("pic_reactions") or {}).values() if v.get("value") == "love"]
    names = {d["id"]: d["name"] async for d in db.indesign_styles.find({"id": {"$in": [p.get("style_id") for p in pics]}}, {"_id": 0, "id": 1, "name": 1})}
    hearts += [{"kind": "design picture", "title": f"{names.get(p.get('style_id'), 'Design')} · {p.get('room') or 'picture'}", "asset_id": p.get("asset_id"), "picture_id": p.get("picture_id")} for p in pics]
    return {"loved_designs": loved, "hearts": hearts}
