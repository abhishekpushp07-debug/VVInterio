# SUPA1 journeys

- id: JRN-1380
  steps: Owner opens Studio → Asset sync → Storage.
  expected: "Supabase connected · bucket vv-assets ok" with usage, and Emergent usage; no key value shown anywhere.
- id: JRN-1381
  steps: Owner taps "Mirror to Supabase" on Marine.
  expected: Progress; each of 61 files copied once and verified; files over the plan's size limit (if any) listed as "kept on Emergent" with reason; rerun copies 0.
- id: JRN-1382
  steps: Open /experience/marine and a film seek after the mirror.
  expected: Same URLs; 360, model, walk, films (Range 206), downloads all work; served from Supabase for mirrored files.
- id: JRN-1383
  steps: Upload 3 patterns and 3 products on a uitest model.
  expected: Saved in Supabase (records say store supabase); cards, details and packs work as before.
- id: JRN-1384
  steps: Make Supabase unreachable (test switch) and upload one product.
  expected: Saved on Emergent with a Studio warning; existing Supabase-served files fall back to Emergent copies where present.
- id: JRN-1385
  steps: Inspect browser network and backend logs during the journeys.
  expected: The service-role key never appears; browsers only see VV URLs or short-lived signed URLs.
- id: JRN-1386
  steps: Crawl all known media/asset URLs (boards, Specific pictures, books, share links, Marine) before and after.
  expected: 0 broken; nothing deleted from either store.
