"""PDFX REQ-3002/3004 — the last stage of the book chain: a plain "selection summary" PDF from the FROZEN version alone (rooms, chosen items,
notes; no prices, no pictures, no storage reads). Only bundled fonts with built-in fallbacks, so it can't fail on the environment."""
import io
import re

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

import bookfonts

SANS, BOLD, SERIF = bookfonts.register("PlSans", "DejaVuSans.ttf"), bookfonts.register("PlSansB", "DejaVuSans-Bold.ttf", "sansb"), \
    bookfonts.register("PlSerif", "FreeSerif.ttf", "serif")
W, H = A4
M = 56
MONEY = re.compile(r"(₹|rs\.?|inr)\s?[\d,.]+(\s?(k|l|lakh|lakhs|cr|crore))?|\b\d[\d,.]*\s?(k|l|lakh|lakhs|cr|crore)\b", re.I)
LABEL = {"picked": "Chosen", "default": "Default", "missing": "Not chosen"}


def clean(t):
    return MONEY.sub("(amount discussed)", str(t or "")).strip()


def rows_of(sp):
    out = [("Look", x.get("title") or "Look", "Chosen") for x in sp.get("looks") or []]
    pt = sp.get("pattern") or {}
    if pt.get("state") in ("picked", "default"):
        out.append(("Pattern", pt.get("title") or "Pattern", LABEL[pt["state"]]))
    for c in sp.get("categories") or []:
        items = [i for i in c.get("items") or [] if i.get("state") in ("picked", "default")]
        if not items:
            out.append((c.get("name") or "Item", "—", "Not chosen"))
        for i in items:
            out.append((c.get("name") or i.get("category") or "Item", i.get("title") or "Product", LABEL.get(i.get("state"), "")))
    out += [(x.get("category") or "Also chosen", x.get("title") or "Item", "Chosen") for x in sp.get("extras") or []]
    out += [("Home design", x.get("title") or "Home design", "Chosen") for x in sp.get("homes") or []]  # HOME H3
    return out


def render(v, family="", flat=""):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(f"Your selections · version {v.get('n')}")
    page = [1]
    y = [0]

    def new_page():
        if y[0]:
            c.setFont(SANS, 8)
            c.drawRightString(W - M, 30, f"{page[0]}")
            c.showPage()
            page[0] += 1
        y[0] = H - M

    def line(text, font=SANS, size=10, gap=4, indent=0, color=(0.15, 0.15, 0.15)):
        for ln in simpleSplit(clean(text), font, size, W - 2 * M - indent) or [""]:
            if y[0] < M + size + 10:
                new_page()
            c.setFont(font, size)
            c.setFillColorRGB(*color)
            c.drawString(M + indent, y[0] - size, ln)
            y[0] -= size + gap

    new_page()
    line("VV Interio", BOLD, 11, 18, color=(0.11, 0.43, 0.62))
    line("Your selections", SERIF, 30, 10)
    line(" · ".join(x for x in (family, flat, f"Version {v.get('n')}", (v.get("at") or "")[:10]) if x), SANS, 11, 22, color=(0.4, 0.4, 0.4))
    snap = v.get("snapshot") or {}
    spaces = snap.get("spaces") or []
    if not any(rows_of(sp) for sp in spaces) and not snap.get("whole"):
        line("Nothing has been chosen yet. Your designer will walk you through the options for each room.", SANS, 11, 16)
    for sp in spaces:
        y[0] -= 8
        line(sp.get("name") or "Room", SERIF, 18, 4)
        if sp.get("size"):
            line(sp["size"], SANS, 9, 8, color=(0.45, 0.45, 0.45))
        for cat, title, state in rows_of(sp) or [("", "Nothing chosen yet", "")]:
            line(f"{cat}: {title}" + (f"   ({state})" if state else "") if cat else title, SANS, 10, 4, 10)
    whole = snap.get("whole") or []
    if whole:
        y[0] -= 8
        line("Whole home", SERIF, 18, 6)
        for x in whole:
            line(x.get("title") or "Item", SANS, 10, 4, 10)
    notes = [(g.get("label") or g.get("step") or "Notes", r.get("name") or "", p) for g in v.get("notes2") or [] for r in g.get("rooms") or []
             for p in [*(r.get("points") or []), *[i.get("text") for i in r.get("items") or []]] if p]
    if notes:
        y[0] -= 8
        line("Notes", SERIF, 18, 6)
        for i, (step, room, p) in enumerate(notes, 1):
            line(f"{i}. {p}" + (f"  — {step}{' · ' + room if room else ''}"), SANS, 10, 4, 10)
    y[0] -= 14
    line("Prices are discussed separately. This summary was made from the confirmed version.", SANS, 8, 4, color=(0.45, 0.45, 0.45))
    c.setFont(SANS, 8)
    c.drawRightString(W - M, 30, f"{page[0]}")
    c.save()
    return buf.getvalue()
