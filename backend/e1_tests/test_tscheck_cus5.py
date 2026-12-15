import uuid
from datetime import timedelta
from urllib.parse import unquote

import httpx
import pytest

from conftest import BASE, client_for
from cus2_helpers import mobile
from test_tscheck_cus4 import PAY, DB, today_ist, deal, timeline

NS = "tscheck-cus5t"
CREATED = []


def fam(owner, tag):
    mob = mobile()
    r = owner.post("/families", json={"name": f"{NS}-{tag}-{uuid.uuid4().hex[:6]}", "mobile": mob, "consent": True})
    assert r.status_code == 200, r.text
    j = r.json()
    fid = j.get("id") or j["family"]["id"]
    CREATED.append(fid)
    return fid, mob


@pytest.fixture(scope="module", autouse=True)
def archive_after(owner):
    yield
    for fid in CREATED:
        owner.patch(f"/families/{fid}", json={"archived": True})


def settings_body(s, **kw):
    b = {k: s[k] for k in ("legal_name", "address", "gstin", "receipt_prefix", "milestones", "terms", "studio_phone", "sign_off")}
    b.update(kw)
    return b


def test_reminder_history(owner):
    fid, _ = fam(owner, "hist")
    deal(owner, fid)
    st = owner.get(f"/cus4/families/{fid}/whatsapp").json()
    assert st["reminders"] == {} and st["last_at"] is None
    assert owner.post(f"/cus4/families/{fid}/whatsapp/reminder", json={}).status_code == 200
    st = owner.get(f"/cus4/families/{fid}/whatsapp").json()
    assert len(st["reminders"]) == 1 and st["last_at"], st


def test_studio_phone_signoff(owner):
    orig = owner.get("/cus2/settings").json()
    try:
        bad = owner.put("/cus2/settings", json=settings_body(orig, studio_phone="12345"))
        assert bad.status_code in (400, 422) and "Enter a 10-digit phone number" in bad.text, bad.text
        ok = owner.put("/cus2/settings", json=settings_body(orig, studio_phone="9876501234", sign_off="tscheck-cus5t sign"))
        assert ok.status_code == 200, ok.text
        fid, _ = fam(owner, "phone")
        deal(owner, fid)
        assert owner.get(f"/cus4/families/{fid}/whatsapp").json()["phone_missing"] is False
        msg = unquote(owner.post(f"/cus4/families/{fid}/whatsapp/reminder", json={}).json()["url"].split("text=")[1])
        assert "9876501234" in msg and msg.rstrip().endswith("tscheck-cus5t sign"), msg
    finally:
        r = owner.put("/cus2/settings", json=settings_body(orig))
        assert r.status_code == 200, r.text
    after = owner.get("/cus2/settings").json()
    assert (after["studio_phone"], after["sign_off"]) == (orig["studio_phone"], orig["sign_off"])
    if not orig["studio_phone"]:
        fid2, _ = fam(owner, "nophone")
        st = owner.get(f"/cus4/families/{fid2}/whatsapp").json()
        assert "phone_missing" in st


def test_thanks(owner, designer, estimator):
    fid, mob = fam(owner, "thx")
    deal(owner, fid)
    p = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=1180, date=today_ist().isoformat())).json()
    before = owner.get(f"/cus2/payments/{p['id']}/receipt.pdf").content
    r = owner.post(f"/cus4/payments/{p['id']}/thanks")
    assert r.status_code == 200, r.text
    j = r.json()
    msg = unquote(j["url"].split("text=")[1])
    assert j["url"].startswith(f"https://wa.me/91{mob}") and "thank you" in msg.lower() and "धन्यवाद" in msg and j["link"] in msg
    assert "7 days" in msg
    tok = j["link"].rsplit("/", 1)[1]
    assert httpx.get(f"{BASE}/cus4/r/{tok}").content == before
    assert any(t.startswith("Thank-you opened on WhatsApp") for t in timeline(owner, fid))
    assert owner.post(f"/cus4/payments/{p['id']}/shares/{j['share']['id']}/revoke").status_code == 200
    assert httpx.get(f"{BASE}/cus4/r/{tok}").status_code == 410
    assert owner.get(f"/cus2/payments/{p['id']}/receipt.pdf").content == before
    fd = client_for("frontdesk@vvinterio.test")
    for c in (designer, estimator, fd):
        assert c.post(f"/cus4/payments/{p['id']}/thanks").status_code == 403
        assert c.get(f"/cus4/families/{fid}/whatsapp").status_code == 403
