"""Selection PDF template v2 (cycle 8A): maroon + champagne-gold cover, ivory inner pages themed by the whole-flat board."""
import io
from collections import Counter

import pymupdf

from selreview import FONTS, esc

MAROON, GOLD, ANTIQUE, IVORY, INK = "#4A1420", "#C8A66A", "#B08D57", "#F6F0E6", "#2A1A1E"
EDITORIAL_SECTIONS = []  # callables(snapshot, theme) -> list of html sections (cycle 8C registers editorial_pages)


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


CSS = f"""
@font-face {{ font-family: Serif; src: url(Cormorant_Garamond_wght_500.ttf); }}
@font-face {{ font-family: Serif; font-style: italic; src: url(Cormorant_Garamond_ital_wght_1_500.ttf); }}
@font-face {{ font-family: Sans; src: url(Manrope_wght_400.ttf); }}
@font-face {{ font-family: Sans; font-weight: bold; src: url(Manrope_wght_600.ttf); }}
body {{ font-variant-ligatures: none; font-family: Sans; font-size: 9.5pt; color: {INK}; line-height: 1.5; }}
h1 {{ font-family: Serif; font-size: 30pt; font-weight: normal; color: {MAROON}; margin: 0 0 4pt 0; }}
h2 {{ font-family: Serif; font-size: 22pt; font-weight: normal; color: {MAROON}; margin: 2pt 0 6pt 0; }}
h3 {{ font-family: Serif; font-size: 14pt; font-weight: normal; color: {MAROON}; margin: 8pt 0 2pt 0; }}
.eyebrow {{ font-size: 7pt; letter-spacing: 2pt; color: #6E3B44; font-weight: bold; }}
.muted {{ color: #5E5157; }} .small {{ font-size: 8pt; }}
.rule {{ border-bottom: 0.6pt solid {ANTIQUE}; height: 17pt; }}
.gold {{ border-bottom: 0.8pt solid {GOLD}; height: 4pt; margin-bottom: 8pt; }}
table {{ border-collapse: collapse; width: 100%; }} td, th {{ padding: 3pt 4pt; border-bottom: 0.5pt solid #E3D6C2; text-align: left; vertical-align: top; }}
th {{ font-size: 7pt; letter-spacing: 1pt; color: #6E3B44; }}
.right {{ text-align: right; }} .total {{ font-family: Serif; font-size: 26pt; color: {MAROON}; }}
"""


def strip(roles, h=5):
    return "<table><tr>" + "".join(f'<td style="border:none;padding:0;background-color:{r["hex"]};height:{h}pt"></td>' for r in roles) + "</tr></table>"


def header(eyebrow, title, roles):
    return f'{strip(roles)}<p style="height:6pt"></p><p class="eyebrow">{esc(eyebrow)}</p><h2>{title}</h2><div class="gold"></div>'


def named_swatches(roles):
    return "<table><tr>" + "".join(f'<td style="width:20%;border:none;padding:1pt"><div style="background-color:{r["hex"]};height:26pt"></div>'
                                   f'<div class="small"><b>{esc(r.get("name"))}</b><br/><span class="muted">{esc(r.get("role"))} · {r["hex"]}</span></div></td>' for r in roles) + "</tr></table>"


def tiles(names):
    return ("<table><tr>" + "".join(f'<td style="border:none;padding:1pt"><img src="{n}" width="{w}"/></td>' for n, w in names) + "</tr></table>") if names else ""


def theme_of(s):
    key = lambda b: b.get("code") or b.get("name")  # noqa: E731
    names = Counter(key(r["board"]) for r in s["rooms"] if r.get("board"))
    if not names:
        return None
    top = names.most_common(1)[0][0]
    return next(r["board"] for r in s["rooms"] if r.get("board") and key(r["board"]) == top)


NOTE = "Images show the design direction; finishes may vary slightly. Final details follow the site measurement."


def accent(board):
    roles = (board or {}).get("roles") or []
    return next((r["hex"] for r in roles if r.get("role", "").lower() == "accent"), roles[-1]["hex"] if roles else GOLD)


