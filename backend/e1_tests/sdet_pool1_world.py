# SDET fixture builder for POOL1 browser checks: prints JSON world (tscheck namespace only)
import json, sys
sys.path.insert(0, "/app/backend/e1_tests")
from conftest import client_for
from insp2_helpers import world
from pdf1_helpers import photo
from spec1_helpers import cat, society, up
o = client_for("owner@vvinterio.test")
w = world(o)
other = society(o, "pool-sdet-other", towers="T1", flats=("101",))
w["other_item"] = up(o, "tower", other["towers"]["T1"], cat(o, "Sofa")["id"], [("o.jpg", photo(9191, 1200, 800), "image/jpeg")], caption="tscheck sdet other sofa")["items"][0]["id"]
w["other"] = other
print("WORLD" + json.dumps(w, default=str))
