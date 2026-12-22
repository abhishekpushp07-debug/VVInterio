"""REL2 full backend suite in resumable chunks (survives pod restarts): e1_tests + tests, 10 files per chunk, junit per chunk, summary.json at the end.
Run: python e1_tests/rel2_full_suite.py   (preview only; results in /app/test_reports/rel2_full/)"""
import glob
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get("SUITE_OUT") or "/app/test_reports/rel3_full"  # REL3 run; REL2 results stay in rel2_full
from dotenv import dotenv_values  # noqa: E402

for f in (os.path.join(B, ".env"), os.path.join(os.path.dirname(B), "frontend", ".env")):  # same env as a shell with both .env files loaded
    for k, v in dotenv_values(f).items():
        os.environ.setdefault(k, v)
os.makedirs(OUT, exist_ok=True)
chunks = []
for d in ("e1_tests", "tests"):
    files = sorted(os.path.basename(f) for f in glob.glob(os.path.join(B, d, "test_*.py")))
    chunks += [(d, files[i:i + 10]) for i in range(0, len(files), 10)]
for n, (d, files) in enumerate(chunks):
    xml = f"{OUT}/{n:03}.xml"
    if os.path.exists(xml):
        continue
    subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={xml}.part", *files], cwd=os.path.join(B, d),
                   stdout=open(f"{OUT}/{n:03}.log", "w"), stderr=subprocess.STDOUT, timeout=3600)
    os.replace(f"{xml}.part", xml)
tot, fails = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}, []
for n, (d, _) in enumerate(chunks):
    for s in ET.parse(f"{OUT}/{n:03}.xml").getroot().iter("testsuite"):
        for k in tot:
            tot[k] += int(s.get(k, 0))
        for tc in s.iter("testcase"):
            bad = tc.find("failure") if tc.find("failure") is not None else tc.find("error")
            if bad is not None:
                fails.append({"dir": d, "test": f"{tc.get('classname')}::{tc.get('name')}", "kind": bad.tag, "msg": (bad.get("message") or "")[:300]})
tot["passed"] = tot["tests"] - tot["failures"] - tot["errors"] - tot["skipped"]
json.dump({"totals": tot, "chunks": len(chunks), "failed": fails}, open(f"{OUT}/summary.json", "w"), indent=1)
print(json.dumps(tot))
