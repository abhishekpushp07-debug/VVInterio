"""FIX1 capped real check of Improve with AI (page vision): Gemini 3 Flash on 2 pages of the uitest FIX1 complex catalogue, then Claude Opus 5.5 on one
page if nothing escalated, all under a hard $0.10 for the job. Prints accuracy on those pages vs the answer key, ledger cost and any error text.
  cd /app/backend && python scripts/fix1_ai_verify.py <job id> [pages, default 3,7]"""
import asyncio
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, "e1_tests")]
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(HERE, ".env"))
os.environ.pop("VV_TESTS", None)
CAP = 0.10


async def main(jid, pages):
    import paid_ai
    import pdf2_ai
    import pdf3_vision
    from core import db
    from fix1_complex import build, score
    assert await paid_ai.is_on("pdf2"), "pdf2 switch is off"
    _, key = build()
    key = [a for a in key if a["page"] in pages]
    cands = lambda: db.pdf_candidates.find({"job_id": jid, "page": {"$in": pages}}, {"_id": 0}).to_list(500)  # noqa: E731
    before = score(await cands(), key)
    st = await pdf3_vision.run(jid, {"name": "FIX1 capped check"}, cap=CAP, only=pages)
    opus = None
    if not st.get("escalated") and st["status"] == "done":
        opus = await pdf3_vision.run(jid, {"name": "FIX1 capped check (Opus)"}, cap=CAP, only=pages[-1:], model="opus")
    after = score(await cands(), key, use_ai=True)
    calls = await db.ai_calls.find({"job_id": jid, "kind": pdf2_ai.KIND, "mock": {"$ne": True}}, {"_id": 0, "model": 1, "ok": 1, "cost_usd": 1, "error": 1, "page": 1, "ms": 1}).to_list(50)
    print(json.dumps({"pages": pages, "free": before, "with_ai": after, "run": {k: st.get(k) for k in ("status", "calls", "spent", "escalated", "message", "pictures")},
                      "opus_run": opus and {k: opus.get(k) for k in ("status", "calls", "spent", "message", "pictures")}, "ledger": calls,
                      "spent_total": await pdf2_ai.spent_on(jid)}, indent=1, default=str))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], [int(x) for x in (sys.argv[2] if len(sys.argv) > 2 else "3,7").split(",")]))
