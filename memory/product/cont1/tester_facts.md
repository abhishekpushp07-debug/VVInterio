# CONT1 · tester facts (23 Dec)

## What CONT1 did
- **Hides** (`backend/cont1.py`): display-only rows in `cont1_hides`, matched by card key and by sha256. Each sheet is one batch, recorded in `cont1_audit`; the audit row is written first ("applying" → "applied") and its id is the Undo.
  - Applied in `pre4.build`, which covers Inspirational, WoA and the TV mirror. Also applied in `hj3.store_data` (Home Jewels, tablet + TV).
  - A family that hearted a picture keeps seeing it; nobody else does.
  - No record, asset, heart, version or PDF is changed.
- **Safety:** 84 tiles were not hidden because they are used in package_revs, design_specs, vibe_boards or pre5_versions. They are listed in `batch2_result.json` / `batch3_result.json` "skipped".
- **AI concepts:** 62 published as Approved library pictures with a category tag. They appear in both tabs under that category, and lead it after the flat's own-space matches (`pre4` rank).
  - Source "vv", `cont1: true`, `cont1_id`.
  - Title / credit / licence: "AI concept — VV Interio · <category> · <design>", shown in ⓘ.
  - WebP assets are in object storage (Supabase `cont1` area).
  - IDs: `cont1/published_ids.json`.
  - Breakdown: False ceiling 27 (5 + 22), Bedside table 28 (10 + 18), Bed 7.

## Visible pictures now (out of the audit sets)
| Set | Visible / audit total |
|---|---|
| False ceiling · Inspirational (as shown with the INSP6 swap) | 245 / 448, + 27 AI concepts |
| False ceiling · WoA | 21 / 137, + 27 AI concepts |
| Bedside tables | 20 / 50, + 28 AI concepts |
| Beds / frames / headboards | 304 / 647, + 7 AI concepts |
| Free-source Home Jewels | 296 / 372 |

## Fixtures
- **Hearted-hidden:** `picture:pic:3387491e9d35` (False ceiling, hidden by `sheet_false_ceiling_inspirational_1` tile 10). It was hearted on fixture session **5de46e07c8b8** (tscheck Meas family, Living room).
  - `/api/card1/5de46e07c8b8/inspirational?cat=c:tg-cat-false-ceiling` → present.
  - `/api/card1/6082519799f4/inspirational?cat=c:tg-cat-false-ceiling` → absent.
- **Sample hidden:** `item:bedside:9` (`sheet_bedside_tables_1` tile 1) is not in any meeting that has not hearted it.
- Free jewel hides: whole home at `/api/hj3/5de46e07c8b8/store?room=whole` has none of the active `jewel:` keys in `cont1_hides`.

## Undo ids
- **Hide batches:** 41 applied, one per sheet, all in `db.cont1_audit` (`state: applied`; sheet → id). For example:
  - `sheet_bedside_tables_1` → `663a2e5894f24654ab53e0e53089e8dd`
  - `sheet_bedside_tables_2` → `a448496b923f43f29d82ddc85cb69996`
  - `sheet_false_ceiling_inspirational_1` → `05f03cbec9104ed19d26e4b69c119159`
  - Use `cont1.undo(id, by)`.
- 10 duplicate batches from a script re-run are already undone (`state: undone`).
- **Publish** (`cont1.undo_publish(id, by)` sets the pictures to Withdrawn and keeps them):
  - `5e7ac988345d4d05a2614d53e3f7d1f0` (22)
  - `926901921a044c93824fbf9bd9fa7a33` (28)
  - `de758fe7edd1412b8f413704d88ee611` (12)

## Spend
- CONT1 ledger (`ai_calls` kind `cont1_*`): ₹1,942.37 of the ₹2,100 cap.
  - ₹98.47 was the screener; the rest was the pilot, scale, gap and QA.
- No more paid AI in CONT1. Automated tests use 0 AI.
