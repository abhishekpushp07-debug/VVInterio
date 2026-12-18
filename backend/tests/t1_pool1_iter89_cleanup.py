# POOL1 iter89 cleanup: archive the Specific items of the UI world flat (tscheck society created by t1_pool1_iter89_world.py)
import sys

sys.path.insert(0, "/app/backend/tests")
from test_pool1_review import client, DB  # noqa: E402

O = client("owner@vvinterio.test")
res = O.get(f"/spec/flats/{sys.argv[1]}/resolved").json()
ids = {x["id"] for g in res["groups"] for r in g["rooms"] for x in r["items"]}
for i in ids:
    print(i, O.post(f"/spec/items/{i}/archive").status_code)
print("live private:", DB.spec_items.count_documents({"archived_at": None, "private": True}))
