# VVC3: Families of Veena Vatika + full family profile (Phase 37)

Phase version: phase-37 (vvc3). Plan: plan_vibe.md → 37. Product: overview.md F-92. Builds on CUS1/CUS2 (the Families profile) and the VV module (VvCustomer).
Source: Owner live feedback after the 21 Dec deploy. CTO decisions are made on Owner authority.

## Goal
- In the Veena Vatika module, customers are called **"Families of Veena Vatika"**.
- Each VV family profile has the same business tools as the main Families profile: deal, payments, receipts, agreement, measurement, documents, quotation and timeline. Staff no longer need to leave VV to run the deal.

## Owner intent (CTO decisions)
- **Rename.** Every VV-module label that says "Customers"/"Customer" becomes "Families of Veena Vatika" (for lists, tabs, page titles and breadcrumbs) or "Family" (singular, inside a profile). This covers the tab, page title, back links, search placeholder, empty states, toasts and buttons ("Add family").
  - API names and stored fields are unchanged.
- **Same record, same tools.**
  - Where a VV customer is a `families` record, the VV profile reuses the Families profile components on that same record. Data is never copied or duplicated.
  - The sections the VV profile lacks today are added: deal, payments (GST optional), receipts, deal agreement PDF + signed copy, measurement, documents, quotation and timeline.
  - The VV-only parts stay as they are: stage, next step, visits, log, VV files and the Confirmed selections card from MEET3.
  - Roles: the same gates as on the Families profile (`can_move` and CUS2 role rules).
  - If a VV customer is stored apart from `families`, link it to one family record. The link is created on first open, idempotently, with an audit entry. Existing VV data is never moved. (Builder: report which case applies before building.)
- **The order on the VV profile:**
  1. Overview (stage, next step)
  2. Home & rooms
  3. Confirmed selections
  4. Measurement
  5. Quotation
  6. Deal & payments (with receipts)
  7. Agreement
  8. Documents & VV files
  9. Visits & log
  10. Timeline

  Long sections collapse on phones. (interpreted)
- **Amounts follow today's rules.** Prices and amounts stay staff-only and are never shown in the presentation, book or TV.

## Golden rules
- No changes to existing families, payments, receipts, agreements, VV stages, logs or files.
- Snapshot before, diff after.
- Tests use exact-ID fixtures or throwaway DBs. 0 paid AI calls.
- MEET3, VBL1 and INSP6 stay intact.

## Functional requirements
- REQ-2560 [always] The VV module shall label its customer list "Families of Veena Vatika" and a single profile "Family".
- REQ-2561 [always] The VV family profile shall show deal, payments, receipts, agreement, measurement, documents, quotation and timeline for that family.
- REQ-2562 [event] When staff record a payment or upload a signed agreement on the VV profile, the system shall save it to the same family record that the Families profile shows.
- REQ-2563 [unwanted] If a user's role may not see or edit payments or the agreement, then the system shall hide those controls on the VV profile, exactly as on the Families profile.
- REQ-2564 [always] Presentation, book and TV shall never show the payment or agreement amounts.
- REQ-2565 [unwanted] If a VV customer has no linked family record, then the system shall create the link once, with an audit entry, without moving its VV data.

## Quality
```
Q-2560  Tag: VVC3.OneRecord
        Scale: payments, agreements or documents that differ between the VV profile and the Families profile for the same family
        Meter: API compare on fixtures
        Must: 0
        Plan: 0
Q-2561  Tag: VVC3.Kept
        Scale: changed or gone existing families, payments, receipts, agreements, VV stages, logs, files
        Meter: snapshot diff
        Must: 0
        Plan: 0
Q-2562  Tag: VVC3.Labels
        Scale: visible "Customer(s)" labels left in the VV module
        Meter: browser text scan of every VV page
        Must: 0
        Plan: 0
Q-2563  Tag: VVC3.Fit
        Scale: horizontal overflow on the VV profile at 390/1024/1280
        Meter: browser
        Must: 0
        Plan: 0
```
