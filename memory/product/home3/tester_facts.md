# HOME H3 — tester facts (preview only, TEST-ONLY data)

Fixture: `/app/memory/product/home1/fixture.json` (family A = T-site model, B = OLIVE, C = no link). Owner login `owner@vvinterio.test` (see `/app/memory/test_credentials.md`).
Home designs are kept at 6 per family (A and B). `test_tscheck_home3.py` deletes the designs it adds when it finishes; their frozen copies stay inside the versions. Test pictures are now drawn rooms in the stored colours (teal wall, walnut floor).

## What H3 changed
- **Summary** (`present2/BookDraft.jsx`, Summary chapter): each space lists its Home designs first, showing the picture, look name and colour chips. No prices. (Before this, H2 Home hearts were counted but the space still said "Nothing hearted yet".)
- **Hub** (`pre5.hub_data`): a space gets a `homes` list only when it has Home designs, and those designs are taken out of `extras`. Spaces with no Home designs keep their old shape, so existing digests don't change.
- **Confirm fingerprint**: `sel_sig` already covers every heart row and note, so adding, removing or noting a Home design moves the family on to the next version.
- **Freeze** (`home3.freeze`, run through `_safe` in `pre5._confirm`): `v.home` holds one block per Home design with `key, room_id, room, title, story, link, colours, finishes[{where, finish, hex, swatch}], picture_asset, note, at`. The picture and every swatch are copied as real objects to `home3/v/<vid>/…` (new asset id, `source: home3`, `copy_of`). Later edits never change them. The blocks are also stored in `v.rich.home` for the classic book.
- **CONF3**: if the Home part fails, `skipped` gets `home designs` with a Ref and the version still saves. A broken notes part does not drop the Home blocks.
  - Test switch: `PUT /api/home2/test/freeze-fail {"on": true}` (Owner only).
- **Older versions**: versions made before H3 have no `v.home` and their books build exactly as before.
- **Profile → Confirmed selections**: each version shows its Home designs and a list of changes since the previous version: Added, Removed and Note changed. The list only appears when both versions have `home`.
- **Design book** (`design3`/`design3_pdf`):
  - Room hero order: latest Home design, then the latest IND4 board, then the old rule.
  - The Home hero is fitted whole, never cropped.
  - The room page shows the look name, story, colour chips (first in the palette) and a Finishes list with swatch squares. Item notes print on the detail page.
  - If a frozen picture can't be read, the page says "Picture to follow" and the staff missing list gets `<room> · <look> (Home design picture)`.
- **Classic book** (`book2.vv_rich`): a "Home designs" section lists the designs by space and name. **Plain book** (`bookplain`): "Home design" rows. **Book Health**: a new "Home design sample" check after "Test book".

## Tests (always run serially with `-n 0`)
- `e1_tests/test_tscheck_home3.py`: 8 passed (both alone and together with CONF3).
- `e1_tests/home3_browser_check.py`: PASS (Summary, Profile versions and changes, Create PDF).
- Regressions that passed: home1 + home2, PDFX (updated to expect the new health line), CONF3, BOOK3, NOTE2 freeze, IND4 + HRT1.
- These fail only when run together, and pass on their own:
  - CONF3 + BOOK3 fails in the same way with or without the H3 changes. CONF3's dry run uses a new event loop, and motor stays tied to it.
  - NOTE2 + NOTE2_api + IND4 has the same kind of failure.
  - The H3 test runs compose and vv_rich in a separate process to avoid this.

## Page pictures
`/app/memory/product/home3/home_room_p*.png` (110 dpi). p8 is the Master bedroom Home room page (T-site capture shown whole, with chips and finishes). p11/p12 are the Kitchen room and detail pages.

## Review fix (Root, before the independent test)
- Root cause: the test pictures were one flat random colour, so `design3_pdf.items()` saw them as flat and drew them as 'Chosen colours & finishes' chips. The chip colour was the picture's average, not the stored colours.
- Fix (renderer only, frozen data unchanged):
  - A card with category "Home design" never goes down the flat-colour path. It is always a picture card with its own picture, look name, "Home design", colour names and note.
  - The sub-line shows the site space only when it differs from the room. `site_space` is now frozen into new Home blocks.
  - Home designs are laid out 2 per row when there are 1, 2 or 4 of them, otherwise 3 per row.
- New page pictures (`*_v2.png`):
  - `home_room_p8_v2` and `home_room_p12_v2` (v54: Kitchen, 8 cards in a 3-wide grid).
  - `home_room_p9_masterbed_details_v2` (4 cards, 2×2).
  - `home_room_kitchen5_room_v2` and `home_room_kitchen5_details_v2` (v58: 5 designs, 3 + 2).
- Q-3036 pixel checks against the stored colours:
  - Teal chip (45,126,121) vs #2D7F7A (45,127,122).
  - Walnut chip (107,73,49) vs #6B4A32 (107,74,50).
  - Floor swatch (201,179,142) vs stored swatch (200,180,140).
  - Picture wall (46,127,120) and floor (106,74,49).