def sections(s, theme, tile_imgs, brand, appendix):
    fl, st = s["flat"], s["style"]
    tr = theme["roles"]
    out = []
    rows = "".join(f"<tr><td>{esc(r['room'])}</td><td>{esc(r['size'])}</td><td>{esc((r['board'] or {}).get('name'))}</td><td>{esc(r['retained'] or '—')}</td></tr>" for r in s["rooms"])
    pal = [r for r in s["rooms"] if r.get("palette")]  # PRES2 REQ-829: a colours line per room in NEW PDFs (older snapshots have none, so frozen PDFs stay identical)
    if pal:
        rows += "".join(f"<tr><td colspan='4' class='small'><b>Colours · {esc(r['room'])}:</b> {esc(', '.join(x['name'] for x in r['palette']['colours']))} <span class='muted'>(from {esc(r['palette']['board_name'])})</span></td></tr>" for r in pal)
    out.append(header("YOUR FLAT", f"{esc(fl['label'])} · {esc(fl['flat_type'])}", tr) +
               f"""<p class="muted">{esc(fl['project'])} · {esc(fl.get('bhk'))} · {esc(f"{fl['carpet']:,}" if fl.get('carpet') else '—')} sq ft carpet · {esc(s['city'])}</p>
               <p class="eyebrow">INDESIGN STYLE</p><h3>{esc(st['label'] + ' · ' if st.get('label') else '')}{esc(st['name'])} · {esc(st['category'])}</h3><p style="font-family:Serif;font-style:italic;font-size:12.5pt">{esc(' '.join(st['story']))}</p>
               <p class="eyebrow">THE FLAT'S MOOD BOARD · {esc(theme['name'])}</p>{named_swatches(tr)}<p class="small">{esc(theme.get('material_direction'))}</p>{tiles(tile_imgs)}
               <p style="height:6pt"></p><table><tr><th>ROOM</th><th>SIZE</th><th>MOOD BOARD</th><th>KEEPING</th></tr>{rows}</table>""")
    from selpdf_8c import room_block, short
    pend = None
    for r in s["rooms"]:
        b = r["board"] or theme
        html = header("ROOM", f'{esc(r["room"])} <span class="muted" style="font-size:11pt">{esc(r["size"])}</span>', b["roles"]) + room_block(r, b, b.get("name") != theme["name"], strip, accent, short(r))
        if r.get("palette"):
            html += f'<p class="eyebrow">COLOURS FOR THIS ROOM · FROM {esc(r["palette"]["board_name"]).upper()}</p>' + named_swatches(r["palette"]["colours"])
        if pend is not None and short(r):
            out.append(pend + '<p style="height:14pt"></p>' + html)
            pend = None
        elif short(r):
            if pend is not None:
                out.append(pend)
            pend = html
        else:
            if pend is not None:
                out.append(pend)
                pend = None
            out.append(html)
    if pend is not None:
        out.append(pend)
    fav = "".join(f"<h3>{esc(cat)}</h3><table>" + "".join(f"<tr><td>{esc(x['title'])}</td><td class='muted'>{esc(x['room'])}</td><td>{'Final pick' if x['final'] else ''}</td></tr>" for x in rows) + "</table>"
                  for cat, rows in s["favourites"].items()) or '<p class="muted">No favourites saved.</p>'
    out.append(header("FAVOURITES BY CATEGORY", "Pieces you loved", tr) + fav)
    groups = {}
    for r in s["rooms"]:
        groups.setdefault((r["board"] or {}).get("name"), []).append(r)
    mb = "".join(f"""<h3>{esc(name)}</h3>{named_swatches((rs[0]['board'] or {}).get('roles', []))}<p class="small">{esc((rs[0]['board'] or {}).get('material_direction'))}</p>
        {''.join(f"<p style='margin:3pt 0 0 0'><b>{esc(x['room'])}</b>{(' &#160;·&#160; <i>' + esc(x['mood_words']) + '</i>') if x['mood_words'] else ''}</p>" for x in rs)}"""
                 for name, rs in groups.items() if name)
    out.append(header("MOOD BOARDS & COLOUR", "Colour, room by room", tr) + mb + tiles(tile_imgs))
    for fn in EDITORIAL_SECTIONS:
        out += fn(s, theme)
    rem = "".join(f"<p>{esc(line) or '&#160;'}</p>" for line in s["remarks"].split("\n")) if s["remarks"].strip() else "".join('<div class="rule"></div>' for _ in range(7))
    studio = " · ".join(esc(x) for x in (brand.get("address"), brand.get("phone"), brand.get("email"), brand.get("website"), f"GSTIN {brand['gstin']}" if brand.get("gstin") else "") if x)
    sig = " · " + ", ".join(esc(x) for x in (brand.get("signatory_name"), brand.get("signatory_title")) if x) if brand.get("signatory_name") else ""
    out.append(header("REMARKS", "Notes and sign-off", tr) +  # PRES4 REQ-850: no price section in a new Selection PDF
               f"""<p class="small muted">{esc(NOTE)}</p>
               <p style="height:10pt"></p><h3>Remarks</h3>{rem}<p style="height:22pt"></p>
               <table><tr><td style="border:none;width:50%"><div class="rule"></div><p class="small muted">Family signature &amp; date</p></td>
               <td style="border:none;width:50%"><div class="rule"></div><p class="small muted">For {esc(brand.get('studio_name'))}{sig}</p></td></tr></table>
               {f'<p class="small muted" style="margin-top:14pt">{studio}</p>' if studio else ''}""")
    if appendix:
        out.append(header("APPENDIX", "Changes since the previous version", tr) + "".join(f"<p>· {esc(x)}</p>" for x in appendix))
    return out


