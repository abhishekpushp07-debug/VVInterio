# CUS2 retest (iteration_65): timeline leak, money docs hidden, money bounds, GST % kept on edit, agreement v2 scope / 409, GSTIN, milestone ids by name
import io
import math
import os
import random
import time

import pymupdf
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
NS = os.environ.get("CUS2_NS", f"tscheck-cus2-r{int(time.time()) % 100000}")
PW = "VVstudio#2026"
API = f"{BASE_URL}/api/cus2"
S = {}
MS = [{"name": "Booking", "pct": 10}, {"name": "Design sign-off", "pct": 40}, {"name": "Material at site", "pct": 40}, {"name": "Handover", "pct": 10}]


def login(email):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": PW})
    if r.status_code != 200:
        pytest.skip(f"login failed for {email}")
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return login("owner@vvinterio.test")


@pytest.fixture(scope="module")
def designer():
    return login("designer@vvinterio.test")


@pytest.fixture(scope="module")
def frontdesk():
    return login("frontdesk@vvinterio.test")


@pytest.fixture(scope="module")
def consultant():
    return login("consultant@vvinterio.test")


def pdf_bytes():
    d = pymupdf.open()
    d.new_page().insert_text((72, 72), "signed")
    return d.tobytes()


class TestRetest:
    def test_setup(self, owner):
        r = owner.post(f"{BASE_URL}/api/families", json={"name": f"{NS} retest", "mobile": str(random.choice([7, 8, 9])) + str(random.randint(10 ** 8, 10 ** 9 - 1)), "consent": True})
        assert r.status_code in (200, 201), r.text
        S["fid"] = r.json().get("id") or r.json()["family"]["id"]
        S["settings"] = owner.get(f"{API}/settings").json()

    # --- money bounds
    @pytest.mark.parametrize("field", ["value", "discount", "gst", "gst_pct"])
    @pytest.mark.parametrize("bad", [1e17, 1e30, "NaN", "Infinity"])
    def test_deal_bounds(self, owner, field, bad):
        body = {"value": 1000, field: bad} if field != "value" else {"value": bad}
        data = '{' + ", ".join(f'"{k}": {v if not isinstance(v, str) else v}' for k, v in body.items()) + '}'
        r = owner.put(f"{API}/families/{S['fid']}/deal", data=data, headers={"Content-Type": "application/json"})
        assert r.status_code == 400 and "Check this amount" in r.text, (field, bad, r.status_code, r.text[:200])

    @pytest.mark.parametrize("bad", ["1e17", "1e30", "NaN", "Infinity"])
    def test_payment_bounds(self, owner, bad):
        owner.put(f"{API}/families/{S['fid']}/deal", json={"value": 1000, "milestones": MS})
        for f in ("amount", "gst", "gst_pct"):
            amt = bad if f == "amount" else "10"
            extra = f', "{f}": {bad}' if f != "amount" else ""
            data = f'{{"date": "2026-12-01", "amount": {amt}, "mode": "UPI", "received_by": "TEST"{extra}, "extra": true}}'
            r = owner.post(f"{API}/families/{S['fid']}/payments", data=data, headers={"Content-Type": "application/json"})
            assert r.status_code == 400 and "Check this amount" in r.text, (f, bad, r.status_code, r.text[:200])

    def test_milestone_amount_bound(self, owner):
        r = owner.put(f"{API}/families/{S['fid']}/deal", json={"value": 1000, "milestones": [{"name": "A", "amount": 1e30}]})
        assert r.status_code == 400, r.text[:200]

    # --- GST % kept on edit
    def test_gst_pct_kept_on_edit(self, owner):
        r = owner.put(f"{API}/families/{S['fid']}/deal", json={"value": 1000000, "gst_pct": 18, "scope": "Scope A", "milestones": MS})
        assert r.status_code == 200, r.text
        d = r.json()["deal"]
        assert d["gst_pct"] == 18 and d["gst"] == 18000000 and d["gst_mode"] == "pct"
        # client edit pattern: send gst_pct only
        r = owner.put(f"{API}/families/{S['fid']}/deal", json={"value": 1100000, "gst_pct": 18, "scope": "Scope A", "milestones": MS})
        d = r.json()["deal"]
        assert d["gst_pct"] == 18 and d["gst"] == 19800000 and d["total"] == 129800000, d
        S["mids"] = {m["name"]: m["id"] for m in d["milestones"]}

    def test_gst_amount_mode(self, owner):
        r = owner.put(f"{API}/families/{S['fid']}/deal", json={"value": 1100000, "gst": 100000, "scope": "Scope A", "milestones": MS})
        d = r.json()["deal"]
        assert d["gst_mode"] == "amt" and d["gst"] == 10000000 and abs(d["gst_pct"] - 9.09) < 0.01
        r = owner.put(f"{API}/families/{S['fid']}/deal", json={"value": 1100000, "gst_pct": 18, "scope": "Scope A", "milestones": MS})
        assert r.json()["deal"]["gst_mode"] == "pct"

    # --- payments + timeline leak
    def test_payment_timeline_no_amounts(self, owner, designer, frontdesk, consultant):
        fid = S["fid"]
        r = owner.post(f"{API}/families/{fid}/payments", json={"date": "2026-12-01", "amount": 12345, "mode": "UPI", "received_by": "TEST", "milestone_id": S["mids"]["Design sign-off"]})
        assert r.status_code == 200, r.text
        S["pid"], S["rno"] = r.json()["id"], r.json()["receipt_no"]
        r = owner.post(f"{API}/families/{fid}/payments", json={"date": "2026-12-02", "amount": 500, "mode": "Cash", "received_by": "TEST"})
        S["pid2"] = r.json()["id"]
        assert owner.post(f"{API}/payments/{S['pid2']}/cancel", json={"reason": "TEST wrong"}).status_code == 200
        tl = [t["text"] for t in owner.get(f"{BASE_URL}/api/families/{fid}").json()["timeline"]]
        print("owner timeline:", tl)
        assert "Payment recorded (UPI)" in tl and "A payment was cancelled" in tl
        assert not any("₹" in t or S["rno"] in t or "12,345" in t for t in tl)
        ctl = [t["text"] for t in consultant.get(f"{BASE_URL}/api/families/{fid}").json()["timeline"]]
        assert "Payment recorded (UPI)" in ctl
        for s in (designer, frontdesk):
            r = s.get(f"{BASE_URL}/api/families/{fid}")
            assert r.status_code == 200
            txt = r.text
            tl = [t["text"] for t in r.json()["timeline"]]
            print("restricted timeline:", tl)
            assert "₹" not in txt and S["rno"] not in txt and "1234500" not in txt
            assert not any(t.startswith(("Payment", "A payment", "Deal", "Agreement version")) for t in tl), tl

    # --- milestone ids by name
    def test_milestone_reorder_remove(self, owner):
        fid = S["fid"]
        re_ms = [MS[1], MS[0], MS[3], MS[2]]
        d = owner.put(f"{API}/families/{fid}/deal", json={"value": 1100000, "gst_pct": 18, "scope": "Scope A", "milestones": re_ms}).json()["deal"]
        ids = {m["name"]: m["id"] for m in d["milestones"]}
        assert ids == S["mids"], (ids, S["mids"])
        ds = next(m for m in d["milestones"] if m["name"] == "Design sign-off")
        assert ds["paid"] == 1234500
        d = owner.put(f"{API}/families/{fid}/deal", json={"value": 1100000, "gst_pct": 18, "scope": "Scope A", "milestones": [MS[1], MS[2], MS[3]]}).json()["deal"]
        ids = {m["name"]: m["id"] for m in d["milestones"]}
        assert "Booking" not in ids and ids["Design sign-off"] == S["mids"]["Design sign-off"] and ids["Handover"] == S["mids"]["Handover"]
        assert next(m for m in d["milestones"] if m["name"] == "Design sign-off")["paid"] == 1234500
        hist = d["history"]
        plan = [c for h in hist for c in h["changes"] if c["field"] == "payment plan"]
        print("plan history:", plan[-1])
        assert isinstance(plan[-1]["old"], str) and "Booking" in plan[-1]["old"] and "%" in plan[-1]["old"]
        # restore full plan for agreement tests
        owner.put(f"{API}/families/{fid}/deal", json={"value": 1100000, "gst_pct": 18, "scope": "Scope A", "milestones": MS})

    # --- agreement versions
    def test_agreement_v2_scope_and_409(self, owner):
        fid = S["fid"]
        a = owner.post(f"{API}/families/{fid}/agreements").json()
        assert a["v"] == 1 and a["scope"] == "Scope A"
        owner.patch(f"{API}/agreements/{a['id']}", json={"scope": "Scope A edited"})
        assert owner.post(f"{API}/agreements/{a['id']}/send").status_code == 200
        r = owner.post(f"{API}/families/{fid}/agreements")
        assert r.status_code == 409 and "hasn't changed" in r.text, r.text
        # value change only → v2 keeps edited scope
        owner.put(f"{API}/families/{fid}/deal", json={"value": 1200000, "gst_pct": 18, "scope": "Scope A", "milestones": MS})
        m = owner.get(f"{API}/families/{fid}/money").json()
        assert m["agreements"][0]["deal_changed"] is True
        a2 = owner.post(f"{API}/families/{fid}/agreements").json()
        assert a2["v"] == 2 and a2["scope"] == "Scope A edited", a2["scope"]
        assert owner.post(f"{API}/agreements/{a2['id']}/send").status_code == 200
        # scope change → v3 uses the deal scope
        owner.put(f"{API}/families/{fid}/deal", json={"value": 1200000, "gst_pct": 18, "scope": "Scope B new", "milestones": MS})
        a3 = owner.post(f"{API}/families/{fid}/agreements").json()
        assert a3["v"] == 3 and a3["scope"] == "Scope B new", a3["scope"]
        assert owner.post(f"{API}/agreements/{a3['id']}/send").status_code == 200
        r = owner.post(f"{API}/agreements/{a3['id']}/signed", files={"file": ("TEST_signed.pdf", pdf_bytes(), "application/pdf")})
        assert r.status_code == 200 and r.json()["status"] == "Signed", r.text
        S["signed_doc"] = r.json()["signed_doc_id"]
        r = owner.post(f"{API}/families/{fid}/agreements")
        assert r.status_code == 409, r.text

    # --- money docs hidden
    def test_money_docs_hidden(self, owner, consultant, designer, frontdesk):
        fid, did = S["fid"], S["signed_doc"]
        for s in (owner, consultant):
            j = s.get(f"{BASE_URL}/api/cus/families/{fid}/docs").json()
            assert any(d["id"] == did and d["category"] == "Agreement" for d in j["docs"]) and "Agreement" in j["categories"]
            assert s.get(f"{BASE_URL}/api/cus/docs/{did}/file").status_code == 200
        r = owner.post(f"{BASE_URL}/api/cus/families/{fid}/docs", files={"file": ("TEST_other.pdf", pdf_bytes(), "application/pdf")}, data={"category": "Other"})
        S["other_doc"] = r.json()["id"]
        for s in (designer, frontdesk):
            j = s.get(f"{BASE_URL}/api/cus/families/{fid}/docs").json()
            assert not any(d["id"] == did for d in j["docs"] + j["deleted"])
            assert "Agreement" not in j["categories"] and "Invoices & receipts" not in j["categories"]
            assert s.get(f"{BASE_URL}/api/cus/docs/{did}/file").status_code == 404
            assert s.patch(f"{BASE_URL}/api/cus/docs/{did}", json={"category": "Other"}).status_code == 404
            assert s.post(f"{BASE_URL}/api/cus/docs/{did}/delete").status_code == 404
            for cat in ("Agreement", "Invoices & receipts"):
                assert s.patch(f"{BASE_URL}/api/cus/docs/{S['other_doc']}", json={"category": cat}).status_code == 400
                r = s.post(f"{BASE_URL}/api/cus/families/{fid}/docs", files={"file": ("TEST_x.pdf", pdf_bytes(), "application/pdf")}, data={"category": cat})
                assert r.status_code == 400, r.text

    # --- GSTIN
    def test_gstin(self, owner):
        base = {k: S["settings"][k] for k in ("legal_name", "address", "receipt_prefix", "milestones", "terms")}
        try:
            r = owner.put(f"{API}/settings", json={**base, "gstin": "27abcde1234f1z5"})
            assert r.status_code == 200 and r.json()["gstin"] == "27ABCDE1234F1Z5", r.text
            r = owner.put(f"{API}/settings", json={**base, "gstin": "27ABC-1234"})
            assert r.status_code == 400 and "GSTIN must be 15 letters or digits" in r.text and "gstin" in r.text, r.text
        finally:
            r = owner.put(f"{API}/settings", json={**base, "gstin": S["settings"].get("gstin", "")})
            assert r.status_code == 200 and r.json()["gstin"] == S["settings"].get("gstin", "")
