# LIVE1 journeys (earlier journeys stay valid unless listed in superseded)

superseded: none.

- JRN-1840 · steps: as the Owner, open Studio → Image library (or staff WoA) where an asset's stored file was removed (test fixture) · expected: a "Picture missing · Re-upload" tile with the title; no broken-image icon; it is listed once in Studio → Missing pictures with where it was seen.
- JRN-1841 · steps: click Re-upload on that tile → pick a picture → confirm · expected: in ≤3 taps the picture shows; the asset id and key are the same; a board, heart or WoA card using it shows the new picture; Undo restores the previous reference; confirmed version SHAs are unchanged.
- JRN-1842 · steps: open the same missing asset in a meeting, on the TV and in the book preview · expected: the customer fallback (backup image or neutral titled tile); no "Re-upload" text; no broken icon.
- JRN-1843 · steps: Studio → Missing pictures → Mark as gone on one entry · expected: it leaves the list; staff tiles show "Picture removed"; nothing is deleted from history.
- JRN-1844 · steps: Owner signs in after a new deploy (simulate a version change) · expected: Live setup opens with steps 1–6; each auto-ticks from real state (Owner login ✓, Supabase uploads ✓ with time, import status, live reader status, Fresh start shown as status only); "Go there" opens each place; dismiss keeps it closed until the next deploy.
- JRN-1845 · steps: Owner runs Import library from preview (throwaway or fixture bundle) and watches the card · expected: a progress bar with stage names, counts and an estimate, updating every ≤5 s; a reload mid-run shows the same progress; a second Start is refused; at the end "Done" with counts and Undo; Live setup step 3 is ticked.
- JRN-1846 · steps: force a failure in the "crops" stage (test hook) · expected: "Import stopped at Crops — Ref XXXXXXXX"; data as before that stage; Retry resumes from Crops.
- JRN-1847 · steps: Consultant or Front desk opens Live setup or Import · expected: no link visible; the API returns 403. A Designer can re-upload missing pictures; an Estimator cannot.

## Phase 38 addendum
- JRN-1910 · steps: as the Owner, simulate a new deploy → Live setup · expected: steps appear in order (storage, Library, Home Jewels, Vibe boards, the "504 vibes" check, the "372 jewels" check); on a throwaway "live" DB they tick as each import completes.
- JRN-1911 · steps: run the Vibe boards and Home Jewels imports on a throwaway DB from their cards · expected: "Working…" then "Done" without a reload; a forced failure shows "Stopped · Ref …" and nothing changes.
- JRN-1912 · steps: a fixture family hearts 3 Home Jewels → Confirm → profile Create PDF · expected: the PDF has a Home Jewels page with 3 photos, names, credits and rooms, and no prices; a version without jewels has no such page.
- JRN-1913 · steps: run the VVC2 suite and then the snapshot diff · expected: 0 non-registered families are gone; the snapshot lists the id, name and site of every record.
