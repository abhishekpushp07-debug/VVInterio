"""EXP6 X2: import the Marine kit media into Object Storage (niced, resumable).  nice -n 10 python scripts/exp6_import.py [limit]
EXP6b (021): the six missing originals only — python scripts/exp6_import.py six"""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(HERE, ".env"))
import exp6  # noqa: E402

if __name__ == "__main__":
    os.nice(10)
    if sys.argv[1:] == ["six"]:
        print(json.dumps(exp6.run_six()))
    else:
        print(json.dumps(exp6.run(int(sys.argv[1]) if len(sys.argv) > 1 else None)))
