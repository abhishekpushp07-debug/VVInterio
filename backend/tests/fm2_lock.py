# test_fm2_curation and test_fm2_retest share live FM2 state (VV approvals, bulk drop on the same layout): one cross-worker lock keeps them serial
import fcntl

import pytest


@pytest.fixture(scope="module", autouse=True)
def fm2_serial():
    with open("/tmp/vv_fm2_suites.lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield
        fcntl.flock(f, fcntl.LOCK_UN)
