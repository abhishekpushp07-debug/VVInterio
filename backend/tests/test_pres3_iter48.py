"""PRES3 extended regression (iteration 48): fit hiding, filters, on/off for every item kind, + Add fit errors,
custom photo, gaps, Selection PDF dry-run, Owner-only delete/restore family."""
import io
import os
import random
import subprocess

import pytest
import requests

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
FID = "64591245f038"  # P-101 proof family (do not leave changes)

PW = "VVstudio#2026"


def login(email):
    r = requests.post(f"{BASE}/auth/login", json={"email": email, "password": PW})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module")
def H():
    return login("owner@vvinterio.test")


@pytest.fixture(scope="module")
def HC():
    return login("consultant@vvinterio.test")


def cz(H):
    return requests.get(f"{BASE}/families/{FID}/customise", headers=H).json()


def op(H, **b):
    return requests.patch(f"{BASE}/families/{FID}/selection", headers=H, json={"version": cz(H)["version"], **b})


def opts(H, **p):
    return requests.get(f"{BASE}/families/{FID}/customise/options", headers=H, params=p)


# ---------- Options + FIT1 ----------
class TestOptionsFit:
    def test_bed01_hides_king_queen(self, H):
        d = opts(H, room_id="BED01", slot_id="bed").json()
        assert 60 <= d["hidden"] <= 90, d["hidden"]
        assert all("bed does not fit" in x["reason"] for x in d["hidden_examples"])
        assert d["seconds"] < 1.0

    def test_bed02_hides_king_only(self, H):
        d = opts(H, room_id="BED02", slot_id="bed").json()
        assert d["hidden"] > 0 and all(x["reason"].startswith("king") for x in d["hidden_examples"])

    def test_liv01_hides_sectionals(self, H):
        d = opts(H, room_id="LIV01", slot_id="sofa").json()
        assert d["hidden"] > 0 and all("sectional" in x["reason"].lower() for x in d["hidden_examples"])
        srcs = {o["source"] for o in d["matches"] + d["more"]}
        assert "Free starter library" in srcs and "VV concept design" in srcs
        assert any(o["fit"] == "tbc" for o in d["matches"] + d["more"])

    def test_fit_warning_on_design_king_bed(self, H):
        ln = next(l for r in cz(H)["rooms"] for l in r["lines"] if l["key"] == "BED01:bed")
        assert "Too big for this room" in (ln.get("fit_warning") or "")

    def test_filters(self, H):
        u = opts(H, room_id="LIV01", slot_id="sofa", level="unreviewed").json()
        assert all(not o["levels"] for o in u["matches"] + u["more"])
        full = opts(H, room_id="LIV01", slot_id="sofa").json()
        col = full["colours"][0] if isinstance(full["colours"][0], str) else full["colours"][0].get("value")
        c = opts(H, room_id="LIV01", slot_id="sofa", colour=col).json()
        assert all(col in o["colours"] for o in c["matches"] + c["more"])
        mat = full["materials"][0] if isinstance(full["materials"][0], str) else full["materials"][0].get("value")
        m = opts(H, room_id="LIV01", slot_id="sofa", material=mat).json()
        assert all(mat in o["materials"] for o in m["matches"] + m["more"])
        assert c["count"] <= full["count"] and m["count"] <= full["count"]

    def test_unknown_slot(self, H):
        assert opts(H, room_id="BED01", slot_id="nope").status_code in (400, 404)


# ---------- On/off for every item kind ----------
class TestOffToggle:
    def _roundtrip(self, H, key):
        p0 = requests.get(f"{BASE}/families/{FID}/price", headers=H).json()["total"]
        r = op(H, op="item_off", target_id=key, value="off")
        assert r.status_code == 200, r.text
        p1 = requests.get(f"{BASE}/families/{FID}/price", headers=H).json()["total"]
        r = op(H, op="item_off", target_id=key, value="on")
        assert r.status_code == 200, r.text
        p2 = requests.get(f"{BASE}/families/{FID}/price", headers=H).json()["total"]
        assert p2 == p0
        return p0, p1

    def test_touch_off(self, H):
        d = cz(H)
        t = next(x for r in d["rooms"] for x in r["touches"] if not x.get("off"))
        p0, p1 = self._roundtrip(H, t["key"])
        assert p1["high"] < p0["high"]

    def test_extra_off(self, H):
        d = cz(H)
        e = next(x for r in d["rooms"] for x in r["extras"] if not x.get("off"))
        p0, p1 = self._roundtrip(H, e["id"])
        assert p1["high"] < p0["high"]

    def test_custom_off(self, H):
        d = cz(H)
        c = next(x for r in d["rooms"] for x in r["custom"] if not x.get("off"))
        self._roundtrip(H, c["id"])

    def test_stale_version_rejected(self, H):
        v = cz(H)["version"]
        r = requests.patch(f"{BASE}/families/{FID}/selection", headers=H, json={"version": v - 1, "op": "item_off", "target_id": "BED01:bed", "value": "off"})
        assert r.status_code in (409, 400)
        assert next(l for r_ in cz(H)["rooms"] for l in r_["lines"] if l["key"] == "BED01:bed")["off"] is False


