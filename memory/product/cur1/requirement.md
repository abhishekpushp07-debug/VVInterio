# CUR1 — CTO picture review of the 1,947 waiting pictures + fill weak rooms

Version: cur1 (Dec 14 2026). Overview: [../overview.md](../overview.md) · picture plan: [../plan_pictures.md](../plan_pictures.md) (reuses ID1.20 curation queue, ID1.21 pre-approval with sampling, ID1.11–13 quality / duplicate / India-fit gates).

## Goal
The Owner will not review pictures. Every "Candidate" picture gets a final decision without the Owner and without paid AI, using the local models plus a builder visual check, and the weakest rooms and Indian styles get filled from the free libraries. Quality comes first: we never "pass them all".

## Owner decision (Dec 14 2026)
Owner said: review them yourself, use Sonnet 5.5, or pass all — CTO decides. CTO decision: local models (OpenCLIP + SigLIP, free) decide the clear cases; the builder reviews the unclear ones visually on contact sheets; Sonnet 5.5 is NOT used (paid AI stays off); "pass all" is rejected because it breaks the dated / repeat / wrong-room rules.

## Functional requirements
- REQ-718 [always] The system shall give every picture with status "Candidate" a final status of "Pre-approved" or "Rejected". 
- REQ-719 [event] When both local models agree on the room and the picture passes the quality, duplicate, dated and India-fit gates, the system shall set it "Pre-approved" with reviewer "CTO review — local models".
- REQ-720 [unwanted] If a picture fails a gate (size, blur, watermark/text, people as subject, house exterior, dated / ornate-traditional without a heritage brief, near-duplicate of a shown picture), then the system shall set it "Rejected" with the failed gate as reason.
- REQ-721 [event] When the models disagree or are unsure, the system shall put the picture on a numbered contact sheet the builder reviews visually, recording "CTO review — visual" with room, style and reason. (interpreted)
- REQ-722 [always] The system shall pre-approve only pictures with a recorded licence and credit.
- REQ-723 [always] The system shall keep the existing rules: a hero picture is used by one design only, at most 2 designs per picture, no two designs of a level share more than 1 picture.
- REQ-724 [event] When the review is done, the system shall source more free pictures (Pixabay stored copies, Unsplash hotlinks within its rate limit, Openverse, Wikimedia) for the weak rooms — pooja, utility, balcony, ceiling, TV wall, foyer — and the weak styles — Kerala, Rajasthani, Chettinad, Indian traditional, Indo-boho — through the same gates.
- REQ-725 [always] The system shall make no paid AI call during this phase.
- REQ-726 [event] When the phase ends, the system shall re-export the pictures pack so the next deploy adds the new pictures to production without changing existing ones.

## Quality
```
Q-713  Tag: Picture.Wrong       Scale: % wrong-room / dated / repeated in a 150-picture random visual sample of the newly Pre-approved   Meter: builder contact-sheet review, 1 run   Must: ≤3%   Plan: ≤1%
Q-714  Tag: Picture.Depth       Scale: shown pictures (Approved + Pre-approved)   Meter: DB count   Must: ≥1,400 (estimate)   Plan: ≥2,000
Q-715  Tag: Picture.WeakRooms   Scale: shown pictures per weak room (pooja, utility, balcony, ceiling, TV wall, foyer)   Meter: DB count   Must: ≥20 each (estimate)   Plan: ≥40 each
Q-716  Tag: Picture.WeakStyles  Scale: shown pictures per weak Indian style   Meter: DB count   Must: ≥12 each (estimate)   Plan: ≥24 each
Q-717  Tag: Picture.Rights      Scale: shown pictures without licence + credit   Meter: DB query   Must: 0   Plan: 0
Q-718  Tag: Cost.AI             Scale: paid AI calls   Meter: AI log diff   Must: 0   Plan: 0
Q-719  Tag: Safety.Existing     Scale: existing Live designs / heroes / frozen PDFs changed   Meter: before/after diff   Must: 0   Plan: 0
```
