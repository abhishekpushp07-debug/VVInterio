# SIM1 helper: print meeting media (plans/films/tours) for given unit ids using backend functions (read-only)
import asyncio
import json
import sys

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import meetings  # noqa: E402
import fm1  # noqa: E402


async def main(ids):
    out = {}
    for u in ids:
        out[u] = {"plans": await meetings.plans_for("none", u), "films": len(await meetings.films_for_unit(u)), "tours": len(await fm1.tours_for_unit(u))}
    print(json.dumps(out, default=str))


asyncio.run(main(sys.argv[1:]))
