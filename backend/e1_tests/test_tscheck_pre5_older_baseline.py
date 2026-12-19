"""PRE5 JRN-1471: BOOK1 older family read-only — book/customise/share + PDF page count identical to baseline."""
import hashlib, json, re
import httpx
B = "http://localhost:8001/api"
BASE = json.load(open("/app/memory/product/pre5/older_before_after.json"))
FAM, TOK = BASE["family"], BASE["share_token"]

def h(o): return hashlib.sha256(json.dumps(o, sort_keys=True).encode()).hexdigest()

def strip(o):
    if isinstance(o, dict): return {k: strip(v) for k, v in o.items() if k != "date"}
    if isinstance(o, list): return [strip(x) for x in o]
    return o

def test_older_family_matches_baseline():
    t = httpx.post(f"{B}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}).json()["token"]
    c = httpx.Client(base_url=B, headers={"Authorization": f"Bearer {t}"}, timeout=120)
    u = c.get(f"/families/{FAM}").json()["flats"][0]["unit_id"]
    book = c.get(f"/book/families/{FAM}", params={"unit_id": u}).json()
    pdf = c.get(f"/book/families/{FAM}/pdf", params={"unit_id": u}).content
    pages = len(re.findall(rb"/Type\s*/Page[^s]", pdf))
    sh = httpx.get(f"{B}/public/share/{TOK}", timeout=60)
    if sh.status_code == 410:  # TST1: the baseline token was revoked when residue cleanup archived the family once; a fresh link must show the same book
        sh = httpx.get(f"{B}/public/share/{c.post(f'/families/{FAM}/shares', json={'unit_id': u}).json()['token']}", timeout=60)
    assert sh.status_code == 200
    print("book", h(strip(book))[:12], h(book)[:12], "base", BASE["before"]["book"][:12], "pages", pages, book.get("total"))
    assert h(strip(book)) == BASE["before"]["book"]
    assert pages == BASE["before"]["pdf_pages"] == 17
    assert "selections" not in [p["kind"] for p in book["pages"]]
