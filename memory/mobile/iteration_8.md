# Iteration 8 — APP7
See /app/memory/product/app7/tester_facts.md for the full screen/testID map and verification.
- New: src/p2/notes2.tsx (NOTE2 store + NotesButton + StepNotesPanel + ItemNote + StepNotesSummary + setRoomInView), src/p2/homeboards.tsx (IND4 Home ♥ + viewer).
- ConfirmControl exported from src/p2/heart.tsx; used by VvTools (Heart) and FinalConfirm (Summary).
- No new dependencies.
- Known gaps: real Confirm press not run (fixture safety); Keep/Delete + Undo not screenshotted; TV mirror unchecked; Show-all Back scrolls to the row.
