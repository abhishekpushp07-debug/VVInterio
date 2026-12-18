# CAT1 C1.16 (narrow ignore, named fit styles) + C1.17 (category coverage) read-only probes
import os, re, json, pytest, requests

BASE = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE:
    for l in open("/app/frontend/.env"):
        if l.startswith("REACT_APP_BACKEND_URL="):
            BASE = l.split("=", 1)[1].strip()
BASE = BASE.rstrip("/")
PW = "VVstudio#2026"
PAT = re.compile(r"^(minimal|modern|royal|general)-\d+$")


def sess(email):
    s = requests.Session()
    r = s.post(f"{BASE}/api/auth/login", json={"email": email, "password": PW}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login {email} {r.status_code}")
    s.headers["Authorization"] = f"Bearer {r.json().get('token')}"
    return s


@pytest.fixture(scope="module")
def owner():
    return sess("owner@vvinterio.test")


def _list(j, *keys):
    if isinstance(j, list):
        return j
    if "groups" in j and "tags" in keys:
        return [t for g in j["groups"] for t in g.get("tags", [])]
    for k in keys:
        if isinstance(j.get(k), list):
            return j[k]
    return []


def test_ignored_14(owner):
    r = owner.get(f"{BASE}/api/tags/ignored", timeout=30)
    assert r.status_code == 200, r.text[:300]
    items = _list(r.json(), "items", "values", "ignored")
    vals = [i.get("value") if isinstance(i, dict) else i for i in items]
    print("ignored:", vals)
    assert len(vals) == 15  # iteration_83: minimal-1 is a design id too
    assert all(PAT.match(str(v)) for v in vals)


STYLES = {"Sage & Stone": "sage stone", "Neutral Minimalism": "neutral minimal", "Modern Monochrome": "monochrome",
          "Contemporary Indian": "indian contemporary", "Luxury New Deco": "new deco", "Indo Boho": "indo boho",
          "Chettinad Heritage": "chettinad"}


def test_styles_with_aliases(owner):
    r = owner.get(f"{BASE}/api/tags", params={"group": "styles"}, timeout=30)
    assert r.status_code == 200
    tags = _list(r.json(), "items", "tags")
    by = {t.get("name"): t for t in tags}
    missing = [n for n in STYLES if n not in by]
    assert not missing, missing
    for n, a in STYLES.items():
        al = [str(x).lower().replace("-", " ") for x in (by[n].get("aliases") or [])]
        assert a in al, (n, by[n].get("aliases"))


def test_search_indo_boho(owner):
    r = owner.get(f"{BASE}/api/tags", params={"q": "indo boho"}, timeout=30)
    assert r.status_code == 200
    names = [t.get("name") for t in _list(r.json(), "items", "tags")]
    assert "Indo Boho" in names, names


def test_unmapped_lists_leftovers(owner):
    r = owner.get(f"{BASE}/api/tags/unmapped", timeout=30)
    assert r.status_code == 200
    items = _list(r.json(), "items", "values", "unmapped")
    blob = json.dumps(items).lower()
    print("unmapped n=", len(items))
    assert len(items) == 20
    for v in ["studio", "balcony", "coffee", "chair", "consoles", "ottoman", "builtinbench", "bedside", "benches",
              "bathvanity", "bathmirror", "bathlinen", "upholstery", "picture", "pano", "document"]:
        assert f'"{v}"' in blob, v
    # nothing hidden: no unmapped value matches the ignore pattern and none of the leftovers is in ignored
    ig = json.dumps(owner.get(f"{BASE}/api/tags/ignored", timeout=30).json()).lower()
    assert '"studio"' not in ig and '"picture"' not in ig


def test_migration_report():
    r = json.load(open("/app/memory/product/cat1/migration_report.json"))
    assert r["guard"]["changed"] == []
    assert len(r["guard"]["collections"]) == 16
    assert "items" in r["guard"]["collections"] and "asset_cards" in r["guard"]["collections"]
    assert r["boards_with_category"]["boards"] == 423
    assert 330 <= r["boards_with_category"]["with_any"] <= 370
    assert "Wardrobe" in r["category_coverage"]


EXPECT = {"Crockery": 230, "False ceiling": 163, "TV unit": 134, "Sofa": 121, "Wardrobe": 116, "Bed": 68}


def _cat_counts(j):
    c = (j.get("counts") or {}).get("category")
    out = {}
    if isinstance(c, dict):
        for k, v in c.items():
            out[k] = v
    elif isinstance(c, list):
        for e in c:
            out[e.get("name") or e.get("label") or e.get("id")] = e
    return out


def test_boards_category_facet_and_filter(owner):
    r = owner.get(f"{BASE}/api/inspiration/boards", timeout=60)
    assert r.status_code == 200
    j = r.json()
    cc = _cat_counts(j)
    print("category counts raw:", json.dumps((j.get("counts") or {}).get("category"))[:1500])
    # resolve name -> (id,count)
    tags = _list(owner.get(f"{BASE}/api/tags", params={"group": "categories"}, timeout=30).json(), "items", "tags")
    if not tags:
        tags = _list(owner.get(f"{BASE}/api/tags", timeout=30).json(), "items", "tags")
    name2id = {t["name"]: t["id"] for t in tags if t.get("name") in EXPECT}
    got = {}
    for n, exp in EXPECT.items():
        tid = name2id.get(n)
        v = cc.get(tid) if tid in cc else cc.get(n)
        if isinstance(v, dict):
            v = v.get("count") or v.get("n")
        got[n] = v
    print("facet:", got)
    for n, exp in EXPECT.items():
        assert got[n] is not None and abs(got[n] - exp) <= exp * 0.1, (n, got[n])
    wid = name2id["Wardrobe"]
    r2 = owner.get(f"{BASE}/api/inspiration/boards", params={"category": wid}, timeout=60)
    assert r2.status_code == 200
    j2 = r2.json()
    total = j2.get("total") if j2.get("total") is not None else len(_list(j2, "items", "boards"))
    print("wardrobe filter total:", total, "keys", list(j2.keys()))
    assert total == got["Wardrobe"]
