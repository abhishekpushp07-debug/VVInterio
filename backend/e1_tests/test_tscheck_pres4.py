"""PRES4 — prices out of meeting/TV, Owner setting, new PDF covers, frozen PDFs, Pricing page + access."""
import hashlib
import json
import random
import re

import pymupdf
import pytest
from conftest import client_for

P101_FAM, P102_FAM, C1102_FAM = "64591245f038", "5e1f9f58459d", "1741ed7d2279"
P101_UNIT, P102_UNIT, C1102_UNIT = "fa5413d7c1a2", "5e1b33b4d903", "28ca4e43409d"
PRICE_RE = re.compile(r"₹|\bRs\.?\s?\d|\bINR\b|lakh|budget|price", re.I)


@pytest.fixture(scope="module")
def who():
    return {k: client_for(f"{k}@vvinterio.test") for k in
            ("owner", "sales.manager", "consultant", "designer", "publisher", "frontdesk", "estimator")}


@pytest.fixture(autouse=True)
def prices_off(who):
    yield
    who["owner"].patch("/settings/meeting-prices", json={"allowed": False})


def price_keys(x, path="", hits=None):
    hits = [] if hits is None else hits
    if isinstance(x, dict):
        for k, v in x.items():
            if re.search(r"price|budget|amount|total|range", k, re.I):
                hits.append(f"{path}.{k}")
            price_keys(v, f"{path}.{k}", hits)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            price_keys(v, f"{path}[{i}]", hits)
    elif isinstance(x, str) and "₹" in x:
        hits.append(f"{path}=₹")
    return hits


# JRN-574
def test_meeting_tv_payloads_price_free(who):
    o = who["owner"]
    s = o.post(f"/families/{P101_FAM}/present").json()
    assert "show_prices" not in s and "prices_control" not in s, s.keys()
    assert o.patch(f"/present/{s['id']}", json={"show_prices": True}).status_code == 403
    payloads = {
        "family_meeting": o.get(f"/families/{P101_FAM}", params={"meeting": "true"}).json(),
        "indesign": o.get(f"/families/{P101_FAM}/indesign", params={"theme": "minimal", "prices": "true"}).json(),
        "review": o.get(f"/families/{P101_FAM}/review").json(),
        "session": o.get(f"/present/{s['id']}").json(),
    }
    assert "price" not in payloads["review"]
    for name, p in payloads.items():
        hits = [h for h in price_keys(p) if "timeline" not in h]
        assert not hits, (name, hits[:5])


# JRN-575
def test_owner_setting(who):
    o = who["owner"]
    assert o.get("/settings/meeting-prices").json()["allowed"] is False
    assert who["consultant"].patch("/settings/meeting-prices", json={"allowed": True}).status_code == 403
    assert o.patch("/settings/meeting-prices", json={"allowed": True}).json()["allowed"] is True
    for k in ("owner", "sales.manager"):
        s = who[k].post(f"/families/{P101_FAM}/present").json()
        assert s.get("prices_control") is True and s.get("show_prices") in (False, None), (k, s.get("show_prices"))
    s = who["consultant"].post(f"/families/{P101_FAM}/present").json()
    assert "prices_control" not in s
    assert who["consultant"].patch(f"/present/{s['id']}", json={"show_prices": True}).status_code == 403
    assert o.patch("/settings/meeting-prices", json={"allowed": False}).json()["allowed"] is False
    s = who["sales.manager"].post(f"/families/{P101_FAM}/present").json()
    assert "prices_control" not in s
    assert who["sales.manager"].patch(f"/present/{s['id']}", json={"show_prices": True}).status_code == 403


# JRN-576
@pytest.mark.parametrize("unit,expect", [(P101_UNIT, "plan"), (P102_UNIT, "mirror"), (C1102_UNIT, "none")])
def test_new_pdf_cover(who, unit, expect):
    o = who["owner"]
    r = o.post("/families", json={"name": f"tscheck-pres4-{random.randint(100000, 999999)}",
                                  "mobile": f"9{random.randint(100000000, 999999999)}", "unit_id": unit})
    assert r.status_code == 200, r.text
    fid = r.json()["id"]
    v = o.get(f"/families/{fid}/customise").json()["version"]
    assert o.patch(f"/families/{fid}/selection", json={"version": v, "op": "choose", "style_id": "minimal-1"}).status_code == 200
    c = o.post(f"/families/{fid}/confirm", json={})
    assert c.status_code == 200, c.text
    data = o.get(f"/families/{fid}/selections/{c.json()['ref']}/pdf").content
    doc = pymupdf.open("pdf", data)
    text = "\n".join(p.get_text() for p in doc)
    cover = doc[0].get_text().upper().replace(" ", "")
    imgs = len(doc[0].get_images())
    print(unit, expect, "cover_imgs", imgs, repr(cover[:300]))
    assert not PRICE_RE.search(text), PRICE_RE.findall(text)[:5]
    if expect == "mirror":
        assert "MIRROROF" in cover and "2DPLAN" in cover, cover[:400]
    elif expect == "plan":
        assert "2DPLAN" in cover and "MIRROROF" not in cover, cover[:400]
    else:
        assert "2DPLAN" not in cover and "MIRROROF" not in cover, cover[:400]
    o.post(f"/families/{fid}/delete")


# JRN-577
def test_frozen_pdf_identical(who):
    # REL2: the seeded TEST P7 Demo family was deleted — the rule (a frozen PDF is byte-identical to its stored hash) on every family that has versions
    from uitest_card1_fixture import db
    n = 0
    for f in db.projects.find({"kind": "family", "sels": {"$exists": True}}, {"_id": 0, "id": 1, "sels": 1}):
        for uid, sel in (f.get("sels") or {}).items():
            for v in ((sel or {}).get("versions") or []) if isinstance(sel, dict) else []:
                if v.get("pdf_hash") and n < 6:
                    data = who["owner"].get(f"/families/{f['id']}/selections/{v['ref']}/pdf", params={"unit_id": uid}, timeout=120).content
                    assert hashlib.sha256(data).hexdigest() == v["pdf_hash"], (f["id"], v["ref"])
                    n += 1
    assert n >= 1, "no frozen selection with a stored hash"


# JRN-578/579
def test_pricing_page_data(who):
    p = who["consultant"].get(f"/families/{P101_FAM}/pricing")
    assert p.status_code == 200
    p = p.json()
    states = {x["state"] for r in p["rooms"] for x in r["items"]}
    assert {"in", "off", "custom"} <= states, states
    assert "GST extra" in p["message"] and "₹" in p["message"]
    e = who["consultant"].get(f"/families/{P101_FAM}/price").json()
    assert p["total"] == e["total"]


# JRN-580
def test_pricing_access_denied(who):
    for k in ("designer", "publisher", "frontdesk", "estimator"):
        r = who[k].get(f"/families/{P101_FAM}/pricing")
        assert r.status_code == 403 and r.json()["error"]["message"] == "Only sales staff can see prices", (k, r.text)
    for k in ("designer", "publisher", "frontdesk"):
        assert who[k].get(f"/families/{P101_FAM}/price").status_code == 403, k
        # narrative: role check must reject before any AI call
        assert who[k].post(f"/families/{P101_FAM}/price/narrative", json={}).status_code == 403, k
