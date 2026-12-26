# BOOK3 · Design books in Veena Vatika + a more beautiful, detailed final-design PDF (Owner, 24 Dec 2026)

Version: book3-v1. Context: [overview.md](../overview.md) F-102. Builds on MEET3 (Confirm freezes a version; profile → Confirmed selections → Create PDF / Download / Make again r2, r3; VV book built from frozen version data, `de21435`), NOTE2 (notes frozen into the version and printed), CONF2, MEAS1 (ft-in), LIVE1 (Home Jewels page in the PDF), logo on the cover and footer.

Owner: "PDF kahan banega? Customer profile par, ya Veena Vatika module mein koi sub-section do jahan family ke naam ke aage final design ka PDF book generate karne ka option ho. Beautiful, aesthetic and detailed."
Owner follow-up (book3-v2): "Jab ban chuka hai toh usi ko better karo." → SCOPE CHANGE: no new Design books section and no new buttons. Improve the EXISTING book made from profile → Confirmed selections (Create PDF / Download / Make again). REQ-2840..2849 are DEFERRED (not built); REQ-2850..2857 are the phase.

## Goal
From one place in Veena Vatika the consultant sees every family and, next to the family's name, makes, views and downloads its final-design PDF book. The book looks like a premium design studio's book, with full detail for every room.

## Functional requirements
Design books section
- REQ-2840 [always] The system shall add a "Design books" sub-section to the Veena Vatika module, listing every Family of Veena Vatika with: family name, tower and flat number, flat type, latest confirmed version, and book status.
- REQ-2841 [always] The system shall show book status as one of: "Confirm in the meeting first", "Ready to make", "Making… N%", "Ready · rN · <date>", "Out of date · new version N" or "Couldn't make · Retry".
- REQ-2842 [event] When "Make PDF book" is tapped next to a family, the system shall build the book from that family's latest confirmed version in the background and update the row's status without a page reload.
- REQ-2843 [state] While a family's book is ready, the system shall show View (in-app reader, no new tab), Download, Share on WhatsApp (existing share-link rules) and "Make again".
- REQ-2844 [state] While a family has no confirmed version, the system shall show "Confirm in the meeting first" with "Open meeting" and "Open profile" buttons instead of Make.
- REQ-2845 [always] The system shall let the list be searched by family name, phone, tower or flat number, and filtered by status and tower.
- REQ-2846 [always] The system shall also show a "PDF book" button next to each family's name in the Families of Veena Vatika list and in the family profile header, opening the same actions.
- REQ-2847 [always] The system shall keep the profile's Confirmed selections (Create PDF, Download, Make again, older copies) working exactly as today, and both places shall show the same books.
- REQ-2848 [always] The system shall apply the same roles as Confirmed selections today; Front desk shall not see money pages (books carry no amounts).
- REQ-2849 [unwanted] If making a book fails, then the system shall keep the earlier copies, show "Couldn't make · Ref <x> · Retry", and log it.

The book (beautiful, aesthetic, detailed)
- REQ-2850 [always] The system shall build the book with: cover (VV Interio logo, family name, tower · flat, flat type, version and date, a hero render of the home); contents; "Your home" (room list with sizes in ft-in and m, room plan/2D plan if available); one section per room; Home Jewels; colours and materials; notes; closing page with VV Interio contact details from the brand kit.
- REQ-2851 [always] The system shall give each room section: room name and size, the chosen design/look as a large hero image, every kept item with image, name, category, material/finish and size where known, the room's colour palette swatches, and the room's notes and item notes.
- REQ-2852 [always] The system shall show "What the family said" (NOTE2 step + item notes, NOTE1 room notes, Remarks) from the frozen version.
- REQ-2853 [always] The system shall leave out every amount, price, rate and GST from the book.
- REQ-2854 [always] The system shall use the frozen version only, so a book made later for version N looks the same as one made at confirm time; older versions without a snapshot keep the label "Built from current choices".
- REQ-2855 [always] The system shall use one consistent premium layout: calm background, generous margins, one display serif + one clean sans, page numbers and logo in the footer, no stretched, cropped-badly or blurry images, no empty pages.
- REQ-2856 [unwanted] If an item's image is missing, then the system shall show a calm tile with the item name, never a broken image, and list it for staff in Missing pictures.
- REQ-2857 [always] The system shall build the book with 0 paid AI calls.

## Quality requirements
Q-2840  Tag: Book.Beauty
        Scale: Owner/CEO rating of a sample book (fixture family) against REQ-2850/2851/2855 on a 1–10 scale
        Meter: human review of page thumbnails
        Must: 8
        Plan: 9
Q-2841  Tag: Book.Speed
        Scale: s from "Make PDF book" to "Ready" for a family with ~8 rooms and ~60 kept items
        Meter: timed on preview, 3 runs
        Must: 90 (estimate)
        Plan: 45
Q-2842  Tag: Book.Size
        Scale: MB of that book
        Meter: file size
        Must: 25
        Plan: 12
Q-2843  Tag: Book.Leak
        Scale: count of ₹ / price / rate / GST strings in the book text
        Meter: PDF text extraction
        Must: 0
        Plan: 0
Q-2844  Tag: Book.Images
        Scale: broken, stretched or blank images in the book
        Meter: page render check
        Must: 0
        Plan: 0
Q-2845  Tag: Trust.NoLoss
        Scale: older book copies, versions, hearts or notes changed
        Meter: before/after snapshot
        Must: 0
        Plan: 0
