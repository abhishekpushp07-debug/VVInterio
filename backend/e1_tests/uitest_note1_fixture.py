"""uitest NOTE1 — standing fixture (exact IDs, no new families): the older family of the audit fixture (uitest Veena Vatika audit older family) with
a p7 Remarks text, and the VB1 Moonlight family (rooms Living room … Guest bedroom). A plain run RESTORES the clean state with the same IDs:
no NOTE1 notes / remarks lists, the older family's p7 Remarks set back to OLD_REMARK. → note1/fixture.json.  Run: python uitest_note1_fixture.py"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uitest_card1_fixture import db  # noqa: E402

FILE = "/app/memory/product/note1/fixture.json"
OLD_REMARK = "uitest p7 remark: deliver the kitchen first; parents visit in March."


def standing():
    a = json.load(open("/app/memory/product/vb1/fixture.json"))
    old = db.present_sessions.find_one({"id": "b3c7cdd5bdc3"}, {"_id": 0, "id": 1, "family_id": 1, "unit_id": 1})  # the audit fixture's older meeting
    assert old, "run uitest_audit1_fixture.py first (the older family)"
    fx = {"older": {"family": old["family_id"], "unit": old["unit_id"], "session": old["id"]},
          "vb1": {"family": a["moonlight"]["family"], "unit": a["moonlight"]["unit"], "session": a["moonlight"]["session"]}, "old_remark": OLD_REMARK}
    for k in ("older", "vb1"):
        db.sum_notes.delete_many({"family_id": fx[k]["family"], "unit_id": fx[k]["unit"]})
    o = fx["older"]
    for k in ("older", "vb1"):
        db.present_sessions.update_one({"id": fx[k]["session"]}, {"$unset": {"ended_at": "", "ended_by": ""}, "$set": {"chapter": "review"}})  # an open meeting on Summary
    db.projects.update_one({"id": o["family"]}, {"$set": {f"sels.{o['unit']}.remarks": OLD_REMARK}})
    json.dump(fx, open(FILE, "w"), indent=1)
    return fx


if __name__ == "__main__":
    print(json.dumps(standing(), indent=1))
