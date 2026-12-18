# SYNC1 journeys

- id: JRN-1340
  steps: Owner opens Studio → Asset sync; Marine is listed as a source.
  expected: Shows manifest revision 2, 61 files, 184,382,924 bytes, last import, all current.
- id: JRN-1341
  steps: Tap "Check for updates" on Marine with no source change.
  expected: Diff shows 61 unchanged, 0 new/updated; Approve import downloads nothing.
- id: JRN-1342
  steps: Add a test source (local fake manifest server) with 3 files, one of which matches an existing Marine file by sha256.
  expected: Diff 3 new; after Approve, 2 stored + 1 linked to the existing file (no duplicate bytes).
- id: JRN-1343
  steps: Change one file on the fake source (new sha256, same variant ID) and check again.
  expected: Diff 1 updated (v2); after Approve, v2 is current, v1 kept; Restore v1 makes it current again.
- id: JRN-1344
  steps: Make the fake source serve wrong bytes for one file.
  expected: Diff shows mismatch at source; import marks it failed with reason; current version unchanged; other files import.
- id: JRN-1345
  steps: Consultant or Designer opens Asset sync.
  expected: No access (Owner only).
- id: JRN-1346
  steps: Open the import log and download Report B.
  expected: Counts, bytes, failures, approver and time listed.
- id: JRN-1347
  steps: Open /experience/marine and a Marine media URL after SYNC1.
  expected: Works exactly as before; production settings unchanged.
