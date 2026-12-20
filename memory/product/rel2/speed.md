# REL2 speed budget (warm, preview URL, 3 runs each — worst run counts)

Measured 2026-12-20 06:23 UTC with `python e1_tests/rel2_speed.py` (Veena Vatika real project ffc6b02ece33, read-only).

| Screen | Call | Median | Worst | Budget | OK | Size |
|---|---|---|---|---|---|---|
| Present chapter switch | `PATCH /present/42762828a734` | 48 ms | 49 ms | 700 ms | ✅ | 0 KB |
| Studio model page | `GET /vv/models/dab382e91546` | 55 ms | 57 ms | 1500 ms | ✅ | 4 KB |
| VV Customers (608) | `GET /vv/customers` | 35 ms | 119 ms | 1500 ms | ✅ | 148 KB |
| Tower page (144 flats) | `GET /vv/towers/da2f4ede4025` | 71 ms | 71 ms | 1500 ms | ✅ | 19 KB |
| Flat picker | `GET /vv/projects/ffc6b02ece33/flat-picker` | 56 ms | 57 ms | 1500 ms | ✅ | 14 KB |
| Heart | `GET /hrt1/42762828a734/heart` | 63 ms | 63 ms | 700 ms | ✅ | 3 KB |
| Image viewer step (large, cached) | `GET /media/7063eace-8c4f-54d7-a63f-b02fa3b8068e/large` | 45 ms | 45 ms | 200 ms | ✅ | 4 KB |
| Draft book PDF | `GET /book2/42762828a734/draft.pdf` | 932 ms | 932 ms | 20000 ms | ✅ | 1075 KB |

## 528-flat load (uitest REL2 528, dropped afterwards) — `python e1_tests/rel2_load528.py`

Seeded 528 flats, 12 models

| Screen | Worst of 3 | Budget | OK |
|---|---|---|---|
| Tower page Aqua (48 flats) | 73 ms | 1500 ms | ✅ |
| Tower page Marine (144 flats) | 88 ms | 1500 ms | ✅ |
| Tower page Olive (144 flats) | 79 ms | 1500 ms | ✅ |
| Tower page Pearl (72 flats) | 78 ms | 1500 ms | ✅ |
| Tower page Aries (72 flats) | 71 ms | 1500 ms | ✅ |
| Tower page Orion (48 flats) | 73 ms | 1500 ms | ✅ |
| Flat picker | 59 ms | 1500 ms | ✅ |
| Customers | 54 ms | 1500 ms | ✅ |
| Copy targets | 58 ms | 1500 ms | ✅ |
| Model page | 55 ms | 1500 ms | ✅ |
| Copy preview (model → project, 528 flats) | 54 ms | 1500 ms | ✅ |
dropped: 0 flats left

Draft book PDF for the 41-heart / 8-room BOOK2 fixture: 6.9 s (BOOK2 report). Nothing is over budget, so no speed fixes were needed.
