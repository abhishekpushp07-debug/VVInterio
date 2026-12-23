# LIVE3 · Walkthrough logo fix + Home Jewels rows (Owner live feedback, 23 Dec 2026)

Version: live3-v1. Context: [overview.md](../overview.md) F-95, F-96. Owner screenshot: [owner_walkthrough_logo.jpg](owner_walkthrough_logo.jpg) (VV · Olive walkthrough, full screen).

## Goal
In the presentation walkthrough the VV logo must never cover the 2D mini-plan or sit under the project name, and Home Jewels must browse like the rest of the presentation: horizontal rows per category, each with a Show All button.

## Functional requirements
Walkthrough logo (F-95)
- REQ-2730 [state] While a walkthrough is showing (360°, HD Gallery, Walk, 2D Plan, 3D Model, Film; normal or full screen), the system shall show no VV logo in the top-right corner.
- REQ-2731 [state] While a walkthrough is showing, the system shall keep the 2D mini-plan in the top-right fully visible (0 px covered by any logo or badge).
- REQ-2732 [state] While a walkthrough is showing, the system shall keep the VV logo at the top-left.
- REQ-2733 [always] The system shall show the project/tower name (e.g. "Veena Vatika · Olive") beside the top-left logo, never on top of it (0 px overlap between the name and the logo). (interpreted: Owner/Manishankar "Left me logo rahe chalega · logo ke upar naam nai chalega")
- REQ-2734 [unwanted] If the name is too long for the space beside the logo, then the system shall truncate it with "…" on one line.
- REQ-2735 [always] The system shall apply the same logo placement on the paired TV walkthrough screen. (interpreted)

Home Jewels rows (F-96)
- REQ-2736 [always] The system shall show Home Jewels in the presentation as one horizontal scroller row per category (e.g. Brass Urli, Candles, Clocks, Lamps, Mirrors, Sculptures, Trays, Vases, Wall Art …).
- REQ-2737 [always] The system shall show a "Show all (N)" button on every category row, N = that category's jewel count for the current room view.
- REQ-2738 [event] When "Show all" is tapped, the system shall open a grid of every jewel in that category with a breadcrumb "Home Jewels › <Category>" and the existing ‹ Back.
- REQ-2739 [unwanted] If a category has 0 jewels for the current room view, then the system shall hide that row.
- REQ-2740 [event] When a category chip is tapped, the system shall show that category's items as a horizontal row with its "Show all" button (no plain unbounded list). (interpreted: Owner "category me koi bhi item dikhta hai, horizontal scroller bhi nahi, Show All bhi nahi")
- REQ-2741 [always] The system shall order each row best-first (quality score, then newest), with Pinterest-reviewed and Owner uploads before weaker free-source items. (interpreted)
- REQ-2742 [always] The system shall keep hearts, ⓘ, room filter (Whole home / per room), the Show Pinterest jewels switch and the full-screen viewer working exactly as before in rows and in Show all.
- REQ-2743 [event] When the browser/phone Back is pressed inside Show all, the system shall return to the rows at the same scroll position. Unwanted partner: REQ-2744.
- REQ-2744 [unwanted] If Back is pressed on the Home Jewels rows (top level), then the system shall follow the existing chapter Back / "Leave the meeting?" rule.
- REQ-2745 [always] The system shall use the same row + Show all layout for Home Jewels on the TV screen and the phone/tablet web view (TV shows rows read-only). (interpreted)

## Quality requirements
Q-2730  Tag: Walkthrough.Visibility
        Scale: px of the 2D mini-plan covered by logo/name at 390, 768, 1024, 1280, 1920 widths
        Meter: browser screenshots + bounding-box overlap check, each width, normal + full screen
        Must: 0
        Plan: 0
Q-2731  Tag: HomeJewels.Speed
        Scale: ms from opening Home Jewels to the first 3 rows with images rendered (fixture family, 1280)
        Meter: browser timing, 3 trials, median
        Must: 2500 (estimate)
        Plan: 1200
Q-2732  Tag: HomeJewels.Images
        Scale: count of stretched, blank or broken jewel cards in rows + Show all
        Meter: browser crawl of every row and every Show all grid
        Must: 0
        Plan: 0
Q-2733  Tag: HomeJewels.Fit
        Scale: horizontal page overflow (scrollWidth − viewport) at 390 and 1280
        Meter: browser
        Must: 0 px
        Plan: 0 px
Q-2734  Tag: Trust.NoLoss
        Scale: hearts / jewel records changed by this phase
        Meter: before/after DB snapshot of jewels + hearts
        Must: 0
        Plan: 0
