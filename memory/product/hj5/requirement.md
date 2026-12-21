# HJ5: Home Jewels to 2,000 premium pieces (Phase 44)

Phase version: phase-44 (hj5). Plan: plan_vibe.md → 44. Builds on HJ1/HJ2 (collector `hj1.py`, sources `ps.*`, gates, `hj_items`), HJ3 (meeting chapter) and HJ4 (uploads).
Source: Owner, 22 Dec night: "Take Home Jewels up to 2,000 images from Pinterest and free libraries. Show only quality products, nothing random or useless. It must suit upper-middle-class and upper-class homes." The Owner gave full CEO authority and said not to stop.

## Goal
The meeting's Home Jewels chapter offers about **2,000 approved, premium decor pieces**. They are spread across the categories and each one looks like it belongs in an upper-middle or upper-class Indian home.

## CEO decisions
- **Sources: free-licence libraries only.**
  - Unsplash, Pexels and Pixabay (their API licences), and Openverse / Wikimedia limited to CC0 / CC-BY / CC-BY-SA, with the credit and licence stored.
  - **No Pinterest.** Pinterest pins are other people's copyrighted photos, and scraping them breaks Pinterest's terms. Showing them to clients would put the business at risk. Pinterest-style *search phrasing* is used instead: premium query terms per category.
  - The Owner's own uploads (HJ4) count towards the 2,000.
- **Premium queries per category.** Each category uses phrasing like "luxury brass table lamp", "handcrafted marble tray", "designer ceramic vase", "antique brass urli", "rattan pendant light", "boutique hotel decor", "Indian luxury home decor".
- **Quality gates, cheapest first:**
  1. **Free metadata words.** Extend BAD_WORDS with: cheap, plastic, kids, cartoon, sale, DIY, craft, festival kitsch, people, text, logo, watermark, mockup, render-looking.
  2. **Free size gate.** The short side must be at least 1,000 px, and the aspect between 0.5 and 2.
  3. **Free sha/pHash dedupe** against all `hj_items` (including the rejected ones), so nothing is ever paid for twice.
  4. **Free composition.** The item must be the hero; reject busy room shots. Use the existing free signals.
  5. **The AI check** (the existing `hj1` check, model gemini-2.5-flash, switch `hj`). The prompt is tightened for "premium, upper-middle/upper-class Indian home, item clearly the hero, styled, well-lit". It rejects: cheap or plastic look, kitsch, clutter, the item too small, dark or blurry, people, text, festival tat.
- **Budget (hard caps):**
  - The previous HJ spend is ₹662.65 of the original ₹1,000.
  - HJ5 may spend at most **₹1,000 more** (HJ total ≤ ₹1,662.65), with a warning at ₹800.
  - The collector stops itself at the cap or at 2,000 ready, whichever comes first, and records the reason.
  - 0 paid calls in tests.
  - If the cap ends the run before 2,000, the Owner is told the count and the exact cost to finish. No silent overspend.
- **Mix.** Target about 95 per category across the 21 categories, with a minimum of 50 per category, plus up to 3 new premium categories if supply is thin:
  - "Candles & Candle Holders"
  - "Sculptures & Showpieces"
  - "Decorative Bowls"
- **Human review before approval** (the golden rule: nothing is approved unseen).
  - The builder makes review sheets of 48 tiles, numbered, with a JSON map.
  - The CEO-orchestrator reviews every sheet and sends reject lists.
  - Then everything else is approved as one reversible batch with an audit entry and Undo.
  - Re-categorise when needed, as in the 21 Dec review.
- **Storage.**
  - Supabase-first, through `supa1.asset_put("hj")`.
  - Staging files are deleted from the preview disk after storing, under the disk guard.
  - Pause the collector when free space is below 1.5 GB.
- **Live.**
  - The HJ bundle is re-published (approved-only, insert-only).
  - The Owner imports it on live through the existing Home Jewels card: the dry run shows only the new jewels to add.
  - The Live setup check becomes "Home Jewels shows N" (approved, non-test).

## Golden rules
- No change to the 372 approved jewels, their reviews and hearts, the Owner's uploads, or earlier rejects.
- Snapshot before, diff after. Small reversible pockets. Every commit stays deployable.

## Functional requirements
- REQ-2680 [always] The collector shall use only free-licence sources and store each picture's credit and licence.
- REQ-2681 [unwanted] If a candidate fails a free gate (words, size, aspect, duplicate), then the system shall reject it without a paid check.
- REQ-2682 [state] While HJ5 spend is ≥ ₹1,000, the collector shall stop and record "cap reached".
- REQ-2683 [event] When the CEO's reject list is applied, the system shall approve the rest as one batch with Undo.
- REQ-2684 [always] The meeting's Home Jewels chapter shall show only approved, non-test jewels with credit and no prices.
- REQ-2685 [event] When the HJ bundle is re-published, the live dry run shall list only jewels that live lacks.

## Quality
```
Q-2680  Tag: HJ5.Count
        Scale: approved non-test jewels
        Meter: /api/hj2/summary
        Must: ≥1,500
        Plan: 2,000
Q-2681  Tag: HJ5.Premium
        Scale: % of approved jewels a premium-decor editor would keep (CEO sheet review)
        Meter: human review of every sheet
        Must: ≥95%
        Plan: 100%
Q-2682  Tag: HJ5.Spend
        Scale: ₹ spent in HJ5
        Meter: paid_ai ledger
        Must: ≤₹1,000
        Plan: ≤₹700 (estimate)
Q-2683  Tag: HJ5.Spread
        Scale: minimum approved per category
        Meter: summary
        Must: ≥50
        Plan: ≥80
Q-2684  Tag: HJ5.Kept
        Scale: changed existing approved jewels / hearts / uploads
        Meter: snapshot diff
        Must: 0
        Plan: 0
```
