# P4 SPACE1 — product sizes and spacing in Present

Scope (preview only, built on VV's own fit engine geometry):
- S1.1 Present → Designs → Room by room: "Product sizes" toggle. Cards switch to the to-scale sketch with item footprints; size text W×D×H in ft-in and mm under each card.
- S1.2 "Spacing" toggle: walkway / door / opening zones shaded; narrowest gap labelled (ft-in + mm).
- S1.3 Status chip per option: Comfortable (blue) = all walkway rules met; Tight (amber) = fits only under relaxed bed rule; Not workable (red) = walkway violation. No green.
- S1.4 Room summary per option: floor sq ft, free floor sq ft and %, narrowest gap and required gap.
- S1.5 Private quantities: GET /api/fit/options/{oid}/quantities returns rft / sqft / nos per item, no prices. Owner + Consultant only (Designer 403, signed-out 401). Shown only on Studio → Fit options. Meeting / TV / PDF payloads never carry `basis` or `quantity`.
- Classic sketch (no layer params) unchanged for TV and designer page. Toggles are local, not mirrored to TV.
- No prices anywhere in Present.

Also in this stretch: A1.13 label "Use for all rooms this size (N flats)"; H1 Owner-only Handoff downloads ZIP (Studio → Assets).

Out of scope: Experience Centre geometry, costing/BOQ prices, mobile.