def cover(doc, s, ref, qr_png, logo_pdf, brand, plan=None):
    a4 = pymupdf.paper_rect("a4")
    pg = doc.new_page(0, width=a4.width, height=a4.height)
    pg.draw_rect(pg.rect, color=None, fill=rgb(MAROON))
    sh = pg.new_shape()
    for y in range(0, int(a4.height), 2):
        sh.draw_line((0, y), (a4.width, y))
    sh.finish(color=rgb("#6A2433"), width=0.25, stroke_opacity=0.22)
    sh2 = pg.new_shape()
    for x in range(0, int(a4.width), 3):
        sh2.draw_line((x, 0), (x, a4.height))
    sh2.finish(color=rgb("#2E0B13"), width=0.25, stroke_opacity=0.18)
    for inset, w in ((26, 0.9), (31, 0.35)):
        pg.draw_rect(a4 + (inset, inset, -inset, -inset), color=rgb(GOLD), width=w)
    pg.insert_font(fontname="cg", fontfile=f"{FONTS}/Cormorant_Garamond_wght_500.ttf")
    pg.insert_font(fontname="cgi", fontfile=f"{FONTS}/Cormorant_Garamond_ital_wght_1_500.ttf")
    pg.insert_font(fontname="mr", fontfile=f"{FONTS}/Manrope_wght_400.ttf")
    lr = logo_pdf[0].rect
    w = 220 if plan else 300
    h = w * lr.height / lr.width
    pg.show_pdf_page(pymupdf.Rect((a4.width - w) / 2, 64 if plan else 92, (a4.width + w) / 2, (64 if plan else 92) + h), logo_pdf, 0)
    cx = lambda y0, y1: pymupdf.Rect(60, y0, a4.width - 60, y1)  # noqa: E731
    spaced = lambda t: " ".join(t)  # noqa: E731
    if plan:
        return cover_with_plan(pg, a4, s, ref, qr_png, brand, plan, cx, spaced)
    pg.insert_textbox(cx(300, 320), spaced("SELECTION"), fontname="mr", fontsize=8, color=rgb(GOLD), align=1)
    pg.insert_textbox(cx(326, 380), s["family"], fontname="cg", fontsize=36, color=rgb(IVORY), align=1)
    fl = s["flat"]
    pg.insert_textbox(cx(384, 402), f"{fl['project']} · {fl['label']} · {fl['flat_type']}", fontname="mr", fontsize=10.5, color=rgb(IVORY), align=1)
    pg.draw_line((a4.width / 2 - 60, 418), (a4.width / 2 + 60, 418), color=rgb(GOLD), width=0.6)
    pg.insert_textbox(cx(432, 448), spaced("INDESIGN STYLE"), fontname="mr", fontsize=7.5, color=rgb(GOLD), align=1)
    pg.insert_textbox(cx(450, 482), f"{s['style']['name']} · {s['style']['category']}", fontname="cgi", fontsize=20, color=rgb(GOLD), align=1)
    tile = pymupdf.Rect(a4.width / 2 - 40, 560, a4.width / 2 + 40, 640)
    pg.draw_rect(tile + (-5, -5, 5, 5), color=rgb(GOLD), fill=rgb(IVORY), width=0.6)
    pg.insert_image(tile, stream=qr_png)
    pg.insert_textbox(cx(652, 668), f"{ref} · {s['date']}", fontname="mr", fontsize=8.5, color=rgb(IVORY), align=1)
    pg.insert_textbox(cx(668, 684), f"Prepared by {s['consultant']}", fontname="mr", fontsize=8.5, color=rgb(IVORY), align=1)
    pg.insert_textbox(cx(a4.height - 92, a4.height - 74), f"{brand.get('studio_name')} · {brand.get('tagline')}", fontname="cgi", fontsize=12, color=rgb(GOLD), align=1)


