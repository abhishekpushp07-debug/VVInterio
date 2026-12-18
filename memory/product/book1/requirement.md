# BOOK1 — "Your beautiful home as imagined" (Summary becomes a book)

Version: book1 (18 Dec 2026). Programme: [../plan_inspiration.md](../plan_inspiration.md). Builds on the SIM2 Summary chapter, the Selection PDF (frozen PDFs untouched), INSP2 and POOL1 hearts, Designs choices, Colours and mood boards, and the TV mirror.

## Owner's words
"Summary is a beautiful book named as - Your beautiful home as imagined"

## Decisions (root, as CTO)
- **The Summary chapter becomes a book.** Its title is "Your beautiful home as imagined", with "आपका सुंदर घर, जैसा सोचा" beneath it. Staff turn pages with swipe, arrows or the keyboard. The TV mirrors the open spread.
- **Pages, in order:**
  1. **Cover:** the family name, society · tower · flat, the date, and a hero picture (the chosen design's living room, or the family's top-hearted picture).
  2. **"Your home":** flat plan thumbnail, rooms with sizes (ft-in).
  3. **One spread per room in flat order:**
     - the chosen design's picture for that room
     - hearted pictures for that room, from Specific, Inspirational and WoA, at most 6, largest first
     - the room's mood board and colours with named swatches
     - materials
     - the items chosen in "Choose items" (names only)
     - fit status words (Comfortable / Tight) where known
  4. **"Your palette":** the colours and materials gathered from the whole home.
  5. **"Inspirations you loved":** hearts that don't belong to a room.
  6. **Closing page:** "Designed with you by VV Interio", studio contact, and space for signatures.
- **Empty rooms:** a room with nothing chosen or hearted gets a gentle page: "We'll design this room together next". It is never left blank.
- **Book PDF:** "Download book" makes an A4 landscape PDF of the same pages, with pictures at print quality and page numbers. It becomes the family's new Summary PDF. Existing frozen selection PDFs stay unchanged and downloadable.
- **Sharing:** the FM5 share link shows the book (read-only) instead of the plain list. Staff can still switch back to the old list view.
- **No prices** anywhere in the book or its PDF.

## Functional requirements
- REQ-1440 [always] The system shall render the Summary chapter as a book titled "Your beautiful home as imagined" (with the Hindi line), with page-turn by swipe, arrows and keyboard.
- REQ-1441 [always] The system shall build the pages in this order: cover, Your home, one spread per room in flat order, Your palette, Inspirations you loved, closing page.
- REQ-1442 [always] The system shall fill each room spread with the chosen design picture, up to 6 hearted pictures for that room (largest first), the mood board and named colours, materials, chosen item names and fit status words where known.
- REQ-1443 [state] While a room has nothing chosen or hearted, the system shall show "We'll design this room together next" on its page.
- REQ-1444 [event] When staff turn a page with the TV mirror on, the system shall show the same spread on the TV.
- REQ-1445 [event] When staff tap "Download book", the system shall produce an A4 landscape PDF of the same pages with print-quality pictures and page numbers.
- REQ-1446 [always] The system shall keep existing frozen selection PDFs unchanged and downloadable.
- REQ-1447 [event] When a family opens their FM5 share link, the system shall show the book read-only.
- REQ-1448 [always] The system shall show no prices anywhere in the book, its PDF or the share page.
- REQ-1449 [always] The system shall update the book live as hearts and choices change during the meeting.
- REQ-1450 [always] The system shall leave the other chapters, APIs and the mobile app unchanged.

## Quality
```
Q-1440 Tag: Beauty
       Scale: book PDF pages with clipped text, stretched pictures, or blank areas > 30% of a page
       Meter: render to images, review by eye
       Must: 0
       Plan: 0
Q-1441 Tag: Speed
       Scale: seconds from opening Summary to the cover visible (3 BHK, 20 hearts)
       Meter: browser, 3 trials
       Must: 3
       Plan: 1.5
Q-1442 Tag: PDF.Speed
       Scale: seconds to generate the book PDF (3 BHK, 20 hearts)
       Meter: timed, 3 trials
       Must: 30
       Plan: 12
Q-1443 Tag: Delight
       Scale: Owner's judgement "this is a beautiful book" on first view
       Meter: human (Owner)
       Must: yes
```
