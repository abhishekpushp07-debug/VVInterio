# PRES4 — Prices out of the meeting · Selection PDF with 2D cover, no prices · private Pricing module (Dec 15 2026)

Status: built and self-checked. The independent check (iteration_49) passed: backend 92 passed / 1 skipped plus 9/9 new tests, and every frontend flow tested worked. It found one HIGH issue, now fixed: POST /price/narrative let Designer and Front desk read price text; it now uses the sales roles and returns 403 for them. Waiting for the Owner's tester.

## What changed
- **Meeting + TV (REQ-847/848).** No price, range, budget band, Show prices control or price hint. Payloads are cleaned too:
  - The session has no `show_prices` field.
  - `/families/{id}?meeting=true` drops the budget band.
  - `/indesign` and `/indesign/compare` never carry prices, even with `?prices=true`.
  - `/review` has no `price` key; it carries `lines` (room / slot / item) instead.
  - The TV state has no `show_prices` field and no review total.
  - `PATCH show_prices:true` returns 403.
- **Owner setting "Allow prices in meetings"** (Studio profile, default OFF). When ON, the Owner and Sales Managers get the old Show prices switch, OFF at every Start meeting. Plain Consultants never get it. Switching the setting either way turns Show prices off in every open meeting.
- **Sales Manager** is a Consultant with a `sales_manager` flag, so all of a Consultant's access works unchanged. People offers it as a role, and the Owner can switch an existing Consultant with "Make Sales Manager". Test account: sales.manager@vvinterio.test.
- **New Selection PDFs (REQ-850..853).**
  - The price section is replaced by "Remarks · Notes and sign-off", and the appendix has no price line.
  - The cover shows the flat's 2D plan: family plan, else flat type plan, mirrored for mirrored flats with the "Mirror of …" label.
  - Without a plan, the cover is exactly as before.
  - Frozen PDFs are stored bytes and stay untouched.
- **Pricing module (REQ-854..857).** `/families/{id}/pricing` is reached from the family profile only.
  - Owner, Sales Manager and Consultant see the price analysis as before (range, by room, by category, the existing AI "Explain"). Below it is every item: priced, "Rate to be added" for custom items, and "Not taking · not in total" for items switched off.
  - "Copy price message" copies a WhatsApp-ready text.
  - Designer, Publisher, Front desk and Estimator see "Only sales staff can see prices" (API 403).
  - `/price` and `/price/narrative` are now Owner, Consultant and Estimator only. The Estimator keeps the Price bands tool.

## Quality
| Q | Result |
|---|---|
| Q-772 Price.Leak | 237 meeting + TV payloads (3 flats × Owner / Sales Manager / Consultant, 6 TV chapters): 0 price fields (`leak_scan.json`). DOM scan of 6 chapters on tablet + TV for P-101, P-102, C-1102: 0 hits (`dom_scan.json`) |
| Q-773 PDF.NoPrice | Text of 3 new PDFs: 0 price strings (`new_*.txt`, `pdf_check.json`) |
| Q-774 PDF.Cover | P-101 shows the plan; P-102 shows it mirrored with its label; C-1102 has no plan and keeps the original cover (`covers_3.jpg`) |
| Q-775 PDF.Frozen | 42/42 frozen PDFs identical (`safety_check.py`) |
| Q-776 Pricing.Access | Designer / Publisher / Front desk / Estimator: 403 + the message, API and UI. `/price` and `/price/narrative` also 403 for Designer and Front desk |
| Q-777 Pricing.Match | `/pricing` total = engine total, and priced rows = engine lines, for P-101 and C-1102 (`tests/test_pres4.py`) |
| Paid AI | 0 calls since PRES4 started (total still 1,222) |

**`layout_revs` hash changed** (`master_hash`). The only cause is the existing FIT1 resize-and-revert test touching `updated_at`, as in PRES3. `units` and `layouts` are unchanged.

## Notes
- The 3 new PDFs are dry runs that are never saved. P-102 has no design, so its dry run borrows P-101's design in memory only.
- The mirrored plan mirrors its room-name text too; the cover label says "Mirror of …".
- Older pre-PRES4 tests that expect a price section in the PDF or a Review `price` key are superseded.
- Tester residue tscheck-pres1/2/3-* is cleaned up: soft-deleted, or archived if it has a confirmed Selection.