def cover_with_plan(pg, a4, s, ref, qr_png, brand, plan, cx, spaced):
    """PRES4 REQ-851: the flat's 2D plan on the cover, alongside title, family, flat and design (without a plan the cover stays as it was)."""
    data, (pw, ph), label = plan
    fl = s["flat"]
    pg.insert_textbox(cx(208, 224), spaced("SELECTION"), fontname="mr", fontsize=8, color=rgb(GOLD), align=1)
    pg.insert_textbox(cx(228, 276), s["family"], fontname="cg", fontsize=32, color=rgb(IVORY), align=1)
    pg.insert_textbox(cx(278, 300), f"{fl['project']} · {fl['label']} · {fl['flat_type']}", fontname="mr", fontsize=10, color=rgb(IVORY), align=1)
    pg.insert_textbox(cx(302, 334), f"{s['style']['name']} · {s['style']['category']}", fontname="cgi", fontsize=18, color=rgb(GOLD), align=1)
    box = pymupdf.Rect(70, 346, a4.width - 70, 632)
    pg.draw_rect(box, color=rgb(GOLD), fill=rgb(IVORY), width=0.6)
    inner = box + (10, 10, -10, -10)
    k = min(inner.width / pw, inner.height / ph)
    w, h = pw * k, ph * k
    pg.insert_image(pymupdf.Rect(inner.x0 + (inner.width - w) / 2, inner.y0 + (inner.height - h) / 2, inner.x0 + (inner.width + w) / 2, inner.y0 + (inner.height + h) / 2), stream=data)
    pg.insert_textbox(cx(638, 652), spaced("YOUR FLAT · 2D PLAN") + (f"  ·  {label.upper()}" if label else ""), fontname="mr", fontsize=7, color=rgb(GOLD), align=1)
    tile = pymupdf.Rect(a4.width / 2 - 28, 662, a4.width / 2 + 28, 718)
    pg.draw_rect(tile + (-4, -4, 4, 4), color=rgb(GOLD), fill=rgb(IVORY), width=0.6)
    pg.insert_image(tile, stream=qr_png)
    pg.insert_textbox(cx(726, 740), f"{ref} · {s['date']} · Prepared by {s['consultant']}", fontname="mr", fontsize=8, color=rgb(IVORY), align=1)
    pg.insert_textbox(cx(a4.height - 74, a4.height - 56), f"{brand.get('studio_name')} · {brand.get('tagline')}", fontname="cgi", fontsize=11, color=rgb(GOLD), align=1)


async def plan_image(s):
    """The cover plan: family plan, else flat type plan; mirrored left-right for a mirrored flat."""
    p = s.get("plan2d")
    if not p:
        return None
    from PIL import Image, ImageOps
    from selreview import jpeg
    got = await jpeg(p["asset_id"])
    if not got:
        return None
    im = Image.open(io.BytesIO(got[0]))
    if p.get("mirrored"):
        im = ImageOps.mirror(im)
    out = io.BytesIO()
    im.convert("RGB").save(out, "JPEG", quality=90)
    return out.getvalue(), im.size, p.get("label")


