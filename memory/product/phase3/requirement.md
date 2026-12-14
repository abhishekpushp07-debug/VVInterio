# Phase 3 — VV Price Calculator (Livspace-style, made better)

Version: phase-3
Overall product: `/app/memory/product/overview.md` (see "Price calculator research"). Builds on Phases 1–2; all earlier journeys must keep passing.

## Goal
Anyone — a family on their phone or a consultant at the showroom table — can get an honest, beautiful, instant interior estimate for a Kitchen, a Bedroom & wardrobe, a Living & dining room, a False ceiling or the Full home, seeing Minimal (Essentials), Modern (Premium) and Royal (Luxury) side by side with real VV photos, a transparent breakdown, and a one-tap path to book a consultation. The owner controls every rate and assumption in a versioned rate book.

## Routes
- Public (no sign-in): `/price-calculator` hub → `/price-calculator/kitchen`, `/wardrobe`, `/living`, `/ceiling`, `/full-home`; saved estimate `/estimate/<share-token>`.
- Studio (signed in): Calculator (same flows, "Save to enquiry"), Estimates list, Enquiries inbox, Rate book (Owner / Estimator).

## Level mapping (fixed)
Minimal = "Essentials", Modern = "Premium", Royal = "Luxury". Every result shows the theme name with its level word, e.g. "Modern · Premium". Ceiling Studio tiers map Premium → Minimal, Luxury → Modern, Platinum → Royal.

## Calculation model (starter defaults — all values live in the rate book and are owner-editable)
All money stored in integer paise; shown in Indian grouping (₹4,85,000), totals rounded to the nearest ₹1,000. Each estimate is a low–high range per level = Σ(quantity × rate_low) … Σ(quantity × rate_high), then × city factor, then + contingency %, then + GST 18 % when "Include GST" is on.

Kitchen (lengths in ft; metres accepted and converted at input):
- Walls by shape: Straight = A; L-shaped = A, B; U-shaped = A, B, C; Parallel = A, B. Island optional (length I, default 6).
- Corners: L = 1, U = 2, others 0. Base run (rft) = Σ walls − 2 × corners (+ I if island).
- Base shutter area = base run × 2.75 sq ft/rft. Wall-unit run = (Σ walls − 2 × corners) × 0.8; wall shutter area = wall-unit run × 2.25.
- Loft (optional) area = wall-unit run × 1.5. Tall units (0–3) = 14 sq ft each.
- Countertop (rft) = base run. Backsplash tiling (optional, sq ft) = (Σ walls − 2 × corners) × 2.
- Starter rates per sq ft shutter area (carcass + shutter + hardware), low–high: Minimal 1,350–1,800 · Modern 2,000–2,800 · Royal 2,900–3,800. Loft at 70 % of the level rate. Countertop per rft: Minimal granite 300–450 · Modern quartz 500–750 · Royal premium quartz / marble 800–1,200.
- Accessories (₹ per piece, per level), appliances (chimney, hob, built-in oven, dishwasher — per piece, off by default), services (plumbing point, electrical point, backsplash tiling per sq ft — off by default).

Bedroom & wardrobe:
- Wardrobe shutter area = width × height (height default 7 ft; 8 ft when "Up to ceiling"); loft area = width × 2 when loft on. Sliding × 1.12. Walk-in = linear ft × height × 1.6.
- Starter rates per sq ft: Minimal 1,000–1,400 · Modern 1,800–2,400 · Royal 2,500–3,200; loft 70 %.
- Core material (MDF / HDHMR / BWP plywood) and finish (Laminate / Membrane / Acrylic / PU / Veneer / Glass) default per level (Minimal HDHMR + laminate, Modern BWP + acrylic, Royal BWP + PU or veneer); changing them applies the rate book's adjustment factor.
- Accessories (drawers, trouser pull-out, jewellery tray, mirror shutter, profile lighting) per piece. Optional room items: bed with storage (Queen / King), side tables (pair), dresser, study table, TV unit (sq ft), false ceiling (room area), paint (wall area = 2 × (L + W) × 10 × 0.85).

Living & dining:
- Room size L × W (ft) → ceiling area = L × W; paint wall area = 2 × (L + W) × 10 × 0.85.
- TV / media unit width × height by style (Low unit 2 ft high, Wall panel 7 ft, Full wall 9 ft) → sq ft. Crockery / display width × 7 ft. Foyer shoe unit width × 3.5 ft. Puja unit Small / Medium / Large per piece. Wall panelling sq ft. Lighting points count.
- False ceiling: uses the chosen Ceiling Studio design's own ₹/sq ft lo–hi; if none chosen, the level's median ceiling range.
- Optional loose furniture per piece and level: sofa set (3+2, 3+1+1, L-shaped), coffee table, dining table (4 / 6 / 8 seater).

