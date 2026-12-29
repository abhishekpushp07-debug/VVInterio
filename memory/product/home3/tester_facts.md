# HOME H3 — tester facts (preview only, TEST-ONLY data)

Fixture: `/app/memory/product/home1/fixture.json` (family A = T-site model, B = OLIVE, C = no link). Owner login `owner@vvinterio.test` (see `/app/memory/test_credentials.md`).
Home designs were trimmed back to 6 hearted designs per family (A and B); every run of the backend suite adds a few more ("Ochre Evening", "Plum Dusk").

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
