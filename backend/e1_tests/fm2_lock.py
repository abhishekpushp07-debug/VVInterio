# FM2 suites share live FM2 state (VV approvals, bulk drops, reuse groups on same-size rooms): one cross-worker lock (same file as tests/fm2_lock.py) keeps them serial
import fcntl

import pytest


@pytest.fixture(scope="module", autouse=True)
def fm2_serial():
    with open("/tmp/vv_fm2_suites.lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield
        fcntl.flock(f, fcntl.LOCK_UN)