# ---------- + Add / custom ----------
class TestAddCustom:
    def test_catalogue_categories_and_fridge(self, H):
        c = requests.get(f"{BASE}/families/{FID}/catalogue", headers=H, params={"room_id": "KIT01"}).json()
        assert len(c["categories"]) > 10
        f = requests.get(f"{BASE}/families/{FID}/catalogue", headers=H, params={"room_id": "KIT01", "q": "fridge"}).json()
        assert f["count"] > 0

    def test_lib_add_too_big(self, H):
        big = opts(H, room_id="BED02", slot_id="bed").json()["hidden_examples"][0]["title"]
        mb = opts(H, room_id="MBR01", slot_id="bed").json()
        key = next((o["key"] for o in mb["matches"] + mb["more"] if o["title"] == big), None)
        if not key:
            pytest.skip("king bed not in MBR01 options")
        r = op(H, op="lib_add", room_id="BED01", item_key=key)
        assert r.status_code == 400 and "Does not fit" in r.text

    def test_custom_photo_and_items(self, H):
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGB", (40, 40), (200, 120, 60)).save(buf, "PNG")
        r = requests.post(f"{BASE}/families/{FID}/custom-photo", headers=H, files={"file": ("TEST_p.png", buf.getvalue(), "image/png")})
        assert r.status_code == 200, r.text
        aid = r.json()["asset_id"]
        bad = requests.post(f"{BASE}/families/{FID}/custom-photo", headers=H, files={"file": ("x.txt", b"hello", "text/plain")})
        assert bad.status_code == 400
        assert op(H, op="custom_add", room_id="BAL01", value="TEST_bad photo", item_key="nope").status_code == 400
        r = op(H, op="custom_add", room_id="BAL01", value="TEST_iter48 swing", note="TEST remarks", item_key=aid)
        assert r.status_code == 200, r.text
        x = next(x for r_ in cz(H)["rooms"] if r_["room_id"] == "BAL01" for x in r_["custom"] if x["name"] == "TEST_iter48 swing")
        assert x["asset_id"] == aid and x["remarks"] == "TEST remarks"
        assert op(H, op="custom_edit", target_id=x["id"], value=" ").status_code == 400
        assert op(H, op="custom_edit", target_id=x["id"], value="TEST_iter48 swing2").status_code == 200
        assert op(H, op="custom_remove", target_id=x["id"]).status_code == 200
        assert not any(y["id"] == x["id"] for r_ in cz(H)["rooms"] for y in r_["custom"])
        assert op(H, op="custom_remove", target_id=x["id"]).status_code == 404


# ---------- Review / gaps / PDF dry-run ----------
class TestReviewGapsPdf:
    def test_review_groups(self, H):
        rv = requests.get(f"{BASE}/families/{FID}/review", headers=H).json()
        n = sum(len(g["items"]) for r in rv["rooms"] for g in r["groups"])
        assert n >= 45
        assert {g["group"] for r in rv["rooms"] for g in r["groups"]} >= {"Furniture", "Storage", "Finishing touches", "Custom items"}

    def test_gaps_decor(self, H):
        g = requests.get(f"{BASE}/customise/gaps", headers=H).json()
        assert any(x["category"].startswith("Decor") and x["options"] == 0 for x in g["categories"])

    def test_carry_check(self):
        p = subprocess.run(["python", "/app/test_reports/pres3/carry_check.py", "--check"], capture_output=True, text=True, timeout=200, cwd="/app/backend")
        out = p.stdout + p.stderr
        print(out[-1500:])
        assert p.returncode == 0
        assert "wrong" in out and ("'wrong': []" in out or '"wrong": []' in out)


# ---------- Owner-only delete family ----------
class TestDeleteFamily:
    def test_delete_restore_flow(self, H, HC):
        name = f"tscheck-pres3-{random.randint(1000, 9999)}"
        mob = "9" + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))
        r = requests.post(f"{BASE}/families", headers=H, json={"name": name, "mobile": mob, "city": "Pune"})
        assert r.status_code in (200, 201), r.text
        fid = r.json().get("id") or r.json().get("family", {}).get("id")
        assert fid
        assert requests.post(f"{BASE}/families/{fid}/delete", headers=HC).status_code == 403
        assert requests.get(f"{BASE}/families-deleted", headers=HC).status_code == 403
        d = requests.post(f"{BASE}/families/{fid}/delete", headers=H)
        assert d.status_code == 200 and d.json()["ok"]
        assert requests.get(f"{BASE}/families/{fid}", headers=H).status_code == 404
        lst = requests.get(f"{BASE}/families", headers=H, params={"q": name}).json()
        assert not any(x.get("id") == fid for x in lst["families"])
        dl = requests.get(f"{BASE}/families-deleted", headers=H).json()["families"]
        assert any(x["id"] == fid for x in dl)
        assert requests.post(f"{BASE}/families/{fid}/restore", headers=HC).status_code == 403
        rs = requests.post(f"{BASE}/families/{fid}/restore", headers=H)
        assert rs.status_code == 200
        assert requests.get(f"{BASE}/families/{fid}", headers=H).status_code == 200
        assert requests.post(f"{BASE}/families/{fid}/restore", headers=H).status_code == 404
        assert requests.post(f"{BASE}/families/{fid}/delete", headers=H).status_code == 200  # leave deleted

    def test_delete_blocked_when_confirmed(self, H):
        import noflat_family  # REL3: the seeded confirmed family was deleted — a throwaway family given a confirmed version, dropped by exact id
        from pymongo import MongoClient
        import os
        fid = noflat_family.make(BASE.rsplit("/api", 1)[0], H["Authorization"].split()[1])
        MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]].projects.update_one({"id": fid}, {"$set": {"sels": {"u1": {"versions": [{"ref": "SEL-TEST-v1"}]}}}})
        try:
            r = requests.post(f"{BASE}/families/{fid}/delete", headers=H)
            if r.status_code == 200:  # safety: undo immediately
                requests.post(f"{BASE}/families/{fid}/restore", headers=H)
            assert r.status_code == 400 and "confirmed" in r.text.lower()
        finally:
            noflat_family.drop(fid)
