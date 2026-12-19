# CUS2 — Deal, manual payments with optional GST, receipts (atomic numbers, frozen PDFs), agreement versions, owner settings, access
import io
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor

import pymupdf
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
NS = os.environ.get("CUS2_NS", f"tscheck-cus2-{int(time.time()) % 100000}")
PW = "VVstudio#2026"
S = {}
API = f"{BASE_URL}/api/cus2"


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
def consultant():
    return login("consultant@vvinterio.test")


@pytest.fixture(scope="module")
def sm():
    return login("sales.manager@vvinterio.test")


@pytest.fixture(scope="module")
def designer():
    return login("designer@vvinterio.test")


@pytest.fixture(scope="module")
def frontdesk():
    return login("frontdesk@vvinterio.test")


def mobile():
    return str(random.SystemRandom().choice([6, 7, 8, 9])) + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))


def num(no):
    return int(no.rsplit("-", 1)[1])


DEFAULT_MS = [{"name": "Booking", "pct": 10}, {"name": "Design sign-off", "pct": 40}, {"name": "Material at site", "pct": 40}, {"name": "Handover", "pct": 10}]


class TestCUS2:
    # --- health
    def test_health(self):
        assert requests.get(f"{BASE_URL}/api/health").status_code == 200
        r = requests.get(f"{BASE_URL}/api/openapi.json")
        assert r.status_code == 200 and "/api/cus2/settings" in r.json()["paths"]

    def test_make_families(self, owner):
        for k in ("fam", "fam2"):
            r = owner.post(f"{BASE_URL}/api/families", json={"name": f"{NS} {k}", "mobile": mobile(), "consent": True})
            assert r.status_code in (200, 201), r.text
            S[k] = r.json().get("id") or r.json().get("family", {}).get("id")
            assert S[k]
        S["settings_before"] = owner.get(f"{API}/settings").json()
        print("settings before:", {k: S["settings_before"].get(k) for k in ("legal_name", "receipt_prefix", "milestones")})

    # --- access
    def test_access_forbidden_designer_frontdesk(self, designer, frontdesk):
        fid = S["fam"]
        for who, s in (("designer", designer), ("frontdesk", frontdesk)):
            calls = [s.get(f"{API}/settings"), s.put(f"{API}/settings", json={}), s.get(f"{API}/summary"), s.get(f"{API}/families/{fid}/money"),
                     s.put(f"{API}/families/{fid}/deal", json={"value": 1}), s.post(f"{API}/families/{fid}/payments", json={}),
                     s.post(f"{API}/families/{fid}/agreements"), s.post(f"{API}/payments/x/cancel", json={"reason": "abc"}),
                     s.get(f"{API}/payments/x/receipt.pdf"), s.get(f"{API}/agreements/x/pdf"), s.patch(f"{API}/agreements/x", json={}),
                     s.post(f"{API}/agreements/x/send")]
            codes = [c.status_code for c in calls]
            print(who, codes)
            assert all(c == 403 for c in codes), f"{who}: {codes}"

    def test_access_consultant_and_sm(self, consultant, sm):
        for s in (consultant, sm):
            assert s.get(f"{API}/settings").status_code == 200
            assert s.get(f"{API}/summary").status_code == 200
            assert s.get(f"{API}/families/{S['fam']}/money").status_code == 200
            r = s.put(f"{API}/settings", json={**S["settings_before"]})
            assert r.status_code == 403, r.status_code

    # --- deal
    def test_money_no_deal(self, owner):
        v = owner.get(f"{API}/families/{S['fam']}/money").json()
        assert v["deal"] is None and v["paid"] == 0 and v["payments"] == []
        assert [(m["name"], m["pct"]) for m in v["default_milestones"]] == [(m["name"], m["pct"]) for m in DEFAULT_MS]
        assert v["modes"] == ["Cash", "UPI", "Bank transfer", "Cheque", "Card"]
        r = owner.post(f"{API}/families/{S['fam']}/agreements")
        assert r.status_code == 400 and "deal" in r.text.lower()
        r = owner.post(f"{API}/families/{S['fam']}/payments", json={"date": "2026-12-01", "amount": 10, "mode": "UPI", "received_by": "x"})
        assert r.status_code == 400

    @pytest.mark.parametrize("body", [{"value": -1}, {"value": 100, "discount": 200}, {"value": 100, "discount": -1}, {"value": 100, "gst_pct": 29},
                                      {"value": 100, "gst": 50}, {"value": 100, "gst": -5}])
    def test_deal_invalid(self, owner, body):
        r = owner.put(f"{API}/families/{S['fam']}/deal", json=body)
        assert r.status_code == 400, (body, r.status_code, r.text)
        assert "Check this amount" in r.text

    def test_deal_huge_value_not_500(self, owner):
        r = owner.put(f"{API}/families/{S['fam2']}/deal", json={"value": 1e30})
        print("huge value:", r.status_code, r.text[:150])
        S["huge"] = r.status_code
        r2 = owner.put(f"{API}/families/{S['fam2']}/deal", json={"value": 1e17})
        print("1e17 value:", r2.status_code, r2.text[:150])
        S["huge17"] = r2.status_code
        assert r.status_code < 500 and r2.status_code < 500

    def test_deal_both_gst_amount_wins(self, owner):
        r = owner.put(f"{API}/families/{S['fam2']}/deal", json={"value": 1000, "gst_pct": 18, "gst": 50, "milestones": DEFAULT_MS})
        assert r.status_code == 200, r.text
        d = r.json()["deal"]
        assert d["gst"] == 5000 and d["gst_pct"] == 5.0 and d["total"] == 105000

    def test_deal_rounding_half_up(self, owner):
        r = owner.put(f"{API}/families/{S['fam2']}/deal", json={"value": 0.005, "milestones": [{"name": "All", "pct": 100}]})
        assert r.status_code == 200, r.text
        assert r.json()["deal"]["value"] == 1
        r = owner.put(f"{API}/families/{S['fam2']}/deal", json={"value": 2.345, "milestones": [{"name": "All", "pct": 100}]})
        assert r.json()["deal"]["value"] == 235

    def test_deal_save(self, owner):
        body = {"value": 1000000, "discount": 50000, "gst_pct": 18, "scope": f"{NS} scope", "milestones": [{**m, "due": "2026-01-10" if i == 0 else None} for i, m in enumerate(DEFAULT_MS)]}
        r = owner.put(f"{API}/families/{S['fam']}/deal", json=body)
        assert r.status_code == 200, r.text
        v = r.json()
        d = v["deal"]
        assert d["value"] == 100000000 and d["discount"] == 5000000 and d["gst"] == 17100000 and d["gst_pct"] == 18.0
        assert d["total"] == 112100000 and v["total"] == 112100000 and v["balance"] == 112100000
        assert [m["amount"] for m in d["milestones"]] == [11210000, 44840000, 44840000, 11210000]
        assert d["plan_sum"] == d["total"]
        assert d["milestones"][0]["overdue"] is True and d["milestones"][1]["overdue"] is False
        assert len(d["history"]) == 1
        S["ms"] = {m["name"]: m["id"] for m in d["milestones"]}
        # GET persists
        g = owner.get(f"{API}/families/{S['fam']}/money").json()
        assert g["deal"]["total"] == 112100000 and g["deal"]["scope"] == f"{NS} scope"

    def test_deal_plan_mismatch_allowed(self, owner):
        r = owner.put(f"{API}/families/{S['fam2']}/deal", json={"value": 1000, "milestones": [{"name": "A", "pct": 50}, {"name": "B", "amount": 100}]})
        assert r.status_code == 200
        d = r.json()["deal"]
        assert d["plan_sum"] == 60000 and d["total"] == 100000

    # --- payments
    def test_payment_record(self, owner):
        r = owner.post(f"{API}/families/{S['fam']}/payments", json={"date": "2026-12-01", "amount": 112100, "mode": "UPI", "reference": "UTR123", "received_by": "Meera",
                                                                    "milestone_id": S["ms"]["Booking"], "gst_pct": 18, "note": "booking"})
        assert r.status_code == 200, r.text
        v = r.json()
        assert v["receipt_no"].startswith("VV-R-2026-") and len(v["receipt_no"].rsplit("-", 1)[1]) == 4
        S["p1"], S["p1no"] = v["id"], v["receipt_no"]
        assert v["paid"] == 11210000 and v["balance"] == 112100000 - 11210000
        bk = next(m for m in v["deal"]["milestones"] if m["name"] == "Booking")
        assert bk["paid"] == 11210000 and bk["due_left"] == 0 and bk["overdue"] is False
        p = next(x for x in v["payments"] if x["id"] == S["p1"])
        # CTO decision: payment GST is INCLUSIVE (supersedes "on top"): ₹1,12,100 @ 18% → GST ₹17,100, taxable ₹95,000
        assert p["gst"] == 1710000 and p["taxable"] == 9500000 and p["status"] == "Received" and "pdf_path" not in p
        print("first receipt:", S["p1no"])

    def test_payment_validation(self, owner):
        base = {"date": "2026-12-01", "amount": 10, "mode": "UPI", "received_by": "Meera"}
        assert owner.post(f"{API}/families/{S['fam']}/payments", json={**base, "amount": 0}).status_code == 400
        assert owner.post(f"{API}/families/{S['fam']}/payments", json={**base, "amount": -5}).status_code == 400
        assert owner.post(f"{API}/families/{S['fam']}/payments", json={**base, "mode": "Bitcoin"}).status_code == 400
        assert owner.post(f"{API}/families/{S['fam']}/payments", json={**base, "milestone_id": "nope"}).status_code == 400
        assert owner.post(f"{API}/families/{S['fam']}/payments", json={**base, "gst_pct": 40}).status_code == 400

    def test_payment_over_balance(self, owner):
        v = owner.get(f"{API}/families/{S['fam']}/money").json()
        over = v["balance"] / 100 + 5000
        r = owner.post(f"{API}/families/{S['fam']}/payments", json={"date": "2026-12-01", "amount": over, "mode": "Cash", "received_by": "Meera"})
        assert r.status_code == 409, r.text
        assert "₹5,000 more than the balance" in r.text and '"over"' in r.text
        assert owner.get(f"{API}/families/{S['fam']}/money").json()["paid"] == v["paid"]  # nothing recorded

    def test_payments_concurrent_distinct(self, owner):
        def post(_):
            return owner.post(f"{API}/families/{S['fam']}/payments", json={"date": "2026-12-02", "amount": 1000, "mode": "Cash", "received_by": "Meera",
                                                                         "milestone_id": S["ms"]["Design sign-off"]})
        with ThreadPoolExecutor(5) as ex:
            res = list(ex.map(post, range(5)))
        assert all(r.status_code == 200 for r in res), [r.text[:100] for r in res]
        nos = sorted(num(r.json()["receipt_no"]) for r in res)
        print("concurrent:", nos)
        assert len(set(nos)) == 5 and nos == list(range(nos[0], nos[0] + 5))
        assert nos[0] > num(S["p1no"])
        S["conc"] = [r.json()["id"] for r in res]

    def test_receipt_pdf_identical(self, owner):
        a = owner.get(f"{API}/payments/{S['p1']}/receipt.pdf")
        b = owner.get(f"{API}/payments/{S['p1']}/receipt.pdf")
        assert a.status_code == 200 and a.headers["content-type"] == "application/pdf"
        assert a.content == b.content and a.content[:4] == b"%PDF"
        text = "".join(p.get_text() for p in pymupdf.open("pdf", a.content))
        print(text[:600])
        assert S["p1no"] in text and "₹1,12,100" in text
        assert "Rupees one lakh twelve thousand one hundred only" in text
        assert "VV Interio" in text and "UTR123" in text and "GST @ 18% (included)" in text and "Taxable value" in text

    def test_cancel(self, owner):
        assert owner.post(f"{API}/payments/{S['p1']}/cancel", json={"reason": ""}).status_code == 422
        before = owner.get(f"{API}/families/{S['fam']}/money").json()["paid"]
        r = owner.post(f"{API}/payments/{S['p1']}/cancel", json={"reason": f"{NS} wrong amount"})
        assert r.status_code == 200, r.text
        v = r.json()
        p = next(x for x in v["payments"] if x["id"] == S["p1"])
        assert p["status"] == "Cancelled" and p["cancel_reason"] == f"{NS} wrong amount"
        assert v["paid"] == before - 11210000
        assert next(m for m in v["deal"]["milestones"] if m["name"] == "Booking")["paid"] == 0
        assert owner.post(f"{API}/payments/{S['p1']}/cancel", json={"reason": "again"}).status_code == 409
        # receipt still downloadable and number never reused
        assert owner.get(f"{API}/payments/{S['p1']}/receipt.pdf").status_code == 200
        r = owner.post(f"{API}/families/{S['fam']}/payments", json={"date": "2026-12-03", "amount": 500, "mode": "Card", "received_by": "Meera"})
        assert r.status_code == 200
        allnos = [x["receipt_no"] for x in r.json()["payments"]]
        assert len(allnos) == len(set(allnos)) and num(r.json()["receipt_no"]) > num(S["p1no"])

    def test_summary_label(self, owner, consultant):
        fams = consultant.get(f"{API}/summary").json()["families"]
        f = fams[S["fam"]]
        v = owner.get(f"{API}/families/{S['fam']}/money").json()
        assert f["paid"] == v["paid"] and f["total"] == 112100000
        assert f["label"] == "Paid ₹5,500 of ₹11,21,000", f["label"]

    # --- agreement
    def test_agreement_flow(self, owner):
        fid = S["fam"]
        r = owner.post(f"{API}/families/{fid}/agreements")
        assert r.status_code == 200, r.text
        a = r.json()
        assert a["v"] == 1 and a["status"] == "Draft" and a["scope"] == f"{NS} scope"
        S["a1"] = a["id"]
        assert owner.post(f"{API}/families/{fid}/agreements").json()["id"] == a["id"]  # draft reused
        r = owner.patch(f"{API}/agreements/{a['id']}", json={"timeline": f"{NS} 10 weeks", "extra_terms": "No smoking on site"})
        assert r.status_code == 200 and r.json()["timeline"] == f"{NS} 10 weeks"
        pv = owner.get(f"{API}/agreements/{a['id']}/pdf")
        assert pv.status_code == 200 and pv.content[:4] == b"%PDF"
        assert owner.post(f"{API}/agreements/{a['id']}/signed", files={"file": ("s.pdf", pv.content, "application/pdf")}).status_code == 409
        r = owner.post(f"{API}/agreements/{a['id']}/send")
        assert r.status_code == 200 and r.json()["status"] == "Sent"
        p1 = owner.get(f"{API}/agreements/{a['id']}/pdf").content
        p2 = owner.get(f"{API}/agreements/{a['id']}/pdf").content
        assert p1 == p2
        S["a1pdf"] = p1
        text = "".join(p.get_text() for p in pymupdf.open("pdf", p1))
        assert "version 1" in text and "₹11,21,000" in text and "No smoking on site" in text and f"{NS} 10 weeks" in text
        assert owner.patch(f"{API}/agreements/{a['id']}", json={"scope": "x"}).status_code == 409
        assert owner.post(f"{API}/agreements/{a['id']}/send").status_code == 409

    def test_agreement_signed_upload(self, owner):
        fid = S["fam"]
        r = owner.post(f"{API}/agreements/{S['a1']}/signed", files={"file": (f"{NS}-signed.pdf", S["a1pdf"], "application/pdf")})
        assert r.status_code == 200, r.text
        a = r.json()
        assert a["status"] == "Signed" and a["locked"] is True and a["signed_doc_id"]
        docs = owner.get(f"{BASE_URL}/api/cus/families/{fid}/docs")
        assert docs.status_code == 200, docs.text
        print("docs keys:", str(docs.json())[:300])
        assert a["signed_doc_id"] in docs.text and "Agreement" in docs.text
        assert owner.post(f"{API}/agreements/{S['a1']}/signed", files={"file": ("s.pdf", S["a1pdf"], "application/pdf")}).status_code == 409
        v = owner.get(f"{API}/families/{fid}/money").json()
        assert v["agreements"][0]["deal_changed"] is False

    def test_agreement_v2_after_deal_change(self, owner):
        fid = S["fam"]
        r = owner.put(f"{API}/families/{fid}/deal", json={"value": 1100000, "discount": 50000, "gst_pct": 18, "scope": f"{NS} scope",
                                                         "milestones": [{**m, "due": "2026-01-10" if i == 0 else None} for i, m in enumerate(DEFAULT_MS)]})
        assert r.status_code == 200
        v = r.json()
        assert len(v["deal"]["history"]) == 2 and v["agreements"][0]["deal_changed"] is True
        # milestone ids stay stable → payments stay attached
        assert {m["name"]: m["id"] for m in v["deal"]["milestones"]} == S["ms"]
        r = owner.post(f"{API}/families/{fid}/agreements")
        assert r.status_code == 200 and r.json()["v"] == 2 and r.json()["status"] == "Draft"
        assert owner.get(f"{API}/agreements/{S['a1']}/pdf").content == S["a1pdf"]  # v1 unchanged

    # --- settings
    def test_settings_validation(self, owner):
        b = {**S["settings_before"]}
        b = {k: b[k] for k in ("legal_name", "address", "gstin", "receipt_prefix", "milestones", "terms")}
        r = owner.put(f"{API}/settings", json={**b, "gstin": "27ABCDE1234F1Z"})  # CUS2 fix: plain field message (400)
        assert r.status_code == 400 and "GSTIN" in r.json()["error"]["message"]
        assert owner.put(f"{API}/settings", json={**b, "receipt_prefix": "VV R!"}).status_code == 422
        assert owner.put(f"{API}/settings", json={**b, "legal_name": ""}).status_code == 422
        S["settings_body"] = b

    def test_settings_prefix_and_milestones(self, owner):
        b = S["settings_body"]
        try:
            r = owner.put(f"{API}/settings", json={**b, "receipt_prefix": "tst", "gstin": "27ABCDE1234F1Z5", "milestones": [{"name": "Start", "pct": 50}, {"name": "End", "pct": 50}]})
            assert r.status_code == 200, r.text
            assert r.json()["receipt_prefix"] == "TST" and r.json()["gstin"] == "27ABCDE1234F1Z5"
            p = owner.post(f"{API}/families/{S['fam']}/payments", json={"date": "2026-12-04", "amount": 100, "mode": "Cheque", "received_by": "Meera"})
            assert p.status_code == 200 and p.json()["receipt_no"].startswith("TST-2026-")
            pdf = owner.get(f"{API}/payments/{p.json()['id']}/receipt.pdf").content
            assert "GSTIN 27ABCDE1234F1Z5" in "".join(pg.get_text() for pg in pymupdf.open("pdf", pdf))
            v = owner.get(f"{API}/families/{S['fam2']}/money").json()
            assert [m["name"] for m in v["default_milestones"]] == ["Start", "End"] and v["has_gstin"] is True
        finally:
            rr = owner.put(f"{API}/settings", json=b)
            assert rr.status_code == 200 and rr.json()["receipt_prefix"] == "VV-R"
            assert [(m["name"], m["pct"]) for m in rr.json()["milestones"]] == [(m["name"], m["pct"]) for m in DEFAULT_MS]
