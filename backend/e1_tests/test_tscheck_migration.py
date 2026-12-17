import os
import shutil

SRC = next((p for p in (f"/app/.vv_local/vv_source/VV-Interio_Interactive-Whole-Flat-Catalogue.html", f"/opt/vv_source/VV-Interio_Interactive-Whole-Flat-Catalogue.html") if __import__("os").path.exists(p)), f"/opt/vv_source/VV-Interio_Interactive-Whole-Flat-Catalogue.html")  # Q2


def test_dry_run_totals(owner):
    r = owner.post("/imports/wholeflat/dry-run", json={})
    assert r.status_code == 200, r.text
    t = r.json()["totals"]
    assert (t["families"], t["items"], t["images"]) == (46, 1536, 3605)
    assert r.json()["source"]["matches_manifest"] is True


def test_changed_digest_refused(owner):
    dst = "/tmp/tscheck-migration-copy.html"
    if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(SRC):
        shutil.copyfile(SRC, dst)
        with open(dst, "r+b") as f:
            f.seek(100)
            b = f.read(1)
            f.seek(100)
            f.write(bytes([(b[0] ^ 1)]))
    r = owner.post("/imports/wholeflat/dry-run", json={"source_path": dst})
    assert r.status_code == 409, r.text
    assert "Source file does not match the manifest" in r.text


def test_sofas1_fields(owner):
    it = owner.get("/library/items/sofas:1").json()
    assert it["title"] == "Modern Bouclé Accent Armchair"
    assert it["status"] == "unreviewed" and it["theme"] == "unassigned" and it["audience"] == "private"


def test_checklist_and_ceiling(owner):
    g = owner.get("/library/checklist").json()["groups"]
    assert len(g) == 14 and sum(len(x["lines"]) for x in g) == 50
    fams = owner.get("/library/families").json()["families"]
    assert any("ceiling" in f["name"].lower() for f in fams)
    imps = owner.get("/imports").json()
    assert imps["latest"]["wholeflat"] and imps["latest"]["ceiling"]