Full home:
- BHK 1, 2, 3, 4, 5+; carpet area default 550 / 900 / 1,300 / 1,800 / 2,500 sq ft (allowed 250–10,000).
- Rooms toggled individually: Living, Dining, Kitchen, Bedroom 1…N (N = BHK), Puja, Foyer, Bathrooms (vanity), Balcony. Each room uses its own calculator's default assumptions scaled to the carpet area (rate-book room-share table). One level for all, or a different level per room.

## Functional requirements

### Hub & flows
- REQ-141 [always] The system shall show a public calculator hub offering Kitchen, Bedroom & wardrobe, Living & dining, False ceiling and Full home without requiring sign-in.
- REQ-142 [always] The system shall show each flow as numbered steps with a progress indicator, Back and Next.
- REQ-143 [always] The system shall keep a live running summary of the current inputs visible beside (desktop) or below (phone) the step.
- REQ-144 [event] When the user leaves a flow and returns on the same device, the system shall restore their last inputs.
- REQ-145 [event] When the user chooses a kitchen shape (Straight, L-shaped, U-shaped, Parallel), the system shall show a plan diagram with the matching walls labelled A, B, C.
- REQ-146 [event] When the user types a wall length, the system shall redraw the plan diagram to that proportion immediately.
- REQ-147 [unwanted] If a wall length is outside 3–30 ft, then the system shall show "Enter a wall length between 3 and 30 ft".
- REQ-148 [event] When the user switches units to metres, the system shall convert entered lengths and keep the totals unchanged.
- REQ-149 [event] When the user toggles Island, the system shall add an island of length I (default 6 ft) to the plan and quantities.
- REQ-150 [always] The system shall offer loft, tall units (0–3), countertop, accessories, appliances and services in the kitchen flow.
- REQ-151 [always] The system shall offer room type (Master, Guest, Kids, Parents), wardrobe type (Swing, Sliding, Walk-in), width, height, loft, core material, finish and accessories in the wardrobe flow.
- REQ-152 [unwanted] If a wardrobe width is outside 2–20 ft, then the system shall show "Enter a width between 2 and 20 ft".
- REQ-153 [always] The system shall offer optional bed, side tables, dresser, study table, TV unit, false ceiling and paint in the bedroom flow.
- REQ-154 [always] The system shall offer room size, TV unit, crockery / display, foyer shoe unit, puja unit, wall panelling, lighting points, false ceiling and optional loose furniture in the living & dining flow.
- REQ-155 [event] When the user chooses a False ceiling design, the system shall price it with that design's own Ceiling Studio ₹/sq ft range.
- REQ-156 [always] The system shall offer BHK (1, 2, 3, 4, 5+), carpet area, individual room toggles and one-level or per-room level in the full-home flow.
- REQ-157 [event] When the user picks a BHK, the system shall prefill the default carpet area for it.
- REQ-158 [event] When the user picks a BHK, the system shall list one bedroom toggle per bedroom.
- REQ-159 [unwanted] If the carpet area is outside 250–10,000 sq ft, then the system shall show "Enter a carpet area between 250 and 10,000 sq ft".
- REQ-160 [unwanted] If every room is switched off, then the system shall disable "See my estimate" and show "Pick at least one room".

