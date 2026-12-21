# VVC3 · tester facts

Credentials: `/app/memory/test_credentials.md` (Owner `owner@vvinterio.test`, Consultant, Front desk `frontdesk@vvinterio.test`, Designer, Estimator; staff password `SEED_STAFF_PASSWORD` in backend/.env).

## Which case
- **Same record.** A VV customer is a `projects` record with kind `family` and `project_scope` set to the VV project.
- `/vv/customers/{fid}` and `/families/{fid}` are the same id. The Families profile redirects VV families to the VV profile, as before.
- Nothing is linked or copied.

## Fixture
- Use a borrowed VV family only, never a real one. Borrow it with `gal2_borrow.borrow(owner, "<tag>", model=True)`; the family is `b["Olive"]["customer"]`.
- Add a deal and a payment through the API:
  - `PUT /api/cus2/families/{fid}/deal {value, scope}`
  - `POST /api/cus2/families/{fid}/payments {date, amount, mode, received_by}`
- Clean up afterwards: delete that family's deals / payments / agreements / family_docs, then call `gal2_borrow.give_back(b)`. `e1_tests/vvc3_shots.py` does all of this.

## Expected
- **VV list** (`/vv/customers?project=…`):
  - Title and tab read "Families of Veena Vatika".
  - Search label "Search families"; buttons "Add family" / "Save family".
  - Empty state "No families match."; flat dialog "No family" / "Connect family".
  - No visible line contains "customer".
- **VV profile sections, in order:**
  1. `vv-sec-overview`
  2. `vv-sec-home`
  3. `vv-sec-selections`
  4. `vv-sec-measure`
  5. `vv-sec-quotation` (Owner / Consultant / Estimator)
  6. `vv-sec-payments` (Owner / Consultant)
  7. `vv-sec-agreement` (Owner / Consultant)
  8. `vv-sec-docs`
  9. `vv-sec-visits`
  10. `vv-sec-timeline`
- **On phones (390)**, sections 4–10 start folded; tap `vv-sec-<id>-toggle` to open.
- **No sideways overflow** at 390 / 1024 / 1280.
- **Payments**: the payment shows in `vv-sec-payments` with its receipt number (VV-R-…). Front desk gets 403 on `/api/cus2/families/{fid}/money`.
- **Amounts** never appear in `/card1/{sid}/hub`, `/book2/{sid}/book`, `/present/{sid}` or the TV state.

## Known
- `e1_tests/test_tscheck_vvc2.py::test_visit_booking_moves_lead_to_visit_booked` fails with 409 "Request refused" with and without VVC3. This was already there before VVC3.
