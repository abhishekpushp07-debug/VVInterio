"""GAL2 REQ-2350..2354 / JRN-1747..1750: Confirm, book and draft PDF never show a raw error. Faults are injected in-process (gal2_confirm_paths.py, tscheck data only)."""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def test_every_confirm_path_has_a_plain_message():
    # superseded by MEET3: VV flats are regular family profiles (VVC3); a flat without a model confirms from the plan, Confirm never needs a selection
    out = subprocess.run([sys.executable, os.path.join(HERE, "gal2_confirm_paths.py")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=280, cwd=os.path.dirname(HERE)).stdout
    rows = {l.split("→")[0].strip(): l.split("→")[1].strip() for l in out.splitlines() if "→" in l}
    # Superseded by MEET3 (CTO, REL3): Confirm only freezes the version — no model needed, and no PDF is made at Confirm,
    # so storage / render faults can no longer fail a Confirm. The draft PDF (book) path still answers in plain words with a Ref.
    for k in ("VV flat with a model", "VV flat without a model", "Older family pressing Confirm", "Storage failure while saving the PDF", "PDF render exception", "Missing asset in the book"):
        assert rows[k].startswith("200 ok, v"), (k, rows[k])
    d = rows["Draft PDF with render exception"]
    assert re.match(r"500 Couldn't build the book — try again\. Ref [0-9A-F]{8} \| cors=\S+", d) and "cors=None" not in d
    for k in ("A picture reportlab cannot draw", "Rich book fails"):
        assert rows[k].startswith("200"), (k, rows[k])