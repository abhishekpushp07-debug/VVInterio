# CONT1 · Premium content: False ceiling, Bedside tables, Beds, Home Jewels quality (Owner, 23 Dec 2026)

Version: cont1-v1. Context: [overview.md](../overview.md) F-97, F-98. Paid AI rules: overview Integrations "AI imagery". Review flow = the HJ5 sheet process (CEO reviews contact sheets; audit-first batch + Undo).

## Goal
Make False ceiling (Inspirational + World of Aesthetics), Bedside tables and Beds look premium and unique for upper-middle / upper-class Indian homes, and lift Home Jewels quality — by hiding weak pictures (reversibly) and adding CEO-reviewed new designs.

## Decisions (CTO, Owner gave full authority)
- Paid AI cap for CONT1: ₹1,500 total (Universal Key; GPT Image 1 or Gemini Nano Banana, builder's choice per quality). Pilot first (6 per category) → CEO review → scale only the prompts that pass. Automated tests: 0 paid AI calls.
- New AI designs carry the label "AI concept — VV Interio" and stay hidden until the CEO approves them on a sheet.
- Weak existing pictures are hidden from presentation only (display-only flag). Records, assets, hearts, confirmed versions and PDFs are never deleted or changed.
- A picture a family has already hearted stays visible to that family.

## Functional requirements
Audit (F-97)
- REQ-2750 [always] The system shall produce an audit of False ceiling (Inspirational tab and WoA tab), Bedside tables, Beds/Bed frames/Headboards and Home Jewels free-source items: count, source, quality score, duplicate groups.
- REQ-2751 [always] The system shall produce numbered contact sheets (PNG + tile→id JSON) of every item in those sets, weakest first, for CEO review.

Curation (F-97)
- REQ-2752 [event] When the CEO's hide list for a sheet is applied, the system shall hide exactly those items from Presentation, TV, book and public Inspiration in one audited batch with an Undo id. Unwanted partner: REQ-2753.
- REQ-2753 [unwanted] If saving the audit record fails, then the system shall change 0 item statuses.
- REQ-2754 [state] While an item is hidden by CONT1, the system shall keep showing it to any family that hearted it before the hide.

New designs (F-97)
- REQ-2755 [always] The system shall generate new False ceiling designs (living, master bedroom, dining, foyer; cove, coffered, wooden-rafter, curved, back-lit, panelled), each a single clean photoreal render with no text or watermark. (interpreted)
- REQ-2756 [always] The system shall generate new Bedside table designs (fluted, brass-inlay, cane, marble-top, floating, curved, two-tone, wall-hung), each the hero of the picture. (interpreted)
- REQ-2757 [always] The system shall generate new Bed designs (channel-tufted, wingback, cane, canopy, panelled headboard, curved, upholstered platform), each the hero of the picture. (interpreted)
- REQ-2758 [event] When a design is approved by the CEO, the system shall show it in World of Aesthetics and Inspirational under its category, ahead of older weaker items. Unwanted partner: REQ-2759.
- REQ-2759 [unwanted] If a generated image has text, a watermark, a distorted object, a person, or a short side under 1024 px, then the system shall drop it before the sheet.
- REQ-2760 [unwanted] If CONT1 paid AI spend would pass ₹1,500, then the system shall stop generating and report the spend.

Home Jewels quality (F-98)
- REQ-2761 [event] When the CEO's hide list for the free-source Home Jewels sheets is applied, the system shall hide those jewels from meetings in one audited batch with Undo. Unwanted partner: REQ-2753.
- REQ-2762 [always] The system shall leave Pinterest-reviewed and Owner-uploaded jewels unchanged in CONT1. (interpreted)

## Quality requirements
Q-2750  Tag: Content.Premium
        Scale: % of visible items in each target category that the CEO rates premium on the final sheet
        Meter: human (CEO sheet review)
        Must: 85 %
        Plan: 95 %
Q-2751  Tag: Content.Depth
        Scale: approved visible items per category after CONT1
        Meter: DB count
        Must: False ceiling ≥ 60 in Inspirational, Bedside tables ≥ 30, Beds ≥ 30 (estimate)
        Plan: ≥ 100 / 50 / 50
Q-2752  Tag: Cost.AI
        Scale: ₹ spent on paid AI in CONT1
        Meter: spend ledger
        Must: ≤ 1,500
        Plan: ≤ 1,000
Q-2753  Tag: Trust.NoLoss
        Scale: deleted/changed records, assets, hearts, versions, PDFs
        Meter: before/after snapshot
        Must: 0
        Plan: 0
Q-2754  Tag: Content.Images
        Scale: broken, stretched or blank cards in the target categories
        Meter: browser crawl of WoA + Inspirational categories
        Must: 0
        Plan: 0
