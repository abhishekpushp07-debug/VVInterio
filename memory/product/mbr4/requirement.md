# MBR4 — finish the remaining held boards (other rooms) and tidy-ups

Version: mbr4 (17 Dec 2026). This phase extends MBR3 ([../mbr3/requirement.md](../mbr3/requirement.md)). Every MBR3 rule applies unchanged: model, credit, content bans, review by eye, MB_VISIBLE, add-only pack and guard.

## Decisions (root, as CTO)
- **Budget:** the Owner-approved ₹1,500 cap is shared with MBR3. ₹643.76 is left. The hard cap stays ₹1,500 total across mbr3 and mbr4.
- **Rooms:** the remaining held boards, whatever their room, worst coverage first.
- **Content checks:** wrong-room main photo, title not matching the room, and adult photos on kids boards are checked on every board at full resolution, not on sheets.

## Functional requirements
- REQ-1260 [always] The system shall fix the board-number footer so it reads "MB-063", not "MB-MB-063", on new renders.
- REQ-1261 [event] When MB-287 is re-rendered, the system shall use a title that fits the arch template, keeping its meaning, and render it.
- REQ-1262 [always] The system shall generate AI photos for the open needs of the remaining held boards in other rooms, under the shared ₹1,500 cap.
- REQ-1263 [unwanted] If the next call would pass the shared cap, then the system shall stop with "Budget reached".
- REQ-1264 [always] The system shall review every new picture and every rescued board by eye at full resolution, recording a reason for each reject.
- REQ-1265 [always] The system shall publish approvals through MB_VISIBLE and ship them in an add-only pack.
- REQ-1266 [always] The system shall leave the 385 approved boards (except footer re-renders, if any) and the non-library boards unchanged, and switch mbr3/mbr4 OFF at the end.
- REQ-1267 [always] The system shall run the full e1 suite once at the end and record the result in the register.
