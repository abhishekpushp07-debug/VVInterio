# T1 helper: make two INSP2 tscheck worlds (full + empty) and print their ids as JSON
import json
from conftest import client_for
from insp2_helpers import world

o = client_for("owner@vvinterio.test")
S = world(o)
E = world(o, wardrobe=0, ceiling=0)
print(json.dumps({"full": {k: S[k] for k in ("fam", "session", "unit", "tower_items", "project_items")}, "flats": S["flats"],
                  "empty": {k: E[k] for k in ("fam", "session", "unit")}}))
