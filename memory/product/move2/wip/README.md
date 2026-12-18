MOVE2 paused (owner re-prioritised to BC1). WIP kept here, not wired into the app:
- move2.py — M1 "Where is this used" API (GET /api/move2/where/{picture|board|specific}/{id}); restore to backend/ and add `import move2` + `app.include_router(move2.router)` in server.py.
- test_tscheck_move2_where.py — 4 passing tests (busy picture < 2 s, design hero, Specific flat count, 404/422).
