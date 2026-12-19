from conftest import BASE
import httpx, random

U = {"shape": "u", "walls": {"a": 10, "b": 8, "c": 8}, "loft": True, "tall_units": 1, "city": "pune"}

def test_save_share_pdf_send_enquiry(owner, consultant, designer):
    r = httpx.post(f"{BASE}/public/estimates", json={"flow": "kitchen", "inputs": U}, timeout=60)
    assert r.status_code == 200, r.text
    e = r.json(); assert e["ref"].startswith("EST-2026-") and len(e["ref"]) == 15
    g = httpx.get(f"{BASE}/public/estimates/{e['token']}", timeout=30).json()
    assert [(c["key"],c["total"]) for c in g["result"]["levels"]] == [(c["key"],c["total"]) for c in e["result"]["levels"]]
    nf = httpx.get(f"{BASE}/public/estimates/tscheck-nope", timeout=30)
    assert nf.status_code == 404 and "This estimate link is not available" in nf.text
    pdf = httpx.get(f"{BASE}/public/estimates/{e['token']}/pdf", timeout=60)
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    mail = f"tscheck-{random.randint(1000,9999)}@example.com"
    assert httpx.post(f"{BASE}/public/estimates/{e['token']}/send", json={"email": mail}, timeout=30).status_code == 200
    ob = owner.get("/outbox").text
    assert mail in ob
    bad = httpx.post(f"{BASE}/public/enquiries", json={"name": "tscheck", "phone": "12345", "city": "Pune"}, timeout=30)
    assert bad.status_code == 400 and "Enter a valid 10-digit mobile number" in bad.text
    ph = "9" + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))
    body = {"name": "tscheck-enq", "phone": ph, "city": "Pune", "estimate_token": e["token"]}
    a = httpx.post(f"{BASE}/public/enquiries", json=body, timeout=30); b = httpx.post(f"{BASE}/public/enquiries", json=body, timeout=30)
    assert a.json()["message"] == "Thank you — our designer will call you within one working day"
    assert b.json().get("duplicate") is True
    lst = consultant.get("/enquiries").json()["enquiries"]
    mine = [x for x in lst if x["phone"].endswith(ph[-4:]) and x.get("name") == "tscheck-enq"]
    assert len(mine) >= 1 and mine[0]["phone"].startswith("••") and "IST" in mine[0]["created_label"]
    assert designer.get("/enquiries").status_code == 403

def test_staff_revisions(consultant):
    ph = "9" + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))
    r = consultant.post("/estimates", json={"flow": "wardrobe", "inputs": {"width": 8}, "enquiry": {"name": "tscheck-staff", "phone": ph, "city": "Pune"}})
    assert r.status_code == 200, r.text
    u = consultant.put(f"/estimates/{r.json()['id']}", json={"inputs": {"width": 10}}).json()
    assert len(u["revisions"]) == 2 and u["enquiry"]["phone"].endswith(ph[-4:]) and ph not in str(u)

def test_rate_book_guards(owner, consultant):
    cur = owner.get("/rates").json()
    assert "ceiling" in cur["data"]
    assert consultant.put("/rates", json={"data": cur["data"]}).status_code == 403
    import copy; bad = copy.deepcopy(cur["data"]); bad["kitchen"]["shutter"]["modern"]["low"] = 99999999
    br = owner.put("/rates", json={"data": bad})
    assert br.status_code == 400 and "Low rate must not exceed high rate" in br.text
    assert httpx.get(f"{BASE}/public/rates").json()["version"] == cur["version"]
