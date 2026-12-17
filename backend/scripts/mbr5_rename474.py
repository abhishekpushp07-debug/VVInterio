import asyncio,sys,io,tempfile,json;sys.path.insert(0,'.')
from dotenv import load_dotenv;load_dotenv('.env')
from core import db, now_iso
import posters as P, posters_render as R
from PIL import Image, ImageChops
from playwright.async_api import async_playwright
async def m():
    await db.boards.update_one({"code":"MB-474","name":"Goan Coastal Porch"},{"$set":{"name":"Goan Coastal Dining","name_was":"Goan Coastal Porch","renamed_at":now_iso(),"renamed_by":"M5.7d"}})
    async with async_playwright() as pw:
        br=await pw.chromium.launch(executable_path=P.chrome_path(), args=R.ARGS)
        with tempfile.TemporaryDirectory() as tmp:
            res=await R.render_one(br,{"board_code":"MB-474","template":"washi","rid_suffix":"-t1","hold":"title1"},tmp)
        await br.close()
    print({k:str(v)[:120] for k,v in res.items()})
    old=await db.poster_renders.find_one({"id":"MB-474-v2-washi"}); new=await db.poster_renders.find_one({"id":"MB-474-v2-washi-t1"})
    a=Image.open(io.BytesIO(R.fetch_original(old["asset_id"]))).convert("RGB"); b=Image.open(io.BytesIO(R.fetch_original(new["asset_id"]))).convert("RGB")
    bb=ImageChops.difference(a,b).getbbox(); print("size",a.size,b.size,"diff_bbox",bb)
    x0,y0,x1,y1=bb; b.crop((max(0,x0-20),max(0,y0-20),min(b.size[0],x1+20),min(b.size[1],y1+20))).save('/tmp/c474.jpg',quality=85)
asyncio.run(m())
