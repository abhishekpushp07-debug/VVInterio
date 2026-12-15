# PRES4 — Prices out of the meeting · Selection PDF with 2D cover, no prices · private Pricing module

Version: pres4 (Dec 15 2026). Overview: [../overview.md](../overview.md) · Owner feedback: [../owner_feedback_meeting.md](../owner_feedback_meeting.md) · Builds on PRES1 (plans), PRES2 (colours), PRES3 (items).

## Owner's words
"Do not provide the price in the PDF. Price is something which we will only quote on the phone or by messaging in the second or third meeting… Pricing should be something only private to us. It should be available as a module, but it shouldn't be part of the meeting." Cover: "the cover page had the 2D design also, so they understand this PDF is about this particular flat."

## Superseded
Every earlier journey that expects a price, the "Show prices" toggle, a price range or AI price analysis inside the meeting, on the TV, or in a NEW Selection PDF. Frozen PDFs already issued stay byte-identical.

## Functional requirements
### Meeting + TV
- REQ-847 [always] The system shall show no price, price range, budget band, "Show prices" toggle or AI price explanation anywhere in the meeting or on the paired TV.
- REQ-848 [always] The system shall keep a single Owner-only setting "Allow prices in meetings", OFF by default; while OFF no meeting or TV payload contains any price field. (interpreted)
- REQ-849 [state] While the Owner turns that setting ON, the system shall show the old "Show prices" control to the Owner and Sales Manager only, OFF at the start of every meeting. (interpreted)
### Selection PDF
- REQ-850 [always] The system shall make every NEW Selection PDF without any price, price range or AI price explanation.
- REQ-851 [always] The system shall put the flat's 2D plan on the cover of a new Selection PDF when one exists (family plan, else flat type plan; mirrored for mirrored flats), alongside the title, family, flat and design.
- REQ-852 [unwanted] If no 2D plan exists, then the system shall keep today's cover with no gap or placeholder.
- REQ-853 [always] The system shall leave every already-frozen Selection PDF byte-identical and downloadable.
### Private Pricing module
- REQ-854 [always] The system shall give each family a staff-only "Pricing" page, outside the meeting, showing the price of the current selection with on/off, added and custom items (custom items as "Rate to be added"), the range and the AI price explanation as today.
- REQ-855 [always] The system shall let Owner, Sales Manager and Consultant open Pricing; other roles get "Only sales staff can see prices".
- REQ-856 [event] When staff press "Copy price message", the system shall copy a short WhatsApp-ready text with the range and key inclusions for the 2nd / 3rd meeting.
- REQ-857 [always] The system shall never reach the Pricing page from the meeting screens or the TV.
### All
- REQ-858 [always] The system shall build in the LG kit (light, no green), make no new paid AI call except the existing user-triggered price explanation on the Pricing page, and keep FIT1 / PRES1–3 behaviour unchanged.

## Quality
```
Q-772  Tag: Price.Leak       Scale: price-bearing fields in meeting + TV API payloads and rendered text (₹, "price", "range", "budget")   Meter: payload scan + DOM scan on 3 flats   Must: 0   Plan: 0
Q-773  Tag: PDF.NoPrice      Scale: price strings in new Selection PDFs   Meter: text extraction of 3 new PDFs   Must: 0   Plan: 0
Q-774  Tag: PDF.Cover        Scale: new PDFs with a 2D plan available but missing on the cover   Meter: P-101, P-102 (mirrored), C-1102   Must: 0   Plan: 0
Q-775  Tag: PDF.Frozen       Scale: changed bytes in frozen PDFs   Meter: hash diff of all frozen PDFs   Must: 0   Plan: 0
Q-776  Tag: Pricing.Access   Scale: non-sales roles able to open Pricing   Meter: API + UI per role   Must: 0   Plan: 0
Q-777  Tag: Pricing.Match    Scale: Pricing totals differing from the engine for the same selection   Meter: 3 families   Must: 0   Plan: 0
```
