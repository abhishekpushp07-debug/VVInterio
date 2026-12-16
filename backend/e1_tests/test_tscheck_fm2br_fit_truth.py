# FM2b-R fit truth: no Similar look / generated picture under exact fits; small 8'3" bedroom never shows queen/king.
import re
from fm2_lock import fm2_serial  # noqa: F401,E402  (autouse: FM2 suites run one at a time across xdist workers)

OWNER3 = "34cc6ad467dd"


def test_fit_truth_owner3(owner):
    r = owner.get(f"/fit/layouts/{OWNER3}")
    assert r.status_code == 200, r.text
    rooms = r.json()["rooms"]
    small = [rm for rm in rooms if rm["kind"] == "bedroom" and rm["size"].startswith("8′3″")]
    assert small, [rm["size"] for rm in rooms]
    for rm in small:
        for c in rm["categories"]:
            if c["category"] != "Beds":
                continue
            for o in c["options"]:
                txt = " ".join(str(o.get(k) or "") for k in ("type", "caption", "spec"))
                assert not re.search(r"queen|king", txt, re.I), txt
    for rm in rooms:
        for c in rm["categories"]:
            assert len(c["options"]) <= 10, (rm["name"], c["category"], len(c["options"]))
            for o in c["options"]:
                if o.get("source") == "Similar look":
                    assert o.get("label") == "Similar look — sized for your room"
                    assert not str(o.get("caption", "")).lower().startswith("exact"), o["caption"]
