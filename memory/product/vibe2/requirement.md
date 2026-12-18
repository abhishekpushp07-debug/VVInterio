# VIBE2 — Fill the Home vibe photo gap (free repositories first, then capped AI)

Version: vibe2 (19 Dec 2026). Builds on VIBE1 ([../vibe1/requirement.md](../vibe1/requirement.md), [../vibe1/handoff.md](../vibe1/handoff.md)). Gap list: `../vibe1/needs_more_rooms.csv` (380 boards, 1,399 missing-room rows; Kids room biggest at every level, then Dining and Kitchen; Luxe has 1 approved vibe board).

## Goal
More boards, especially Luxe, get a whole-home vibe poster by adding truthful, well-matched room photos — first from free repositories, then AI-made photos for what free sources can't fill.

## Owner's words (19 Dec)
- "AI-made photos with a bigger limit"
- "Add these also from free repositories"
- "You are my CTO. You have to take all the decisions."

## Decisions (root, as CTO)
- **Order:** free repositories first (Pixabay, Unsplash, Openverse, Wikimedia Commons via the existing `pictures_sources.py` connectors, licence rules unchanged), then AI only for the rows free sources still can't fill.
- **AI cap:** a new, separate VIBE2 cap of ₹1,500 (≈240 images at ≈₹6), on its own switch `vibe2` (default OFF) and ledger kind `vibe2_image`. The old MBR cap (₹2,100) is untouched. Tests can never call it.
- **POC gate:** 10 AI images first (≈₹60). Continue only if ≥6 of 10 pass full-resolution review. Stop and report if the running pass rate falls below 50% after 40 images.
- **Targeting:** spend where it unlocks the most boards: boards missing only 1–2 rooms first; Luxe first; shared (level, room, palette family, material family) targets so one picture serves many boards.
- **Truth:** Indian apartment interiors; right room; Balcony = apartment balcony or terrace; no people, faces, readable text, logos, deities, hotels, showrooms, cafés, villas or pools; AI photos credited "AI-made for VV Interio" and tagged as AI.
- **Review:** every new picture (free or AI) is reviewed by eye at full resolution, at its on-poster crop, before approval. Then boards are recomposed, vibe posters reviewed and spot-checked (≤2 flawed per 60) exactly as VIBE1.
- Pockets: V2.1 gap targets · V2.2 free-repository harvest + review · V2.3 AI POC (10) · V2.4 AI batches to cap · V2.5 recompose + vibe review + spot check · V2.6 report.

## Functional requirements
- REQ-1530 [always] The system shall build a gap target list ranking (level, room, palette family, material family) targets by boards unlocked.
- REQ-1531 [always] The system shall search free repositories for each target before any AI generation.
- REQ-1532 [always] The system shall keep only free pictures whose licence passes the existing licence rules, with credit and licence stored.
- REQ-1533 [always] The system shall review every new picture by eye at full resolution and record a reason for each reject.
- REQ-1534 [always] The system shall make AI images only on the `vibe2` switch, which starts OFF and turns itself OFF when the batch ends.
- REQ-1535 [unwanted] If VIBE2 AI spend would exceed ₹1,500, then the system shall refuse the call and turn `vibe2` OFF.
- REQ-1536 [unwanted] If the AI POC passes fewer than 6 of 10 images, then the system shall stop AI generation and report.
- REQ-1537 [always] The system shall credit every AI picture as "AI-made for VV Interio" and tag it as AI-made.
- REQ-1538 [event] When new pictures are approved, the system shall recompose affected boards and send new vibe posters through the VIBE1 gates and review.
- REQ-1539 [always] The system shall leave MB room boards, designs, families' choices, selection PDFs, books and already-approved vibe boards' pictures unchanged unless a review rejects a picture.
- REQ-1540 [always] The system shall make no paid AI call from tests.
- REQ-1541 [always] The system shall keep every row an Indian-apartment interior: no villa, mansion, double-height foyer, cabin/lodge, restaurant/banquet, or countryside/forest/beach/sea/lawn-garden views or patios. (from iteration_77)
- REQ-1542 [always] The system shall not place two photos of the same scene (same shoot or near-identical image) on one poster. (from iteration_77)
- REQ-1543 [always] The system shall show a vibe board anywhere (Home vibe section, best match, "See the whole home", Present, mobile) only after its whole current render passed a full-resolution check; any re-render clears that check. (V2.9, root CTO decision after V2.5)
- REQ-1544 [always] Non-source rows shall use only AI photos or library pictures already on approved MB room boards. (V2.9)
- REQ-1545 [always] Non-source rows shall use only AI photos that passed review (supersedes REQ-1544's library-picture allowance); free pictures appear only in a board's own source row. (BC1c, after iteration_80: 22 of 23 posters failed, mostly on free pictures)
- REQ-1546 [always] VIBE3 AI photos run on their own switch `vibe3` and ledger kind `vibe3_image` with a hard cap of ₹1,500 (CTO, under owner's "bigger limit" approval).
- Note: both AI credit wordings ("AI-made picture · VV Interio" on older MBR photos, "AI-made for VV Interio" on VIBE2) are accepted.

## Quality
```
Q-1530 Tag: Money.Cap
       Scale: ₹ spent on vibe2_image
       Meter: ai_calls ledger sum
       Must: ≤ 1,500
       Plan: ≤ 1,200
Q-1531 Tag: Content.Truth
       Scale: flawed pictures (wrong room, people/faces, text/logos, deity, commercial, villa/pool balcony, warped CGI) per 60 approved vibe posters on independent spot check
       Meter: e2e tester + root, full resolution
       Must: ≤ 2
       Plan: 0
Q-1532 Tag: Coverage
       Scale: approved vibe boards (total / Luxe)
       Meter: GET /api/vibe count by level
       Must: 80 total / 15 Luxe (estimate)
       Plan: 150 total / 40 Luxe (estimate)
Q-1533 Tag: Credits
       Scale: pictures on approved vibe posters without author/source/licence or AI-made credit
       Meter: API scan
       Must: 0
       Plan: 0
```
