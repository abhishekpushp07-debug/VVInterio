# REL2 role matrix

## 1. No-auth sweep
174 routes from phases 13–23 (prefixes /api/vv/, /api/gal1, /api/ind2, /api/insp5, /api/media, /api/hrt1, /api/book2, /api/hj/, /api/hj2, /api/hj3, /api/card1, /api/present2, /api/pre5, /api/app, /api/copy1, /api/vvc), called with no session.

Routes answering anything other than 401/403 without auth: **0**

## 2. Role sweep (GET routes without path parameters)

| Route | owner | designer | frontdesk | estimator | consultant |
|---|---|---|---|---|---|
| `/api/hj/categories` | 200 | 200 | 403 | 403 | 403 |
| `/api/hj/items` | 200 | 200 | 403 | 403 | 403 |
| `/api/hj/run` | 200 | 200 | 403 | 403 | 403 |
| `/api/hj2/items` | 200 | 200 | 403 | 403 | 403 |
| `/api/hj2/summary` | 200 | 200 | 403 | 403 | 403 |
| `/api/hj2/coverage` | 200 | 200 | 403 | 403 | 403 |
| `/api/hj2/dupes` | 200 | 200 | 403 | 403 | 403 |
| `/api/hj2/export.csv` | 200 | 403 | 403 | 403 | 403 |
| `/api/hj3/settings` | 200 | 200 | 200 | 403 | 200 |
| `/api/vv/focus` | 200 | 200 | 200 | 200 | 200 |
| `/api/vv/customers` | 200 | 200 | 200 | 200 | 200 |
| `/api/vv/customers.csv` | 200 | 403 | 403 | 403 | 403 |
| `/api/vv/coverage` | 200 | 403 | 403 | 403 | 403 |
| `/api/vv/copy/history` | 200 | 200 | 403 | 403 | 403 |

## 3. Wrong-role checks

| Check | Expected | Got |
|---|---|---|
| Owner-only HJ2 approve (Designer) | 403 | 403 ✅ |
| HJ2 queue (Front desk) | 403 | 403 ✅ |
| HJ2 queue (Estimator) | 403 | 403 ✅ |
| HJ2 CSV export (Designer) | 403 | 403 ✅ |
| HJ3 settings change (Designer) | 403 | 403 ✅ |
| HJ1 run (Designer) | 403 | 403 ✅ |

## 4. TV leak check (meeting 42762828a734: Jewels, Heart, draft book, Inspiration, Welcome)

Leaks found (prices, phones, non-approved jewels): **0** . The family display name is shown by design (the Welcome greeting on the meeting-room TV).

Summary: 0 open routes, 0 wrong-role results, 0 TV leaks.
