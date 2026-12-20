# NOTE1 journeys (earlier journeys stay valid unless listed in superseded)

superseded: the p7 Review journeys that treat Remarks as a single free-text box. It is now a numbered list; the old text is kept as point 1.

- JRN-1764 · steps: Summary → Notes → Living room: type "Add a fan to living room", Enter, "Warm lights", Enter, "Keep TV wall plain" → Save · expected: shown as 1, 2, 3; "Saved · <time>"; a reload shows the same.
- JRN-1765 · steps: Backspace on an empty 4th point; drag 3 above 1; paste 2 lines → Save · expected: the empty point is removed; the order is saved; the pasted lines become 2 points; the numbers update.
- JRN-1766 · steps: edit Kitchen without saving, press Next room, then try to leave the Summary · expected: Kitchen shows "Unsaved changes"; leaving asks "Save Kitchen notes?".
- JRN-1767 · steps: Remarks: add 2 numbered points → Save · expected: 1, 2 shown; saved; calm layout, readable in light and dark at 1280/1024/390.
- JRN-1768 · steps: an older family with an existing p7 remark → Summary · expected: the old remark is point 1; the old field stays intact in the DB.
- JRN-1769 · steps: make saving fail · expected: "Couldn't save — try again. Ref XXXXXXXX"; the typed text stays.
- JRN-1770 · steps: Preview book / Download draft PDF, then Confirm · expected: numbered notes on each room page (or a "Notes · <Room>" page), a final Remarks page; earlier versions' SHA unchanged.
