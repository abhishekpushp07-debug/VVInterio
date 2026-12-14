import os
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from pricing import DISCLAIMER

FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts") + "/"
pdfmetrics.registerFont(TTFont("VVSans", FONT_DIR + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("VVSans-Bold", FONT_DIR + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("VVSerif", FONT_DIR + "DejaVuSerif.ttf"))
FOREST, BRASS, PAPER, SAND = colors.HexColor("#1F2A37"), colors.HexColor("#1C6E9E"), colors.HexColor("#FCFBF8"), colors.HexColor("#D4E5EA")
S = lambda name, **k: ParagraphStyle(name, fontName=k.pop("font", "VVSans"), fontSize=k.pop("size", 9), leading=k.pop("leading", 12), textColor=k.pop("color", colors.HexColor("#1F2A37")), **k)
H1, H2, BODY, SMALL, MARK = S("h1", font="VVSerif", size=22, leading=26, color=FOREST), S("h2", font="VVSans-Bold", size=11, leading=15, color=FOREST, spaceBefore=8), S("b"), S("s", size=7.5, leading=10), S("m", font="VVSerif", size=16, color=FOREST)


def build(e, inr, qty_str):
    res = e["result"]
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=16 * mm,
                            title=f"VV Interio estimate {e['ref']}", author="VV Interio")
    rng = lambda t: f"{inr(t['low'])} – {inr(t['high'])}"
    story = [Spacer(1, 16 * mm), Paragraph(f"{e['flow_name']} — indicative estimate", H1),
             Paragraph(f"{e['ref']} · revision {e['rev']} · rate book v{e['rate_version']} · {e['created_label']} · {res['city']['name']} · "
                       f"contingency {res['contingency_pct']:g}% · GST {'included (18%)' if res['gst'] else 'not included'}", SMALL), Spacer(1, 4 * mm)]
    cols = res["levels"] + ([res["mix"]] if res.get("mix") else [])
    head = [Paragraph(f"<b>{c['label']}</b>{'  ✓ your pick' if c['key'] == res['picked'] else ''}", BODY) for c in cols]
    t = Table([head, [Paragraph(f"<font name='VVSerif' size='13'>{rng(c['total'])}</font>", BODY) for c in cols]], colWidths=[(178 / len(cols)) * mm] * len(cols))
    style = [("BOX", (0, 0), (-1, -1), 0.6, SAND), ("INNERGRID", (0, 0), (-1, -1), 0.4, SAND), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]
    for i, c in enumerate(cols):
        if c["key"] == res["picked"]:
            style.append(("BACKGROUND", (i, 0), (i, -1), colors.HexColor("#E6F6F5")))
    t.setStyle(TableStyle(style))
    story += [t, Spacer(1, 5 * mm), Paragraph("Breakdown (before city factor, contingency and GST)", H2)]
    rows = [[Paragraph(f"<b>{h}</b>", SMALL) for h in ["Item", "Qty", *[c["label"] for c in res["levels"]]]]]
    for i, ln in enumerate(res["levels"][0]["lines"]):
        names = {c["lines"][i]["name"] for c in res["levels"]}
        nm = ln["name"] if len(names) == 1 else ln["name"].split(" — ")[0]
        cells = [Paragraph((f"{ln['room']} — " if ln.get("room") else "") + nm, SMALL), Paragraph(f"{qty_str(ln['qty'])} {ln['unit']}", SMALL)]
        for c in res["levels"]:
            x = c["lines"][i]
            sub = f"{x['name'].split(' — ', 1)[1]}<br/>" if len(names) > 1 and " — " in x["name"] else ""
            cells.append(Paragraph(f"{rng(x['amount'])}<br/><font color='#6B6B6B'>{sub}@ {inr(x['rate']['low'])}–{inr(x['rate']['high'])}/{x['unit']}</font>", SMALL))
        rows.append(cells)
    rows.append([Paragraph("<b>Subtotal</b>", SMALL), ""] + [Paragraph(f"<b>{rng(c['subtotal'])}</b>", SMALL) for c in res["levels"]])
    bt = Table(rows, colWidths=[52 * mm, 22 * mm, 34.6 * mm, 34.6 * mm, 34.6 * mm], repeatRows=1)
    bt.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.3, SAND), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("BACKGROUND", (0, 0), (-1, 0), PAPER)]))
    story += [bt, Spacer(1, 4 * mm)]
    inc = Table([[Paragraph("<b>Included</b>", BODY), Paragraph("<b>Not included</b>", BODY)],
                 [Paragraph("<br/>".join(f"• {x}" for x in res["included"]), SMALL), Paragraph("<br/>".join(f"• {x}" for x in res["not_included"]), SMALL)]],
                colWidths=[89 * mm, 89 * mm])
    inc.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOX", (0, 0), (-1, -1), 0.4, SAND)]))
    story += [inc, Spacer(1, 5 * mm), Paragraph(f"<b>{DISCLAIMER}</b>", S("d", size=10, color=BRASS)),
              Paragraph("Rates are per the VV Interio rate book version shown above. Totals are rounded to the nearest ₹1,000.", SMALL)]

    def frame(c, d):
        c.saveState()
        c.setFont("VVSans", 7)
        c.setFillColor(colors.HexColor("#6B6B6B"))
        c.drawString(16 * mm, 9 * mm, f"VV Interio · {e['ref']} · {DISCLAIMER}")
        c.drawRightString(194 * mm, 9 * mm, f"Page {d.page}")
        c.restoreState()
    from reportlab.lib.utils import ImageReader
    from brand import logo_png_sync
    logo = ImageReader(io.BytesIO(logo_png_sync("light")))
    lw, lh = logo.getSize()

    def first(c, d):
        frame(c, d)
        w = 58 * mm
        c.drawImage(logo, 16 * mm, 297 * mm - 12 * mm - w * lh / lw, width=w, height=w * lh / lw, mask="auto")
    doc.build(story, onFirstPage=first, onLaterPages=frame)
    return buf.getvalue()
