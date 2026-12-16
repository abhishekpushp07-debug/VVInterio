# MBR2 R2.4 — free-licence sourcing for the held boards (17 Dec 2026)

Driver: `curation_env/mbr2_source.py` (curation venv; the local CLIP gates stay preview-only and never go in requirements.txt). 59 queries over the 10 room focuses, weighted by the Held tab (Bath 41 boards … Pooja 7). Target: 500 new candidates. 297 search calls. No paid AI.

| Source | Result | Usable? |
|---|---|---|
| Pixabay | 1,241 fetched → 1,123 rejected (auto gates + eye) → **113 approved** | yes (stored copy, Pixabay Content License) |
| Wikimedia Commons | 897 fetched → 863 rejected → **24 approved**, 10 left as Candidates (ceiling / wardrobe rooms no board uses) | yes, but most results were museum rooms, archive prints or black-and-white |
| Openverse | 49 fetched (2 searches failed with HTTP errors) → 38 rejected → **11 approved** | yes, low yield |
| Unsplash | **not used** | no: its API terms only allow hotlinking, and a rendered board needs a stored copy |
| VV own | **nothing new**: all 197 VV photos (151 uploads + 46 vault) are already Superseded by their stored versions in the pool | — |
| Pinterest, Google Images | **never used** | no reuse licence (root decision) |

Gates, in order:
1. Automatic gates (`pictures_job`): licence, resolution, aspect ratio, blur, watermark or text, people as the main subject, not a home interior, duplicate. These made 1,687 rejects.
2. Rights: pictures with no author, source or licence are discarded. 2 were discarded this way.
3. Review by eye: 11 contact sheets in `mbr2/pictures/sheet_NN.jpg` with their index files `sheet_NN.json`. The decisions are in `dec_NN.json`, and every reject has a reason (for example "museum / stately room, not a home", "close-up / product detail, no room", "black-and-white", "people as main subject", "garden or park, not a home balcony"). This made 337 rejects. 25 pictures were skipped and left as Candidates because no held board uses their room (ceiling, wardrobe).

Approved: **148 pictures**, each with author, source page and licence. By room: living 37, balcony 37, bath 32, dining 15, foyer 6, master bedroom 6 + bedroom 5, study 4, kids 3, kitchens 3. Their copies are marked `classification: reviewed (MBR2)`.

Open needs that sourcing could not meet:
- Study, kids, kitchen and Pooja got very few new pictures. Free sources returned mostly offices, toys, close-ups and museum rooms.
- These boards stay held unless the existing pool can honestly compose them (see R2.5).
