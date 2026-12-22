import asyncio

LOOP = asyncio.new_event_loop()  # one loop per pytest process: Motor binds to the loop of its first call


def run(coro):
    return LOOP.run_until_complete(coro)
