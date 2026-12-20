# VVC1 — Customers inside Veena Vatika (Phase 14)

Phase version: phase-14 (vvc1). Plan: /app/memory/product/plan_perfect.md → 14. Evidence: audit1 F5. Builds on VV1 (project/towers/flats, red module), MOD1 (models), FIX1, and the existing family engine (families.py: families, members, unit link, sessions, CUS modules). Product rules: overview.md.

## Goal
Veena Vatika staff manage the project's customers entirely inside the red VV module:
- add a family;
- see and edit its profile;
- connect it to a flat (e.g. Olive 116);
- find it from the flat.

VV families belong only to Veena Vatika. One engine is shared with the main Families, with no copied code.

## Decisions (CTO)
- VV → **Customers** tab (beside Towers, Models…). Every screen stays in the VV shell (red header, VV back button).
- **Same engine:** a VV customer is a normal family record with `project_scope = <VV site id>`. The VV screens call the same family APIs (plus small VV endpoints), so CUS features keep working.
- **Main Families list:**
  - It hides VV-scoped families by default and shows a one-line note: "<n> Veena Vatika customers are managed in Veena Vatika → Customers".
  - Opening an old family URL of a VV family redirects into VV → Customers → profile.
- **Profile:**
  - family name;
  - members (name, relation, phone, email), with one primary contact;
  - notes and a contact log;
  - stage;
  - connected flats;
  - attachments (storage, not Base64).
- **Stages:** Lead → Visit booked → Presented → Confirmed → Handover. Changing stage is one tap, and every change is logged.
- **Connecting a flat:** pick tower → flat (search by flat code).
  - One owner family per flat. If the flat already has a family, show "Olive 116 belongs to Sharma family — Move here?" (Owner/Sales Manager only), with Undo.
  - A family may have several flats.
  - Unlink has Undo.
- The VV flat dialog shows its family (or "No customer — Connect customer" with a prefilled picker) and "Open profile".
- Duplicate phone check across all families: "This phone belongs to Mehta family (Green Meadows)" with "Open". VV families can't duplicate.
- **Roles:**
  - Front desk, Consultant, Sales Manager and Owner can add and edit.
  - Only Owner and Sales Manager can move a flat between families or delete a family. Delete is soft, with Undo, and is refused when the family has a confirmed version.
  - Estimator: view only.
  - No prices anywhere in Customers.
- **Move an existing family into VV** (Owner): pick a family and set its scope, with Undo. Nothing else on it changes.
- Present from the profile is Phase 15. In this phase the profile shows a disabled "Present (next phase)" placeholder only if it can't be wired safely; otherwise the existing Present link is reused (interpreted).
- **Carry-over from the FIX1 E2E:** a browser check of toast contrast in dark mode, Mark ready / Back to In progress, Delete → Undo, and GLB upload.

## Functional requirements
- REQ-2075 [always] The VV module shall have a Customers tab listing VV families with search (name, phone, flat code) and filters (tower, stage).
- REQ-2076 [event] When staff tap "Add customer" and save a family name and a primary phone, the system shall create a VV-scoped family.
- REQ-2077 [unwanted] If the phone already belongs to another family, then the system shall show that family's name and project with "Open" and not create a duplicate.
- REQ-2078 [always] The profile shall show members, primary contact, notes/contact log, stage, connected flats and attachments.
- REQ-2079 [event] When staff add a note or contact entry, the system shall save it with author and time.
- REQ-2080 [event] When staff change the stage, the system shall save it and log who/when.
- REQ-2081 [event] When staff connect a flat via tower → flat, the system shall link the family to that flat.
- REQ-2082 [unwanted] If the flat already has an owner family, then the system shall offer "Move here?" to Owner/Sales Manager only, with Undo.
- REQ-2083 [always] A family may have several connected flats.
- REQ-2084 [event] When staff unlink a flat, the system shall unlink it with "Unlinked · Undo".
- REQ-2085 [always] The VV flat dialog shall show its family with "Open profile", or "Connect customer" prefilled with that flat.
- REQ-2086 [always] The main Families list shall hide VV-scoped families and show the "managed in Veena Vatika" note with their count.
- REQ-2087 [event] When an old family URL of a VV family is opened, the system shall redirect to its VV profile.
- REQ-2088 [always] VV customer screens shall stay inside the VV shell with no navigation to main-app pages.
- REQ-2089 [event] When the Owner moves an existing family into VV, the system shall set its scope only, with Undo.
- REQ-2090 [unwanted] If a family with a confirmed version is deleted, then the system shall refuse with "Has a confirmed book — archive instead".
- REQ-2091 [always] Attachments shall be stored in object storage, never Base64 in the database.
- REQ-2092 [always] Customers screens shall show no prices and respect the role rules.
- REQ-2093 [always] Existing families, CUS flows, Present and books shall keep working unchanged.

## Quality
Q-1909 Tag: Cust.Speed  Scale: ms to open the Customers list with 600 families / a profile  Meter: browser timing, 5 trials  Must: ≤ 1000  Plan: ≤ 400
Q-1910 Tag: Cust.Clarity  Scale: seconds for front desk to add a family and connect Olive 116 unaided  Meter: human  Must: ≤ 90  Plan: ≤ 40
Q-1911 Tag: Cust.Safety  Scale: duplicate-phone families created, flats with 2 owner families  Meter: API tests  Must: 0  Plan: 0
Q-1912 Tag: Cust.Regression  Scale: changes to non-VV families' list/profile/Present/book output  Meter: before/after JSON  Must: 0  Plan: 0
Q-1913 Tag: Cust.Device  Scale: overlaps / targets < 44 px at 390 and 1024  Meter: screenshots  Must: 0  Plan: 0
