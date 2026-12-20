"""GAL2 REQ-2350..2354 / JRN-1747..1750: Confirm, book and draft PDF never show a raw error. Faults are injected in-process (gal2_confirm_paths.py, tscheck data only)."""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def test_every_confirm_path_has_a_plain_message():
    out = subprocess.run([sys.executable, os.path.join(HERE, "gal2_confirm_paths.py")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=280, cwd=os.path.dirname(HERE)).stdout
    rows = {l.split("→")[0].strip(): l.split("→")[1].strip() for l in out.splitlines() if "→" in l}
    assert rows["VV flat with a model"].startswith("200")
    assert rows["VV flat without a model"] == "400 Couldn't confirm — This flat has no model yet — add one in Studio"
    assert "Confirm is for Veena Vatika flats" not in out
    assert re.fullmatch(r"503 Couldn't confirm — Saving the PDF failed — try again\. Ref [0-9A-F]{8}", rows["Storage failure while saving the PDF"])
    assert re.fullmatch(r"500 Couldn't confirm — the book couldn't be made — try again\. Ref [0-9A-F]{8}", rows["PDF render exception"])
    d = rows["Draft PDF with render exception"]
    assert re.match(r"500 Couldn't build the book — try again\. Ref [0-9A-F]{8} \| cors=\S+", d) and "cors=None" not in d
    assert re.fullmatch(r"200 Confirmed — the book was made without pictures \(Ref [0-9A-F]{8}\)", rows["A picture reportlab cannot draw"])
    assert re.fullmatch(r"200 Confirmed — the book was made as the simple book \(Ref [0-9A-F]{8}\)", rows["Rich book fails"])
    assert rows["Missing asset in the book"].startswith("200")  # the broken image is skipped, the PDF still builds
    for ref in re.findall(r"Ref ([0-9A-F]{8})", out):
        assert f"failed ref={ref}" in out  # logged with its stack trace
    assert "dropped tscheck GAL2 confirm" in out
