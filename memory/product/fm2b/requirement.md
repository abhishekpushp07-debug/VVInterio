# FM2b — Minimum alternatives guarantee (every flat type gets enough real choices)

Version: fm2b (Dec 15 2026). Builds on FIT1 (fit engine, picture cards, rooms like yours ±4″), ENG0 (best method: gpt-image-2 + labelled grey-box + wall-by-wall description; judge Claude Opus 5.5), FM2 (choose / approve / coverage). Starts after the Owner's Dec 15 deploy.

## Owner decisions (Dec 15 2026)
- "Jaise main flat add karunga, sab kuch ka alternative, jo main 10 category hain, kam se kam 15, 15, 10, 10 rahe. Usse kam na rahe."
- 10 main categories + minimum options per applicable room: Beds 15 · Wardrobes 15 · Kitchen 15 · Sofa 15 · False ceiling 10 · TV unit 10 · Dining 10 · Crockery / bar 10 · Study 10 · Pooja 10.
- "Similar look" tier approved with size tolerance "12% plus minus chalega" — picture's room within ±12% of the real room size; never the wrong room.
- Automatic generation (way B, Universal Key — no Owner API key needed) approved with a cap of ₹10,000 per month. Owner's ChatGPT subscription cannot be connected; way A = Render session page (copy prompt → ChatGPT → drop → next slot).

## Functional requirements
### Categories and counts
- REQ-930 [always] The system shall give every room the main categories that apply to it: Bedrooms → Beds, Wardrobes, False ceiling, Study (when a desk fits); Living → Sofa, TV unit, False ceiling, Pooja (when the flat has no pooja room); Living and Dining / Dining → Dining, Crockery / bar, False ceiling; Kitchen → Kitchen; Pooja room → Pooja. (interpreted)
- REQ-931 [always] The system shall build at least 15 fitted options for Beds, Wardrobes, Kitchen and Sofa, and at least 10 for False ceiling, TV unit, Dining, Crockery / bar, Study and Pooja, in every applicable room, all passing the FIT1 fit rules.
- REQ-932 [unwanted] If a room is too small for that many genuinely different options, then the system shall show how many fit and why ("Only 6 storage options fit an 8′3″ × 8′11″ room").
### Filling order
- REQ-933 [always] The system shall fill each option in this order: exact library match → approved VV picture → a picture shared from a room within ±4″ → "Similar look" → automatic generation.
- REQ-934 [always] The system shall treat a picture as "Similar look" only when its room and level match and its room size is within ±12% of the real room; the furniture type may differ. It shall never use a picture of another room.
- REQ-935 [always] The system shall label Similar-look pictures "Similar look" in the meeting and on the TV.
### Automatic generation (Universal Key, capped)
- REQ-936 [event] When a flat type is created or its rooms change, the system shall queue generation for every option still empty after the free tiers.
- REQ-937 [always] The system shall generate with gpt-image-2 on the Universal Key using the ENG0 best method, judge each picture with Claude Opus 5.5, keep only passes and retry at most twice per option.
- REQ-938 [always] The system shall run generation behind an Owner switch "Auto-fill pictures" with a monthly cap of ₹10,000 on production; preview has its own cap of ₹1,500 for testing.
- REQ-939 [unwanted] If the month's spend reaches the cap, then the system shall stop generating, show the Owner "Monthly picture budget reached", and leave the remaining options as sketches.
- REQ-940 [always] The system shall run each queued generation exactly once even with 2 production servers (job lock).
- REQ-941 [always] The system shall tag generated pictures from their own prompt (room, size, furniture type, level) as VV originals, with no local models needed, and reuse them across rooms within ±4″.
- REQ-942 [always] The system shall show the Owner a spend page: this month's ₹, pictures made / passed, ₹ per passing picture, per flat type.
### Way A — Render session (free)
- REQ-943 [always] The system shall give a "Render session" page that shows one empty option at a time with its prompt, Copy prompt, reference sketch and a drop area, and opens the next option after each drop; dropped pictures go to Approve.
### Visibility
- REQ-944 [always] The system shall show each flat type's progress to the minimums ("Beds 15 / 15 · Pooja 7 / 10") in the flat-type library and on /studio/fit.
- REQ-945 [always] The system shall order options in the meeting: exact, VV, shared, Similar look; sketch cards last.
- REQ-946 [always] The system shall keep FIT1 / FM2 behaviour, chosen designs, active looks and frozen PDFs unchanged, build in the LG kit (light, no green), and ship generated pictures and choices in the add-only pack.

