# MBR5 — finish the 29 held room boards (Master bedroom, Dining, Living, Kitchen)

Version: mbr5 (18 Dec 2026). Extends MBR4 ([../mbr4/requirement.md](../mbr4/requirement.md)). Every MBR3/MBR4 rule applies unchanged: model, credit, content bans, review by eye at full resolution, MB_VISIBLE, add-only pack and guard.

## Owner's words
"I increased the limit by 600"

## Decisions (root, as CTO)
- The shared AI photo cap becomes ₹2,100 across mbr3, mbr4 and mbr5. ₹627.76 is left.
- The run goes in this order: Master bedroom → Living → Dining → Kitchen. If the budget ends first, it stops with "Budget reached".
- Every new board is reviewed on its own at full resolution for a wrong-room main photo, a title that doesn't fit the room, and people, text or logos.

## Functional requirements
- REQ-1300 [always] The system shall raise the shared cap to ₹2,100 and show "₹x of ₹2,100" on the Held tab.
- REQ-1301 [always] The system shall generate only the open needs of the 29 held Master bedroom, Living, Dining and Kitchen boards.
- REQ-1302 [unwanted] If the next call would pass ₹2,100, then the system shall stop with "Budget reached".
- REQ-1303 [always] The system shall approve only boards that pass review by eye. Each reject gets a reason.
- REQ-1304 [always] The system shall publish approvals through MB_VISIBLE and ship them in an add-only pack.
- REQ-1305 [always] The system shall switch mbr5 OFF at the end and leave the 415 approved and non-library boards unchanged.
