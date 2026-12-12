# Phase 3 — Journeys (Price calculator)

Accounts: `/app/memory/test_credentials.md`. Earlier journeys JRN-1…80 remain valid. Expected totals are checked by recomputing from the published rate book (GET via API) with the formulas in requirement.md.

## Kitchen
- JRN-81 · steps: on a phone (390 px), without signing in, open Price calculator → Kitchen · expected: numbered steps with progress; no sign-in prompt.
- JRN-82 · steps: choose L-shaped · expected: plan diagram with walls A and B labelled.
- JRN-83 · steps: enter A = 10 ft, B = 8 ft · expected: diagram redraws to that proportion; summary shows base run 16 rft.
- JRN-84 · steps: enter A = 45 ft · expected: "Enter a wall length between 3 and 30 ft"; Next disabled.
- JRN-85 · steps: switch units to metres · expected: lengths shown in metres; base run and totals unchanged.
- JRN-86 · steps: choose U-shaped with A = 10, B = 8, C = 8, loft on, 1 tall unit, see estimate · expected: three columns Minimal · Essentials, Modern · Premium, Royal · Luxury each with a low–high range; ranges match the formula (base run 22 rft, 2 corners) within the rounding rule.
- JRN-87 · steps: toggle Island on · expected: island drawn; base run +6 rft; totals rise accordingly.
- JRN-88 · steps: add chimney and hob · expected: appear as lines in the breakdown; "Appliances" moves from not-included to included.
- JRN-89 · steps: open See breakdown · expected: each line shows quantity, unit, rate range, amount range; included and not-included lists visible; disclaimer "Indicative estimate — not a quotation. Final price after site measurement." visible.
- JRN-90 · steps: toggle Include GST (18%) and set contingency 10 % · expected: every range recomputes (× 1.10 then × 1.18); rounding to nearest ₹1,000; Indian digit grouping.
- JRN-91 · steps: change city · expected: ranges change by that city's factor.
- JRN-92 · steps: leave the flow, reopen Kitchen on the same device · expected: previous inputs restored.

## Bedroom & wardrobe
- JRN-93 · steps: Master bedroom, Sliding, width 8 ft, height up to ceiling, loft on, Modern; see estimate · expected: shutter area 64 sq ft × 1.12 sliding, loft 16 sq ft at 70 %; ranges match the formula.
- JRN-94 · steps: width 25 ft · expected: "Enter a width between 2 and 20 ft".
- JRN-95 · steps: change finish from Acrylic to PU on Modern · expected: Modern range changes by the rate-book finish factor; the other levels keep their defaults.
- JRN-96 · steps: add King bed with storage, side tables, paint for a 12 × 14 ft room · expected: lines added; paint area 2 × (12 + 14) × 10 × 0.85 = 442 sq ft.

## Living & dining, ceiling
- JRN-97 · steps: living 14 × 18 ft, TV unit Wall panel 8 ft wide, crockery 4 ft, foyer shoe unit 3 ft, false ceiling on · expected: ceiling area 252 sq ft; TV unit 56 sq ft; lines present for each.
- JRN-98 · steps: in False ceiling pick a Ceiling Studio design (e.g. "Classic Perimeter Cove", ₹115–175 / sq ft) for 150 sq ft · expected: ceiling line uses ₹115–175 / sq ft (150 × 115 … 150 × 175 = ₹17,250 … ₹26,250 before factors).
- JRN-99 · steps: add a 3+2 sofa set and 6-seater dining table · expected: loose-furniture lines added; "Loose furniture" moves to included.

## Full home
- JRN-100 · steps: Full home → 3 BHK · expected: carpet area prefilled 1,300 sq ft; Bedroom 1, 2, 3 toggles shown.
- JRN-101 · steps: enter carpet area 120 · expected: "Enter a carpet area between 250 and 10,000 sq ft".
- JRN-102 · steps: switch every room off · expected: "See my estimate" disabled with "Pick at least one room".
- JRN-103 · steps: keep Living, Kitchen, Bedroom 1–3, set Royal for Living only, Modern for the rest; see estimate · expected: per-room breakdown; Living priced at Royal rates, others Modern; three-level comparison still shown for the whole home.

## Results, photos, saving, enquiries
- JRN-104 · steps: on any result look at the photos for each level · expected: 2–3 photos per level; only items approved for that theme with audience Public, otherwise free references labelled "Illustrative reference"; none stretched at 390 and 1440 px.
- JRN-105 · steps: call the public calculator APIs and inspect image/asset fields · expected: no Private or rights-Unknown images; no internal fields or supplier costs.
- JRN-106 · steps: Save estimate · expected: reference like "EST-2026-000123" and a share link; opening the link in a private window shows the same inputs and totals.
- JRN-107 · steps: as Owner change a kitchen rate and publish; reopen the saved share link · expected: totals unchanged; estimate shows its original rate-book version; a new estimate uses the new version.
- JRN-108 · steps: open /estimate/unknown-token · expected: "This estimate link is not available".
- JRN-109 · steps: Download PDF · expected: A4 branded PDF with three levels, breakdown, inclusions, exclusions and disclaimer.
- JRN-110 · steps: Book a free consultation with name, phone 98765 43210, city · expected: "Thank you — our designer will call you within one working day"; enquiry appears in staff Enquiries linked to the estimate.
- JRN-111 · steps: submit phone 12345 · expected: "Enter a valid 10-digit mobile number".
- JRN-112 · steps: submit the same enquiry again within 10 minutes · expected: still one enquiry.
- JRN-113 · steps: tap Send me this estimate with an email · expected: message appears in the test outbox; nothing is actually sent.

## Staff & rate book
- JRN-114 · steps: as Consultant run a wardrobe flow and Save to enquiry · expected: estimate linked to the enquiry; listed under Estimates.
- JRN-115 · steps: as Consultant edit that estimate · expected: new revision; earlier revision still viewable.
- JRN-116 · steps: as Consultant open Enquiries list · expected: phones masked to last 4 digits; times in IST; statuses New / Contacted / Closed.
- JRN-117 · steps: as Designer open Enquiries (UI or API) · expected: refused (403).
- JRN-118 · steps: as Owner open Rate book · expected: starter rates seeded; banner "Starter rates — review before sharing with customers"; Ceiling Studio design ranges present.
- JRN-119 · steps: set a low rate above its high rate · expected: "Low rate must not exceed high rate"; not published.
- JRN-120 · steps: as Consultant try to edit the rate book (API) · expected: 403.
- JRN-121 · steps: as Owner mark starter rates reviewed · expected: banner disappears.