## Quality
```
Q-808  Tag: Minimums       Scale: applicable room × category cells below their minimum (excluding REQ-932 small-room cases) for OWNER-3BHK + 2 other flat types after auto-fill   Meter: coverage script   Must: 0   Plan: 0
Q-809  Tag: Similar.Right  Scale: % correct Similar-look pictures (room right, level right, size within ±12%) on a hand-checked 50   Meter: CTO / builder sheet   Must: ≥90   Plan: ≥95
Q-810  Tag: Gen.Pass       Scale: % generated pictures passing the judge   Meter: judge log   Must: reported   Plan: ≥40
Q-811  Tag: Gen.Honest     Scale: judge passes the CTO rejects on a spot-check of 20   Meter: manual review   Must: ≤2   Plan: 0
Q-812  Tag: Cost.Cap       Scale: ₹ spent per month vs cap   Meter: spend page + AI log   Must: ≤ cap (preview 1,500 / production 10,000)   Plan: ≤ 70% of cap
Q-813  Tag: Once           Scale: duplicate generations with 2 servers   Meter: double-boot + queue test   Must: 0   Plan: 0
Q-814  Tag: Safety         Scale: changed frozen PDFs / chosen designs / active looks; FIT1 / FM2 regressions   Meter: diff + tests   Must: 0   Plan: 0
```
### One-tap generation (Owner, Dec 15: "ek jagah honi chahiye — regenerate image — tab na AI kaam karega")
- REQ-947 [event] When Owner / Designer press "Regenerate image" on any option, the system shall make a new picture for it automatically (ENG0 best method), judge it, and put it on the option when it passes — no download or upload by hand; the previous picture stays in the option's history.
- REQ-948 [event] When Owner / Designer press "Generate missing" on a flat type, the system shall queue every empty option up to the minimums, within the monthly cap.
- REQ-949 [always] The system shall let the Owner pick the picture model: "Universal Key · gpt-image-2" (default, works today) or "Own OpenAI key · gpt-image-2.6" (ChatGPT Images 2.6, used when OPENAI_API_KEY is saved), and shall compare both on 10 options side by side before switching. (Astra 6.3 is OpenAI's text model; in ChatGPT the pictures come from Images 2.6.)

## Journeys
- id: JRN-621
  steps: Open /studio/fit for OWNER-3BHK after FM2b.
  expected: Every applicable room shows the 10 main categories that apply, each with progress to its minimum; small-room cases explain why fewer fit.
- id: JRN-622
  steps: Open 50 Similar-look options across 3 flat types.
  expected: ≥45 right room, right level, size within ±12%, labelled "Similar look"; never another room.
- id: JRN-623
  steps: Owner turns "Auto-fill pictures" on in preview; create a new 3BHK flat type with a 10′×12′ bedroom.
  expected: Generation queues for empty options; generated pictures pass the judge and appear labelled "VV visualisation"; progress reaches the minimums; spend shows ₹ per passing picture.
- id: JRN-624
  steps: Set the preview cap to a tiny amount and create another flat type.
  expected: Generation stops at the cap with "Monthly picture budget reached"; remaining options stay sketches.
- id: JRN-625
  steps: Boot 2 servers with jobs queued.
  expected: Each option generated once; spend counted once.
- id: JRN-626
  steps: Open the Render session page; copy a prompt; drop a picture; check the next option opens.
  expected: Dropped picture waits in Approve; next option opens automatically.
- id: JRN-627
  steps: Meeting for P-101 → InDesign Fits my rooms → Bedroom1 → Beds.
  expected: ≥15 options ordered exact, VV, shared, Similar look, sketches last; TV shows labels; no prices.
- id: JRN-628
  steps: Compare frozen PDFs, chosen designs, active looks; re-run FIT1 / FM2 checks.
  expected: No change; checks pass.
