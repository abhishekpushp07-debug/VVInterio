# A1.4 — VV asset card vs Experience `draft.schema.json` (A1.04)

Source compared: `/tmp/marine/a004/z/draft.schema.json` (SHA-checked staging) against `asset_card.schema.json` (copy used by the backend: `backend/schemas/asset_card.schema.json`, identical bytes).

## Shape
- **Experience draft** = one document per batch: `cards[]`, `rooms[]`, `items[]`, `observations[]`, plus `cardVersion` (1), `revision`, `sourceManifestSha256`, `coordinateSystem`, `itemCoordinates`, `roomEvidence`.
- **VV card** = one document per asset. The importer accepts either shape; a draft document is split into one VV card per `cards[]` entry, with its room and items copied in by `roomId` / `itemIds`.

## Field mapping (draft → VV)
| Draft | VV card | Note |
|---|---|---|
| cards[].assetId, kind, source, credit, licence, title, level, roomType, captureNotes | same names | licence + credit are reviewed separately from schema validity |
| cards[].variants[].stableVariantId | variants[].stableVariantId | kept forever; later files are new versions under it |
| cards[].retired | action "retire" → status retired | hidden, history kept |
| cards[].posterStableVariantId | supporting variant (role poster) | stored exactly once |
| rooms[].lengthMm / widthMm / heightMm | room.L / W / H (mm) | unknown stays null; never inferred |
| rooms[].doors / windows / passages | room.openings[] (kind, wall, at, width, height, sill, swing) | |
| items[] / observations[] (optionType, widthMm, depthMm, heightMm, xMm, yMm, rotationDeg, mountHeightMm, openingZone, useZone, finish, itemId) | items[] W/D/H, x/y/rotation/mountHeight, zones, finish, itemId | `visible` + `confirmed`: an unconfirmed item can never be claimed visible |
| sourceManifestSha256 | import manifest digest (checked: Marine v2 `ab15c83934e678db6e8…`) | |

## Only in the draft (not stored on VV cards yet)
`coordinateSystem`, `itemCoordinates`, `roomEvidence`, `rooms[].outlinedPlanXY`, `rooms[].rail`, `items[].modelBounds`, `items[].qualityFlags`, `items[].siteVerified`, `items[].basis`, `cards[].cues`, `durationSeconds`, `pagePath`, `visibility`, `batch`, `caption`. They are not carried onto VV cards in this pocket; listed here so the gap is visible (a later pocket maps them when v3 cards arrive).

## Only in VV
`collection`, `mediaChecked`, `variants[].path/url/bytes/sha256/width/height`, room `openings[]` as one list.

## Never in either
Prices and placements (rejected by both schemas). Quantities live only in the private measure sheet (`measure_sheet.schema.json`: rft / sqft / nos, quantity, spec).
