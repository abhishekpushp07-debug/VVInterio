from conftest import LOOP  # REL3: the one e1 session loop (conftest); Motor binds to the loop of its first call


def run(coro):
    return LOOP.run_until_complete(coro)