### Results
- REQ-161 [event] When the user reaches the result, the system shall show Minimal · Essentials, Modern · Premium and Royal · Luxury side by side, each with a low–high range.
- REQ-162 [always] The system shall highlight the level the user picked while keeping the other two visible. (interpreted)
- REQ-163 [always] The system shall show 2–3 real photos for each level, taken from catalogue items approved for that theme, room and audience Public.
- REQ-164 [unwanted] If no approved public photo exists for a level and room, then the system shall show a free CC0 room reference labelled "Illustrative reference".
- REQ-165 [always] The system shall never show Private or rights-Unknown images on public calculator pages.
- REQ-166 [event] When the user opens "See breakdown", the system shall list each component with quantity, unit, rate range and amount range.
- REQ-167 [always] The system shall list what is included and what is not included (for example civil work, demolition, appliances unless added).
- REQ-168 [event] When the user toggles "Include GST (18%)", the system shall add 18 % to every range.
- REQ-169 [event] When the user changes contingency (0–20 %), the system shall recompute every range.
- REQ-170 [event] When the user changes city, the system shall apply that city's factor from the rate book.
- REQ-171 [always] The system shall show "Indicative estimate — not a quotation. Final price after site measurement." on every result and PDF.
- REQ-172 [always] The system shall show the result without requiring a phone number or email.
- REQ-173 [event] When the user taps "Save estimate", the system shall store it with a reference like "EST-2026-000123" and a private share link.
- REQ-174 [event] When someone opens a share link, the system shall show the same inputs, the same rate-book version and the same totals.
- REQ-175 [unwanted] If a share link is unknown or revoked, then the system shall show "This estimate link is not available".
- REQ-176 [event] When the user taps "Download PDF", the system shall produce a branded A4 PDF with the three levels, breakdown, inclusions, exclusions and disclaimer.
- REQ-177 [event] When the user submits "Book a free consultation" with name, phone and city, the system shall create an enquiry linked to the estimate and show "Thank you — our designer will call you within one working day".
- REQ-178 [unwanted] If the phone number is not a valid 10-digit Indian mobile, then the system shall show "Enter a valid 10-digit mobile number".
- REQ-179 [event] When the same person submits the same enquiry twice within 10 minutes, the system shall keep one enquiry.
- REQ-180 [event] When the user taps "Send me this estimate", the system shall write the message to the test outbox (no real sending).

### Staff mode
- REQ-181 [event] When a signed-in consultant completes a flow, the system shall offer "Save to enquiry" linking the estimate to a new or existing enquiry.
- REQ-182 [always] The system shall list enquiries (name, phone masked to last 4 digits in lists, city, estimate, created time IST, status New / Contacted / Closed) to Owner, Consultant and Front desk.
- REQ-183 [unwanted] If an Estimator, Designer, Publisher or Finance role opens Enquiries, then the system shall return 403. (interpreted)
- REQ-184 [event] When a consultant edits a saved estimate, the system shall save a new revision and keep the earlier one.

### Rate book
- REQ-185 [always] The system shall store every rate, unit, level, assumption factor, city factor and room-share value in a versioned rate book.
- REQ-186 [event] When the Owner or Estimator edits a rate and publishes, the system shall create a new rate-book version.
- REQ-187 [unwanted] If anyone other than Owner or Estimator edits the rate book, then the system shall return 403.
- REQ-188 [unwanted] If a low rate is above its high rate, then the system shall show "Low rate must not exceed high rate".
- REQ-189 [always] The system shall keep every saved estimate on the rate-book version it was created with.
- REQ-190 [state] While the owner has not marked the starter rates reviewed, the system shall show "Starter rates — review before sharing with customers" on the rate book and staff calculator.
- REQ-191 [event] When the rate book is first created, the system shall seed the starter rates listed above and the Ceiling Studio per-design ranges.

## Quality requirements
```
Q-19 Tag: Calc.Correctness
     Scale: ₹ difference between shown totals and the formula applied to the published rate book
     Meter: tester recomputes 6 fixed scenarios (2 kitchen, 1 wardrobe, 1 living, 1 ceiling, 1 full home) from the API rate book
     Must: 0 (after the ₹1,000 rounding rule)
     Plan: 0
Q-20 Tag: Calc.Speed
     Scale: ms from changing an input to updated summary
     Meter: browser test, 10 changes
     Must: 500
     Plan: 150
Q-21 Tag: Calc.Completion
     Scale: minutes for a first-time visitor on a phone to reach a kitchen estimate
     Meter: human
     Must: 3
     Plan: 1 (estimate)
Q-22 Tag: Calc.Look
     Scale: stretched, pixelated or mislabelled result photos
     Meter: visual check at 390 and 1440 px for all five flows
     Must: 0
     Plan: 0
Q-23 Tag: Calc.Exposure
     Scale: Private / rights-Unknown images or internal fields returned by public calculator APIs
     Meter: API sweep of public routes
     Must: 0
     Plan: 0
Q-24 Tag: Calc.Stability
     Scale: totals changed when reopening a saved estimate after a rate-book edit
     Meter: save, edit rates, reopen share link
     Must: 0
     Plan: 0
Q-25 Tag: Calc.Trust
     Scale: result screens or PDFs missing the disclaimer or inclusions/exclusions
     Meter: review all five flows + PDF
     Must: 0
     Plan: 0
```
