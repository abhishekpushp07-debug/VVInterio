"""FM2 JRN-617 — Most needed ranked; render kit ZIP (prompt+sketch+grey-box+code); 20 kit-coded files land on the right options."""
import io
import zipfile
from fm2_helpers import DB, OWNER_L, jpg
from fm2_lock import fm2_serial  # noqa: F401,E402  (autouse: FM2 suites run one at a time across xdist workers)


def test_needed_ranked(owner):
    r = owner.get("/fm2/needed", timeout=120)
    assert r.status_code == 200, r.text
    rows = r.json()["needed"]
    assert rows and all(x["empty"] and x["kit"] for x in rows)
    k = [(-x["flats"], -x["meetings"]) for x in rows]
    assert k == sorted(k)


def test_kit_zip_and_bulk_drop_20(owner, designer, suffix):
    r = owner.get(f"/fm2/layouts/{OWNER_L}/kit.zip", timeout=180)
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"
    z = zipfile.ZipFile(io.BytesIO(r.content))
    names = set(z.namelist())
    assert "README.txt" in names
    folders = sorted({n.split("/")[0] for n in names if "/" in n})
    assert len(folders) >= 20
    readme = z.read("README.txt").decode()
    for f in folders:
        assert {f"{f}/prompt.txt", f"{f}/sketch.png", f"{f}/greybox.png"} <= names, f
        assert z.read(f"{f}/sketch.png")[:4] == b"\x89PNG" and z.read(f"{f}/greybox.png")[:4] == b"\x89PNG"
        assert f.split("_")[0] in readme
    kits = [f.split("_")[0] for f in folders[:20]]
    files = [("files", (f"tscheck-{suffix}_{k}_v1.jpg", jpg(), "image/jpeg")) for k in kits]
    files.append(("files", (f"tscheck-{suffix}-nocode.jpg", jpg("grey"), "image/jpeg")))
    b = designer.post("/fm2/bulk-drop", files=files, timeout=600)
    assert b.status_code == 200, b.text
    out = b.json()
    try:
        assert len(out["placed"]) == 20, out
        assert {p["kit"] for p in out["placed"]} == set(kits)
        assert [m["file"] for m in out["missed"]] == [f"tscheck-{suffix}-nocode.jpg"]
        # each landed on the option whose kit code was in its file name
        for p in out["placed"]:
            folder = next(f for f in folders if f.startswith(p["kit"]))
            _, room, *cat, num = folder.split("_")  # e.g. K012562_Bedroom1_Beds_1 → own-bed1-beds-1
            assert p["oid"].endswith(f"-{num}") and f"-{cat[0].lower().replace('-', '')}-" in p["oid"], (p, folder)
    finally:
        for p in out.get("placed", []):
            DB.eng0_pictures.update_one({"id": p["picture_id"]}, {"$set": {"archived": True, "archived_by": "tscheck fm2"}})
