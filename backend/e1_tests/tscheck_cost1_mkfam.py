import sys
sys.path.insert(0, "/app/backend/e1_tests")
from conftest import client_for
from cost1_helpers import new_family, retain_and_switch_off
o = client_for("owner@vvinterio.test")
f = new_family(o, "ui")
retain_and_switch_off(o, f)
print(f)
