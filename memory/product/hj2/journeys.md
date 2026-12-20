# HJ2 journeys (earlier journeys stay valid unless listed in superseded)

superseded: HJ1 journeys asserting "approved 0 / only the Owner approves in person" are refined. Delegated CTO approval is allowed with its actor label and banner, and the Owner can still un-approve.

- JRN-1675 · steps: Studio → Home Jewels → report · expected: ≥ 500 approved; every category ≥ 20 (none > 30); spend ≤ ₹1,000 cumulative; `hj` OFF.
- JRN-1676 · steps: run the food re-check on a tiny local fixture image titled "fruit basket on table" · expected: rejected "Food is the subject"; no AI call in tests.
- JRN-1677 · steps: open 5 random approved items · expected: each shows 7 tags from the vocabularies, a ≤ 6-word title and a ≤ 18-word description (no ₹ or prices), colour swatches and the author + licence credit.
- JRN-1678 · steps: open "Check tags" · expected: lists items with any tag confidence < 0.6; fixing a tag removes the item from the queue.
- JRN-1679 · steps: Designer bulk-edits placement on 3 items, then Undo · expected: saved with an audit entry; Undo restores all 3.
- JRN-1680 · steps: Owner bulk un-approves 3 CTO-approved items, then Undo · expected: they become ready, then approved again; the actor stays "CTO (on Owner's behalf)".
- JRN-1681 · steps: Designer tries Approve; Front desk tries Hold; Estimator opens the queue · expected: 403 each (Estimator gets a no-access screen).
- JRN-1682 · steps: Studio banner and an item's history · expected: "Approved by CTO on your behalf — review any time"; the history shows the actor and time.
- JRN-1683 · steps: open Coverage · expected: room × category counts plus a gap report listing any cell below the target.
- JRN-1684 · steps: open Near-duplicates · expected: pairs with pHash ≤ 10 shown side by side with Keep / Reject; 0 pairs ≤ 6 among approved.
- JRN-1685 · steps: open an item → Similar · expected: up to 8 similar items by tags + colour, none identical.
- JRN-1686 · steps: Owner → Export CSV · expected: a CSV with one row per item: tags, title, licence, credit, source URL.
- JRN-1687 · steps: open Present / TV / share / book for any family · expected: no Home Jewels anywhere yet.
- JRN-1688 · steps: run the HJ test suite · expected: passes with tiny local images; the paid-AI gate shows 0 calls.
