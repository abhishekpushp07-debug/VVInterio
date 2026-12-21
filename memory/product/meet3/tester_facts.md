# MEET3 · tester facts

Credentials: `/app/memory/test_credentials.md` (staff password = `SEED_STAFF_PASSWORD` in backend/.env). Owner `owner@vvinterio.test`, Consultant `consultant@vvinterio.test`, Estimator `estimator@vvinterio.test` (cannot Create PDF).

## Fixture families (exact IDs — use only these, preview DB)
| Kind | family_id | session (meeting) | notes |
|---|---|---|---|
| VV flat with a model (SEL1) | `64b2b99c2cb9` | `1a5ab5c416c1` | unit `b3bfa1a774a8`; Living room has 2 vibe products (Coffee table kept, Rug rejected) |
| Older family (SEL1) | `efa12c7b5c58` | `b82298b33d70` | unit `b922ae5f1fa4` |
| VV flat WITHOUT a model | borrowed per test | — | `gal2_borrow.borrow(owner, "meet3 nomodel", model=False)` → present the `Olive` unit; given back after (see `e1_tests/test_tscheck_meet3.py`) |
| New family, no flat yet | `b2e2a08e5642` | open any meeting from its profile | Heart shows "Add the family's flat to confirm" (`hub-confirm-no-flat`) |

## What to expect
- Confirm (Heart `hub-confirm` / `hub-confirm-bottom`, Summary `summary-final-confirm`) = one freeze only: < 5 s, no book, no PDF, no storage write. A second tap with nothing changed → "Already confirmed as version N" (no duplicate). Works with nothing chosen.
- Studio → `pdf-in-meeting-toggle` (Owner only, default OFF). OFF: no `hub-versions-btn`, `hub-download`, `book2-draft-pdf-btn`, or BookReader download in Heart / Summary / TV. ON: today's behaviour.
- Summary per room: "Products from the vibe" (`summary-vibe-{room}`), each `summary-vibe-keep` switch (ON = kept, OFF = `summary-vibe-rejected`), toast with Undo; uses `/roomplan/{sid}/skip|tick` (card1_vibe_skips). No "From your vibe" caption in Summary.
- Profile card `confirmed-selections` (Families profile and VV customer profile): rows `confirmed-row-{id}`, `confirmed-ready-{id}` "Ready for PDF", `confirmed-make-{id}` (Create PDF / Make again / Retry), `confirmed-making-{id}`, `confirmed-failed-{id}` "Couldn't make the PDF · Ref …", `confirmed-download-{id}` (in-app download), earlier revisions `confirmed-revs-{id}`. Families list chip `family-pdf-to-make-{ref}`.
- API: `/api/meet3/settings` (GET, PATCH Owner), `/api/meet3/families/{fid}/confirmed`, `/api/meet3/to-make`, `POST /api/meet3/families/{fid}/versions/{vid}/pdf` (Owner/Consultant/Designer), `GET …/pdf/{rev}`.

## Not changed in MEET3
- Selection-review confirm (`POST /families/{fid}/confirm`) is unchanged. The meeting doesn't reach it; its PDFs show in the profile card as Download only.
- Older versions keep their original PDF as r1, byte-identical.
