"""HJ2: reject sheet tiles with a reason, as the CTO on the Owner's behalf (audit + Undo).
Usage: python scripts/hj2_reject.py <sheet.json> "<reason>" 3 7 12"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import hj2  # noqa: E402

m = json.load(open(sys.argv[1]))
ids = [m[n] for n in sys.argv[3:]]
print(asyncio.run(hj2.apply_review(ids, "reject", {"id": "cto", "name": hj2.CTO, "actor": hj2.CTO, "role": "Owner"}, sys.argv[2])))
