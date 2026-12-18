# COPY1 — Flexible copying (Phase 11)

Phase version: phase-11 (copy1). Plan: /app/memory/product/plan_present2.md → "Phase 11 — COPY1". Builds on VV1 (project/towers/flats), MOD1 (models, spaces, resolver flat → model → tower → project, plans, walkthrough/gallery links), PAT1 patterns, PROD1 categories/products. Product rules: overview.md.

## Goal
Staff can take content (all of it or a chosen part: spaces, categories, patterns, products, links, plans) from any flat, model, tower or project and put it into one or many targets in a few taps. They see a clear preview, choose how conflicts are handled, and can undo it for 30 days. It stays light: files are never duplicated.

## Decisions (CTO)
- Roles: Owner and Designer can copy. Publisher, Consultant, Front desk, Estimator and Sales Manager see "View only" and get 403 on the API (interpreted).
- **Two modes:**
  - **Link (default):** the target points at the source items. A later edit at the source shows in the target.
  - **Copy:** the target gets its own editable item records that reuse the same stored file (same sha256). No bytes are duplicated.
- **Mapping:**
  - Spaces and categories map by name, ignoring case and spaces ("Living room" = "living  room").
  - Names that don't match get a mapping row: pick a target space/category, "Create new", or "Skip".
- **Conflicts** (the target already has the same item or a same-name category):
  - **Skip** (default)
  - **Replace:** the old item is archived, never deleted
  - **Add alongside**
- The preview shows exact counts per target before Apply: spaces, categories, patterns, products, links and plans to be added, replaced or skipped.
- Apply runs in the background with progress. 144 targets must finish quickly.
- **Undo:** each Apply is one batch with "Undo" for 30 days. Undo removes what was added and restores what was replaced.
- **History:** a list of batches showing who, when, source → targets, counts, Undo state.
- **Where used:** any item shows "Used in: Model A (Aqua), 37 flats, Pearl · Model P".
- **Move up/down the hierarchy:**
  - "Move to tower" or "Move to project" lifts a flat- or model-level item up, so siblings inherit it.
  - "Move down" pins it to one model.
  - Both are Link-based, and Undo works the same way.
- Independent homes (flats with no model) get "Copy from…" on their page.
- **Guards:**
  - Copying never touches family selections, confirmed versions, books or share links.
  - Test projects (uitest/tscheck) and real projects can never be mixed in one batch.
  - Copying into the real Veena Vatika needs a typed confirmation ("Veena Vatika").

## Functional requirements
- REQ-1949 [event] When an Owner or Designer taps "Copy…" on a flat, model, tower or project, the system shall open the Copy dialog with that item as the source.
- REQ-1950 [unwanted] If any other role opens Copy, then the system shall show "View only" with the API returning 403.
- REQ-1951 [always] The dialog shall offer "Everything" or "Choose" (spaces → categories → individual patterns/products, walkthrough/gallery links, plans).
- REQ-1952 [always] The dialog shall let the user pick targets: flats (multi-select, with "All flats on this model / in this tower"), models, towers, projects, or independent homes.
- REQ-1953 [always] The dialog shall default to "Link" with "Copy" as the alternative, each with a one-line hint.
- REQ-1954 [always] The system shall map spaces and categories by name, ignoring case and extra spaces.
- REQ-1955 [unwanted] If a source name has no match in a target, then the system shall show a mapping row with target choice, "Create new" or "Skip".
- REQ-1956 [always] The dialog shall offer conflict handling "Skip" (default), "Replace" or "Add alongside".
- REQ-1957 [event] When the user taps "Preview", the system shall show per-target counts of items to add, replace and skip.
- REQ-1958 [event] When the user taps "Apply", the system shall run the batch in the background with "<done>/<total> targets".
- REQ-1959 [unwanted] If a target fails during Apply, then the system shall finish the others and list the failed targets with "Retry".
- REQ-1960 [always] Copy mode shall reuse the stored file (same sha256) and never upload or duplicate bytes.
- REQ-1961 [always] Link mode shall make later source edits visible in every linked target.
- REQ-1962 [always] Replace shall archive the target's old item and never delete it.
- REQ-1963 [event] When the user taps "Undo" on a batch within 30 days, the system shall remove what it added and restore what it replaced.
- REQ-1964 [unwanted] If Undo is attempted after 30 days, then the system shall show "Undo expired".
- REQ-1965 [always] Studio shall show a Copy history: who, when, source → targets, counts, mode, Undo state.
- REQ-1966 [always] Each pattern and product shall show "Used in" with models, towers and the flat count.
- REQ-1967 [event] When the user taps "Move to tower" or "Move to project" on an item, the system shall lift it there so every child inherits it.
- REQ-1968 [event] When the user taps "Move down" on an inherited item, the system shall pin it to the chosen model only.
- REQ-1969 [always] A flat with no model shall show "Copy from…" on its page.
- REQ-1970 [always] Copying shall never change family selections, confirmed versions, books or share links.
- REQ-1971 [unwanted] If a batch mixes test (uitest/tscheck) and real projects, then the system shall refuse with "Test and real projects can't be mixed".
- REQ-1972 [unwanted] If a batch targets the real Veena Vatika, then the system shall require typing "Veena Vatika" before Apply.
- REQ-1973 [always] Each batch and each Undo shall write an audit entry.

## Quality
Q-1867 Tag: Copy.Speed  Scale: seconds to Apply a model's full content (8 spaces, 30 patterns, 300 products) to 144 flats  Meter: timing, 3 trials  Must: ≤ 30  Plan: ≤ 8
Q-1868 Tag: Copy.Preview  Scale: ms to show preview for 144 targets  Meter: browser timing, 3 trials  Must: ≤ 3000  Plan: ≤ 1000
Q-1869 Tag: Copy.Lightness  Scale: new stored bytes created by a Copy batch  Meter: storage byte count before/after  Must: 0  Plan: 0
Q-1870 Tag: Copy.Loss  Scale: items lost after Replace + Undo, or family selections/versions changed by any batch  Meter: before/after compare  Must: 0  Plan: 0
Q-1871 Tag: Copy.Accuracy  Scale: preview counts that differ from what Apply did  Meter: compare preview vs result, 5 batches  Must: 0  Plan: 0
Q-1872 Tag: Copy.Clarity  Scale: minutes for an Owner to copy Living room patterns from Model A to 3 other models unaided  Meter: human  Must: ≤ 3  Plan: ≤ 1
Q-1873 Tag: Access  Scale: non-Owner/Designer requests that change content  Meter: API per role  Must: 0  Plan: 0
Q-1874 Tag: Device.Fit  Scale: overlaps / targets < 44 px at 1024 and 390  Meter: screenshots  Must: 0  Plan: 0
