# VB1 journeys (earlier journeys stay valid unless listed in superseded)

superseded: the IND2 journeys for the Designs, Home Vibe, Room by Room and Colours sub-tabs (JRN-1608, JRN-1610, JRN-1615, JRN-1616) are replaced by Vibe Board. IND2 ♥ to a room now happens through "Use this vibe" → room picker.

- JRN-1821 · steps: open InDesign for a VV flat · expected: a single sub-tab "Vibe Board"; the hero, then the rows "For your whole home", style rows and "Colour palettes"; every approved Inspirational Board is included (41 on live; whatever the environment has); no duplicates; large cards.
- JRN-1822 · steps: tap "Show All" on a row · expected: a 5×5 grid overlay inside the presentation (4×4 at 1024, 2 columns on phone); page arrows, keys and swipe; ≤ 150 ms per page; "Back to Vibe Board"; 0 new tabs.
- JRN-1823 · steps: open the "Moonlight" board · expected: the board picture exactly as stored (same file sha); swatches; "Products in this vibe" grouped by category, each with a picture or name tile.
- JRN-1824 · steps: "Use this vibe" → Whole home · expected: in Heart, every room has Moonlight; Master bedroom, Bedroom 2 and Guest each show Moonlight's bed; Living shows its sofa; Dining shows its dining table; lights/rugs appear in the rooms they fit.
- JRN-1825 · steps: heart 3 different beds from Specific for Master bedroom, Bedroom 2 and Guest · expected: each bedroom shows its own hearted bed "You chose ♥ · replaces <Moonlight bed>"; all other Moonlight products stay.
- JRN-1826 · steps: heart a bed only for Master bedroom (fresh copy) · expected: Master bedroom shows the hearted bed; Bedroom 2 and Guest keep Moonlight's bed.
- JRN-1827 · steps: choose another board for Living only · expected: Living uses that board's products; the other rooms keep Moonlight; Undo restores Moonlight in Living.
- JRN-1828 · steps: Summary "Your choices" and Preview book · expected: a Whole home vibe page with the Moonlight picture; each room's products per the rules above; no prices.
- JRN-1829 · steps: untick a Moonlight rug in Living · expected: Living rug "Not included"; other rooms keep the rug.
- JRN-1830 · steps: an older family with earlier design/vibe/palette hearts · expected: they show as that room's vibe; DB rows unchanged.
- JRN-1831 · steps: choose a colour palette for Kitchen · expected: Kitchen shows the palette (colours); it adds no products.
- JRN-1832 · steps: Studio → Vibe search "Moonlight" · expected: the customers who chose it, with flat, rooms, date and stage, linked to profiles; the usage count on the board card; as Front desk, phones masked.
- JRN-1833 · steps: with a TV paired: open a row, Show All page 2, board detail, Use this vibe · expected: TV mirrors each within 2 s; no prices.
- JRN-1834 · steps: a board with no listed products · expected: "No products listed for this board"; it can still be used as a vibe (colours/look only).
- JRN-1835 · steps: snapshot hearts/selections/versions and board file sha before and after · expected: 0 changed; board pictures untouched.
