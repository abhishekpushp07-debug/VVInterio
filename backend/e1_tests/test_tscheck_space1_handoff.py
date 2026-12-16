# H1: handoff ZIP — Owner only, fixed file set, SHA256SUMS verify.
import hashlib
import io
import zipfile

import httpx

from conftest import BASE, client_for

FILES = {"reply_005.md", "vv_option_types.json", "vv_clearance_rules.json", "asset_card.schema.json",
         "measure_sheet.schema.json", "schema_diff.md", "sample_room_master.json", "SHA256SUMS"}


def test_handoff_zip_owner_only():
    r = client_for("owner@vvinterio.test").get("/asset1/handoff.zip")
    assert r.status_code == 200, r.text[:200]
    z = zipfile.ZipFile(io.BytesIO(r.content))
    names = {n.split("/")[-1]: n for n in z.namelist() if not n.endswith("/")}
    assert FILES <= set(names), names
    sums = z.read(names["SHA256SUMS"]).decode().split("\n")
    checked = 0
    for line in sums:
        if not line.strip():
            continue
        h, fn = line.split(None, 1)
        fn = fn.lstrip("*").strip().split("/")[-1]
        assert hashlib.sha256(z.read(names[fn])).hexdigest() == h, fn
        checked += 1
    assert checked >= len(FILES) - 1
    for e in ("designer@vvinterio.test", "consultant@vvinterio.test"):
        assert client_for(e).get("/asset1/handoff.zip").status_code == 403
    assert httpx.get(f"{BASE}/asset1/handoff.zip", timeout=30).status_code == 401
