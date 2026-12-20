"""REL2: the HJ3 moment suites share VV C's Study (once per meeting) — they take this lock so the 2 xdist workers never interleave them."""
import fcntl

import pytest


@pytest.fixture(scope="module", autouse=True)
def hj3_serial():
    with open("/tmp/hj3_moment.lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield
        fcntl.flock(f, fcntl.LOCK_UN)
