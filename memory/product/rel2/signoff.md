# REL2 Owner sign-off — 28 checks (about 45 minutes, on the tablet + TV)

Tick each one. Use a uitest family unless the check says otherwise. Nothing here changes real families.

**Studio**
1. Sign in as **mani@vvinterio.com**. The greeting says Manishankar; the home screen loads in under 2 s; the red Veena Vatika module is in the menu. (Production: owner@vvinterio.test is refused.)
2. Veena Vatika → Customers: 600+ customers appear in about a second; search a phone number, then a flat code.
3. Open a tower: flats are grouped by floor; open a model: spaces, patterns and products show with pictures.
4. Copy a pattern from a model to one uitest flat: the preview shows the counts first; History → Undo puts it back.
5. Studio → Home Jewels: categories, Review queue, Check tags, Coverage (room × category + gap report), Near-duplicates. The banner says "Approved by CTO on your behalf — review any time" once jewels are approved.
6. Un-approve 3 CTO-approved jewels, then Undo: they come back approved by "CTO (on Owner's behalf)".
7. Export CSV (Owner only): title, tags, licence, credit and source link per jewel.
8. Settings → Paid AI: every batch switch is off.
8a. Studio setup → **Fresh start**: the screen lists the groups with counts, each society with a tick (real Veena Vatika and Beautiful personal homes show **Kept**), and the Kept list. The button stays disabled until you type FRESH START. (Only press it when you mean it — a restore point is saved first and RESTORE works for 30 days.)
8b. Studio → Home Jewels → **Library bundle**: production shows what is shipped and "Import bundle"; after importing, the header count matches and **Undo import** is offered.
8c. Upload a scanned PDF to a uitest model: the page panel says "OCR: built-in" and the pictures and captions come through.

**Present (tablet + TV)**
9. Present a two-flat customer, choose the second flat: one meeting opens for that flat (Meetings shows exactly one new row).
10. Pair the TV with the 6-digit code; Welcome shows the family greeting within 2 s.
11. Your home: room sizes in feet-inches and metres; the 2D plan opens full screen; the 3D plan opens (first time loads the viewer).
12. InDesign: tap ♥ on a design → Master bedroom → "♥ Master bedroom" chip; Undo removes it.
13. Inspiration: switch Pattern / Specific / Inspirational / World of Aesthetics; aisles jump; the viewer swipes without blank frames; the TV follows.
14. Home Jewels (once approved): room chips + Whole home, "Little things that make <Room> yours", aisles, Grid toggle, filters with Clear.
15. Open a jewel: title, description, "Photo: <author> · <licence>", no prices; ♥ it (the room is pre-ticked) and Undo.
16. Heart: each room lists patterns, products, picks and jewels; "See Home Jewels for <Room>" opens that room.
17. Room complete: heart the last missing item of a room — the TV shows "<Room> is complete" for 4 s; the tablet shows a toast; doing it again shows nothing.
18. Summary: "Your choices" by room; Preview book — every page says Draft; Download draft PDF (staff) in under 20 s.
19. Book options: switch Home Jewels off → the preview drops that chapter; the Confirm sheet says "This version will leave out: Home Jewels".
20. Confirm anyway → version v1 with its own PDF; the share link shows that same book, no prices, no flat code.
21. End the meeting; it shows in Meetings with minutes and chapters visited.

**Older families and safety**
22. Open an older (pre-VV) family: Heart shows "Earlier pick" rows read-only; its default book PDF opens as before.
23. Sign in as Consultant: no Studio, no rupee figures; Present still works.
24. Sign in as Front desk: Home Jewels Studio shows "No access".
25. Phone: run the merged `phone_checklist.md` (30 checks) once on a real Android phone.
