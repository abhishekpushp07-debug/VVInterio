# MEAS1: Feet + inches everywhere a size is entered (Phase 45)

Phase version: phase-45 (meas1). Plan: plan_vibe.md → 45.
Source: Owner: "In the presentation module, when we add measurements to any space it asks only feet or metre; it should ask feet AND inches both, everywhere."

## Goal
Every place where staff or a family type a length asks for **feet and inches** in two boxes (ft′ + in″), the way Indian homes are measured. Every place a length is shown reads like 10′ 6″.

## CEO decisions
- **Reuse the shared web helpers.** These are `FtIn`, `split`, `join` and `ftin` in `components/sim/RoomsEditor.jsx:8-35`. Move them to a shared `components/FtIn.jsx` + `lib/ftin.js` without changing behaviour, and import them everywhere. Remove local copies such as the one at `vv/spaces.jsx:8`.
- **Inputs to change:**
  1. VV model **Spaces editor** (`vv/spaces.jsx`, the presentation-module spaces): replace the ft/m toggle with FtIn for length and width.
  2. **Your flat room edit** (`p5/YourFlat.jsx:134-135`): L and W become FtIn.
  3. **Calculators:**
     - Wardrobe/living (`calc/RoomSteps.jsx`: width, TV width/height, L, W) become FtIn.
     - Kitchen (`calc/KitchenSteps.jsx`): walls and island become FtIn, and the Feet/Metres segment goes.
  4. **Layouts measurement form** (`p4/Layouts.jsx`): the default becomes ft+in (two boxes). A small "Other unit" link keeps mm/cm/m/in for carpentry detail. (interpreted)
  5. Any other ft-only or metre input found in a sweep of the web and the mobile app: same treatment.
- **Storage is unchanged.**
  - Values are saved as decimal feet, exactly as today: `size_l`/`size_w` with `unit:"ft"`, and room `L`/`W`, calculator `inp` in ft.
  - Existing rows saved in metres (`unit:"m"`) are shown converted to ft+in. They are rewritten as ft only when staff edit and save them.
  - No bulk data migration.
- **Display.** Lengths are shown as `ftin` (10′ 6″) in:
  - the presentation: Your home and the spaces;
  - plans, the TV and the profile;
  - PDFs, where it already shows ft-in plus m. Keep it as it is.
  - Areas stay in sq ft.
- **Input rules:**
  - Inches are 0–11; typing 12 or more rolls over into feet.
  - Decimals are allowed in inches (6.5″).
  - Empty inches means 0.
  - Feet ≥ 0.
  - Each box is a numeric field, with a numeric keypad on phones.
  - Today's limits are validated on the combined value (e.g. wardrobe 2–20 ft; spaces ≤ 500 ft).
- **Mobile (Expo).** The phone equivalents get the same FtIn, using `mobile/src/format.ts`. The Expo specialist does it after the web.

## Golden rules
- No stored value changes unless staff edit it.
- Quotation maths, areas, PDFs and old frozen PDFs give identical results for the same lengths.
- Snapshot before and diff after.
- Tests on exact-ID fixtures. 0 paid AI calls.

## Functional requirements
- REQ-2720 [always] Every length input on the web and the phone shall ask for feet and inches in two boxes.
- REQ-2721 [event] When staff enter 10 ft 6 in, the system shall store 10.5 ft and show 10′ 6″.
- REQ-2722 [unwanted] If inches of 12 or more are typed, then the input shall roll them into feet.
- REQ-2723 [always] A space saved earlier in metres shall be shown in feet and inches without changing its stored value until it is edited.
- REQ-2724 [always] Quotation and calculator results shall be identical for the same length entered as ft+in or as the old decimal ft.

## Quality
```
Q-2720  Tag: MEAS1.Coverage
        Scale: length inputs still asking ft-only or metres
        Meter: code sweep + browser walk
        Must: 0
        Plan: 0
Q-2721  Tag: MEAS1.Same
        Scale: changed quotation / area / PDF results for the same lengths
        Meter: tests comparing before and after
        Must: 0
        Plan: 0
Q-2722  Tag: MEAS1.Fit
        Scale: overflow of FtIn at 390/1024/1280
        Meter: browser
        Must: 0
        Plan: 0
```
