"""COST1 C1.4: quotation PDF (reportlab, the estimate PDF's fonts and colours). Every page: page n of N; totals block at the end."""
from xml.sax.saxutils import escape
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from pdf_estimate import BODY, BRASS, FOREST, H1, H2, SAND, SMALL, S

UNIT = {"sqft": "sq ft", "rft": "rft", "nos": "nos"}
RIGHT = S("r", alignment=2)
TERMS = ("Rates are the middle of VV Interio's rate book range for the chosen level, unless noted. Rooms marked \u201cNot measured yet\u201d use the floor-plan size "
         "and are confirmed after the site visit. GST is charged on the amount after discount. This quotation is valid for 30 days.")


def brand_head():
    """LIVE2: the full VV Interio logo (black background, kept to its 1599×1066 shape) when it is the brand; else the old wordmark."""
    import brand
    from reportlab.platypus import Image as RLImage
    b = brand._sync_db().brand.find_one({"id": "brand"}, {"_id": 0, "logo_dark": 1}) or {}
    if (b.get("logo_dark") or {}).get("vv"):
        try:
            from storage import get_object
            im = RLImage(io.BytesIO(get_object(b["logo_dark"]["path"])[0]), width=42 * mm, height=42 * mm * 1066 / 1599)
            im.hAlign = "LEFT"
            return im
        except Exception:  # noqa: BLE001
            pass
    return Paragraph("VV Interio", S("brand", font="VVSerif", size=13, color=BRASS))


def build(q, inr, family):
    title = f"VV Interio quotation {q['number']} v{q['version']}"
    def make():
        when = (q.get("sent_at") or q["created_at"])[:10]
        story = [brand_head(), Spacer(1, 3 * mm),
                 Paragraph(f"Quotation {q['number']} \u00b7 v{q['version']}", H1),
                 Paragraph(f"{escape(family)} \u00b7 Flat {q.get('flat') or ''} \u00b7 {q.get('design') or ''} \u00b7 {q['level_label']} \u00b7 "
                           f"{'Sent' if q['status'] == 'sent' else 'Draft'} {when} \u00b7 rate book v{q['rate_book_version']}", SMALL), Spacer(1, 4 * mm)]
        w = [78 * mm, 30 * mm, 30 * mm, 40 * mm]
        rooms = []
        for x in q["lines"]:
            if x["room"] not in rooms:
                rooms.append(x["room"])
        for r in rooms:
            rows = [[Paragraph("Item", SMALL), Paragraph("Quantity", RIGHT), Paragraph("Rate", RIGHT), Paragraph("Amount", RIGHT)]]
            for x in (x for x in q["lines"] if x["room"] == r):
                sub = " \u00b7 ".join(escape(t) for t in (x["category"], x["spec"]) if t) + (f" \u00b7 <b>{x['note']}</b>" if x["note"] else "") + (" \u00b7 keeping their own" if x["kind"] == "retained" else "")
                rows.append([Paragraph(f"{escape(x['item'])}<br/><font size=7.5 color='#5b6470'>{sub}</font>", BODY), Paragraph(f"{x['qty']:g} {UNIT[x['basis']]}", RIGHT),
                             Paragraph(inr(x["rate"]), RIGHT), Paragraph(inr(x["amount"]), RIGHT)])
            t = Table(rows, colWidths=w, repeatRows=1)
            t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, 0), 0.6, FOREST), ("LINEBELOW", (0, 1), (-1, -1), 0.25, SAND), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                   ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
            story += [Paragraph(escape(r), H2), t]
        tot = [["Subtotal", inr(q["subtotal"])], ["Discount", f"\u2212{inr(q['discount'])}" if q["discount"] else inr(0)], ["Taxable amount", inr(q["taxable"])],
               [f"GST {q['gst_pct']}% (after discount)", inr(q["gst"])], ["Total", inr(q["total"])]]
        tt = Table([[Paragraph(a, BODY if i < 4 else H2), Paragraph(b, RIGHT if i < 4 else S("tr", font="VVSans-Bold", size=11, leading=15, alignment=2))] for i, (a, b) in enumerate(tot)],
                   colWidths=[60 * mm, 45 * mm], hAlign="RIGHT")
        tt.setStyle(TableStyle([("LINEABOVE", (0, 4), (-1, 4), 0.8, FOREST), ("TOPPADDING", (0, 0), (-1, -1), 2)]))
        story += [Spacer(1, 6 * mm), KeepTogether([tt, Spacer(1, 6 * mm), Paragraph(TERMS, SMALL)])]
        return story

    def doc_for(out):
        return SimpleDocTemplate(out, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=16 * mm, bottomMargin=18 * mm, title=title, author="VV Interio")

    def footer(total):
        def f(c, d):
            c.saveState()
            c.setFont("VVSans", 7.5)
            c.setFillColor(colors.HexColor("#5b6470"))
            c.drawString(16 * mm, 10 * mm, f"{q['number']} v{q['version']} \u00b7 {family}")
            c.drawRightString(A4[0] - 16 * mm, 10 * mm, f"Page {d.page} of {total}")
            c.restoreState()
        return f

    first = doc_for(io.BytesIO())  # two passes: the first counts the pages, the second writes "Page n of N"
    first.build(make(), onFirstPage=footer("?"), onLaterPages=footer("?"))
    buf = io.BytesIO()
    doc_for(buf).build(make(), onFirstPage=footer(first.page), onLaterPages=footer(first.page))
    return buf.getvalue()
