import io, os, sys
sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
from pymongo import MongoClient
from PIL import Image, ImageDraw
from storage import get_object

d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
codes = sys.argv[1].split(",")
tiles = []
for code in codes:
    b = d.boards.find_one({"code": code}, {"_id": 0})
    for i in b["images"]:
        if i["status"] != "ready":
            continue
        a = d.assets.find_one({"id": i["asset_id"]}, {"_id": 0, "variants": 1})
        im = Image.open(io.BytesIO(get_object(a["variants"]["thumb"]["path"])[0])).convert("RGB")
        im.thumbnail((240, 240))
        c = Image.new("RGB", (240, 256), "white"); c.paste(im, ((240 - im.width) // 2, 0))
        ImageDraw.Draw(c).text((4, 242), f"{code} {i['slot']}", fill="black")
        tiles.append(c)
cols = 10
rows = (len(tiles) + cols - 1) // cols
s = Image.new("RGB", (cols * 240, max(1, rows) * 256), "white")
for k, t in enumerate(tiles):
    s.paste(t, ((k % cols) * 240, (k // cols) * 256))
s.save(sys.argv[2], quality=80)
print(len(tiles))
