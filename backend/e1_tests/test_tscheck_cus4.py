import csv
import io
import re
import uuid
import zipfile
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote

import httpx
import pytest
from pymongo import MongoClient

from conftest import BASE, client_for
from cus2_helpers import mobile

NS = "tscheck-cus4t"
PAY = {"mode": "UPI", "reference": "UTR-CUS4", "received_by": "tscheck"}
DB = MongoClient("mongodb://localhost:27017")["test_database"]
CREATED = []


def today_ist():
    return (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).date()


def fam(owner, tag):
    mob = mobile()
    r = owner.post("/families", json={"name": f"{NS}-{tag}-{uuid.uuid4().hex[:6]}", "mobile": mob, "consent": True})
    assert r.status_code == 200, r.text
    j = r.json()
    fid = j.get("id") or j["family"]["id"]
    CREATED.append(fid)
    return fid, mob


def deal(owner, fid, value=200000, due=None):
    due = due or (today_ist() - timedelta(days=5)).isoformat()
    later = (today_ist() + timedelta(days=40)).isoformat()
    r = owner.put(f"/cus2/families/{fid}/deal", json={"value": value, "gst_pct": 18, "milestones": [
        {"name": "Booking", "pct": 50, "due": due}, {"name": "Final", "pct": 50, "due": later}]})
    assert r.status_code == 200, r.text


@pytest.fixture(scope="module", autouse=True)
def archive_after(owner):
    yield
    for fid in CREATED:
        owner.patch(f"/families/{fid}", json={"archived": True})


def timeline(owner, fid):
    return [t["text"] for t in owner.get(f"/families/{fid}").json().get("timeline", [])]


def test_cus3b_fifo_ist(owner):
    fid, _ = fam(owner, "fifo")
    deal(owner, fid)  # Booking = 1,18,000 overdue
    p = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=94400, date=today_ist().isoformat()))
    assert p.status_code == 200, p.text
    assert not p.json().get("milestone_id")
    m = owner.get(f"/cus2/families/{fid}/money").json()
    row = [x for x in owner.get("/cus3/collections").json()["rows"] if x["family_id"] == fid][0]
    assert row["overdue"] == 2360000, row
    s = str(m)
    assert "9440000" in s and "2360000" in s, s[:600]


def test_month_pack(owner):
    month = "2026-12"
    fid, _ = fam(owner, "pack")
    deal(owner, fid)
    p = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=1180, date="2026-12-10")).json()
    c = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=500, date="2026-12-10")).json()
    assert owner.post(f"/cus2/payments/{c['id']}/cancel", json={"reason": "tscheck"}).status_code == 200
    g0 = owner.get(f"/cus3/gst?month={month}").json()  # snapshot of receipt numbers before the pack (others may add more meanwhile)
    before = {x["receipt_no"] for x in g0["receipts"]} | {x["receipt_no"] for x in g0["cancelled"]}
    r = owner.get(f"/cus4/pack.zip?month={month}", timeout=600)
    assert r.status_code == 200, r.text[:200]
    assert f"VV-Accounts-{month}.zip" in r.headers["content-disposition"]
    z = zipfile.ZipFile(io.BytesIO(r.content))
    names = z.namelist()
    csvname = f"VV-GST-{month}.csv"
    assert csvname in names and "summary.txt" in names
    assert f"receipts/{p['receipt_no']}.pdf" in names
    assert f"cancelled/{c['receipt_no']}.pdf" in names and f"receipts/{c['receipt_no']}.pdf" not in names
    assert z.read(f"receipts/{p['receipt_no']}.pdf") == owner.get(f"/cus2/payments/{p['id']}/receipt.pdf").content
    assert z.read(f"cancelled/{c['receipt_no']}.pdf") == owner.get(f"/cus2/payments/{c['id']}/receipt.pdf").content
    # CSV identical to CSV download (rows may be added concurrently by others; compare our lines + header)
    zc = z.read(csvname).decode("utf-8").lstrip("\ufeff")
    dc = owner.get(f"/cus3/gst.csv?month={month}").text.lstrip("\ufeff")
    assert zc.splitlines()[0] == dc.splitlines()[0]
    assert p["receipt_no"] in zc
    summ = z.read("summary.txt").decode()
    inzip = {n.split("/")[1][:-4] for n in names if n.startswith(("receipts/", "cancelled/"))}
    m = re.search(r"Receipt PDFs not stored yet \(not in this pack\): (.+)", summ)
    listed = set(m.group(1).split(", ")) if m else set()  # REL3: a receipt whose PDF was never stored is named in summary.txt instead of a 500
    assert before <= inzip | listed, sorted(before - inzip - listed)[:5]  # every receipt that existed before is in the pack (or named as not stored)
    assert int(re.search(r"Receipts \(received\): (\d+)", summ).group(1)) >= len([n for n in names if n.startswith("receipts/")])
    assert int(re.search(r"see cancelled/\): (\d+)", summ).group(1)) >= len([n for n in names if n.startswith("cancelled/")])
    e = owner.get("/cus4/pack.zip?month=2001-01")
    assert e.status_code == 404 and "No receipts this month" in e.text