def render_v2(s, ref, images, qr_png, theme, tile_imgs, logo, brand, appendix=None, plan=None):
    arch = pymupdf.Archive(FONTS)
    for name, data in images.items():
        arch.add((data, name))
    buf = io.BytesIO()
    w = pymupdf.DocumentWriter(buf)
    a4 = pymupdf.paper_rect("a4")
    for html in sections(s, theme, tile_imgs, brand, appendix):
        story = pymupdf.Story(html=f"<body>{html}</body>", user_css=CSS, archive=arch)
        more = 1
        while more:
            dev = w.begin_page(a4)
            more, _ = story.place(a4 + (56, 62, -56, -64))
            story.draw(dev)
            w.end_page()
    w.close()
    doc = pymupdf.open("pdf", buf.getvalue())
    n = doc.page_count + 1
    for i, pg in enumerate(doc):
        pg.draw_rect(pg.rect, color=None, fill=rgb(IVORY), overlay=False)
        pg.draw_line((56, 40), (a4.width - 56, 40), color=rgb(GOLD), width=0.5)
        pg.draw_line((56, a4.height - 44), (a4.width - 56, a4.height - 44), color=rgb(GOLD), width=0.5)
        pg.insert_text((56, a4.height - 30), f"{brand.get('studio_name')} · {ref} · {i + 2} / {n}", fontsize=7, color=rgb("#6E3B44"))
    cover(doc, s, ref, qr_png, logo, brand, plan)
    doc.set_metadata({"title": f"Selection {ref}", "author": brand.get("studio_name"), "creator": "VV Interio", "producer": "VV Interio", "creationDate": "", "modDate": "", "subject": "template v2"})
    return doc.tobytes(garbage=3, deflate=True, no_new_id=True)


async def build_v2(s, ref, link, appendix=None):
    import qrcode
    from fastapi.concurrency import run_in_threadpool
    from brand import brand as get_brand, logo_bytes, logo_pdf
    from core import db
    from moods import board_out, swatches_for
    from selreview import jpeg
    from selpdf_8c import prepare
    images = {}
    custom = any(r.get("board_state") == "Custom" or r.get("board_from") == "flat" for r in s["rooms"])
    st = await db.indesign_styles.find_one({"name": s["style"]["name"]}, {"_id": 0, "editorial": 1, "anchor": 1}) or {}
    fallback = None if custom else st.get("editorial") and await db.boards.find_one({"code": st["editorial"], "type": "editorial"}, {"_id": 0})
    if fallback:
        fb = {k: board_out(fallback)[k] for k in ("code", "name", "roles", "material_direction", "collection")}
        for r in s["rooms"]:
            r["board"] = fb
    theme = theme_of(s)
    if theme:
        bdoc = await db.boards.find_one({"code": theme["code"]} if theme.get("code") else {"name": theme["name"]}, {"_id": 0})
    else:
        st = await db.indesign_styles.find_one({"name": s["style"]["name"]}, {"_id": 0, "editorial": 1, "anchor": 1}) or {}
        bdoc = await db.boards.find_one({"code": st.get("editorial") or st.get("anchor") or "M01"}, {"_id": 0})
    theme = theme or {k: board_out(bdoc)[k] for k in ("code", "name", "roles", "material_direction", "collection")}
    codes = list(dict.fromkeys((r["board"] or {}).get("code") for r in s["rooms"] if (r["board"] or {}).get("collection") == "Editorial"))
    ed_docs = [x async for x in db.boards.find({"code": {"$in": codes}, "type": "editorial"}, {"_id": 0})]
    ed_docs.sort(key=lambda x: codes.index(x["code"]))
    s["_editorial"] = await prepare(s, bdoc, ed_docs, images)
    tile_imgs = []
    for i, sw in enumerate(await swatches_for(bdoc) if bdoc else []):
        got = sw.get("asset_id") and await jpeg(sw["asset_id"])
        if got:
            images[f"sw{i}.jpg"] = got[0]
            tile_imgs.append((f"sw{i}.jpg", int(min(112, got[1][0] * 0.75))))
    te = bdoc and s["_editorial"].get(bdoc.get("code"))
    if te:
        tile_imgs = [(r[0], int(min(112, r[1] * 0.75))) for r in (te["img"].get(f"tile{k}") for k in (1, 2, 3, 4)) if r]
    q = qrcode.QRCode(border=1, box_size=8)
    q.add_data(link)
    buf = io.BytesIO()
    q.make_image(fill_color=MAROON, back_color="white").save(buf, "PNG")
    b = await get_brand()
    logo = logo_pdf(*await logo_bytes("dark"))
    plan = await plan_image(s)
    data = await run_in_threadpool(render_v2, s, ref, images, buf.getvalue(), theme, tile_imgs, logo, b, appendix, plan)
    return data, {"theme_board": theme["name"], "fallback": bool(fallback), "editorial_pages": [x["code"] for x in ed_docs], "logo": (b.get("logo_dark") or {}).get("at", "interim"),
                  "cover_plan": bool(plan), "prices": False}


def _register():
    from selpdf_8c import editorial_pages
    if editorial_pages not in EDITORIAL_SECTIONS:
        EDITORIAL_SECTIONS.append(editorial_pages)


_register()