def test_whatsapp_reminder(owner):
    fid, mob = fam(owner, "rem")
    deal(owner, fid)
    r = owner.post(f"/cus4/families/{fid}/whatsapp/reminder", json={})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["url"].startswith(f"https://wa.me/91{mob}?text=")
    msg = unquote(j["url"].split("text=")[1])
    assert NS in msg and "Booking" in msg and "₹" in msg and "नमस्ते" in msg
    due = (today_ist() - timedelta(days=5))
    assert due.strftime("%-d %b %Y") in msg
    assert any(t.startswith("Reminder opened in WhatsApp") for t in timeline(owner, fid))


def test_receipt_share_link(owner):
    fid, mob = fam(owner, "share")
    deal(owner, fid)
    p = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=1180, date=today_ist().isoformat())).json()
    r = owner.post(f"/cus4/payments/{p['id']}/share")
    assert r.status_code == 200, r.text
    j = r.json()
    msg = unquote(j["url"].split("text=")[1])
    assert j["url"].startswith(f"https://wa.me/91{mob}") and p["receipt_no"] in msg and j["link"] in msg and "₹" in msg
    tok = j["link"].rsplit("/", 1)[1]
    pub = httpx.get(f"{BASE}/cus4/r/{tok}")  # signed out
    assert pub.status_code == 200 and pub.content == owner.get(f"/cus2/payments/{p['id']}/receipt.pdf").content
    assert httpx.get(f"{BASE}/cus4/r/{tok}x").status_code == 410
    assert any(t.startswith("Receipt shared on WhatsApp") for t in timeline(owner, fid))
    # revoke
    sid = j["share"]["id"]
    assert owner.post(f"/cus4/payments/{p['id']}/shares/{sid}/revoke").status_code == 200
    assert httpx.get(f"{BASE}/cus4/r/{tok}").status_code == 410
    # expiry (simulated on our own share row)
    tok2 = owner.post(f"/cus4/payments/{p['id']}/share").json()["link"].rsplit("/", 1)[1]
    DB.receipt_shares.update_one({"token": tok2}, {"$set": {"expires_at": "2000-01-01T00:00:00+00:00"}})
    assert httpx.get(f"{BASE}/cus4/r/{tok2}").status_code == 410
    # cancelled receipt
    tok3 = owner.post(f"/cus4/payments/{p['id']}/share").json()["link"].rsplit("/", 1)[1]
    assert owner.post(f"/cus2/payments/{p['id']}/cancel", json={"reason": "tscheck"}).status_code == 200
    assert httpx.get(f"{BASE}/cus4/r/{tok3}").status_code == 410
    assert owner.post(f"/cus4/payments/{p['id']}/share").status_code == 400
    # not listed publicly
    spec = httpx.get(f"{BASE}/openapi.json").text
    assert "/cus4/r/" not in spec
    sm = httpx.get("http://localhost:8001/sitemap.xml").text + httpx.get(f"{BASE}/sitemap.xml").text
    assert "cus4/r" not in sm


def test_no_mobile_and_roles(owner, designer, estimator):
    fid, _ = fam(owner, "nomob")
    deal(owner, fid)
    p = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=1180, date=today_ist().isoformat())).json()
    DB.projects.update_one({"id": fid}, {"$set": {"family.mobile": ""}})
    st = owner.get(f"/cus4/families/{fid}/whatsapp").json()
    assert (st["ok"], st["message"]) == (False, "Add a mobile number first")  # CUS5 adds phone_missing / reminders keys
    r = owner.post(f"/cus4/families/{fid}/whatsapp/reminder", json={})
    assert r.status_code == 400 and "Add a mobile number first" in r.text
    assert owner.post(f"/cus4/payments/{p['id']}/share").status_code == 400
    fd = client_for("frontdesk@vvinterio.test")
    for c in (designer, estimator, fd):
        assert c.get("/cus4/pack.zip?month=2026-12").status_code == 403
        assert c.post(f"/cus4/families/{fid}/whatsapp/reminder", json={}).status_code == 403
        assert c.post(f"/cus4/payments/{p['id']}/share").status_code == 403
        assert c.get(f"/cus4/payments/{p['id']}/shares").status_code == 403
        assert c.get(f"/cus4/families/{fid}/whatsapp").status_code == 403
