# ENG0 — Owner plan: how each room was read (corrections and assumptions)

Source: [owner_plan_3bhk.jpg](owner_plan_3bhk.jpg). Stored geometry is in `backend/eng0_owner_plan.py`, mirrored to `db.eng0_plan`. Axes: x runs left→right, y runs bottom→top (feet). Walls: N = top, S = bottom, W = left, E = right.

| Room | Stored as | Matches transcription | Corrections / assumptions |
|---|---|---|---|
| Living and Dining | 17′8″ × 12′6″, with a cut-out of 8′8″ × 2′8″ at the bottom-left (kitchen bite) → left wall 9′10″ | Yes: sizes, entrance on the left wall (opens inward), window on the top wall, small window on the bottom wall | **Assumption:** the 4′1″ kitchen opening and the 1′4″ strip by the small window are modelled as one 2′8″ opening at the bottom-left. **Check:** the passage to the bedrooms is stored as 2′11″ (scaled from the drawing), not the transcribed 2′4″. Owner to confirm. **Added from the image:** small-bedroom door on the top wall (opens outward) and common-toilet door on the bottom-right (opens outward). Both are kept clear by the fit engine. |
| Kitchen | 8′3″ × 5′11″ | Yes | **Assumption:** the right wall's split is estimated from the drawing, not labelled: window 1′8″ at the bottom, opening to the living room 2′11″ above it. |
| Bedroom (small) | 8′3″ × 8′11″ | Yes: top 6′5″ + shaft | **Assumption:** the shaft at the top-left is estimated at ≈1′10″ × 8″ (dark block on the plan). The door is on the bottom wall (opens inward); the window is on the right wall, 4′9″ (scaled). |
| Bedroom1 | 10′4″ wide × 13′4″ deep, with a 7′0″ × 2′4″ notch at the bottom-right | Yes: "10′4″ × 11′0″, left wall 13′4″, notch 7′0″". Stored as the full L-shape, so the 11′0″ is the depth beside the notch | **Assumption:** the window (4′0″, left wall) and the balcony-door width (2′6″, top-right) are scaled from the drawing; neither is labelled. The door from the passage is 3′3″ at the bottom-left. |
| Master Bedroom | 14′9″ × 11′0″, with a 3′9″ × 2′4″ notch at the top-left → left part 8′8″ | Yes | **Assumption:** the window on the right wall (5′4″) is scaled from the drawing. The entry door (3′8″) sits in the notch step at the top-left. The balcony door is at the top-right and the toilet door at the bottom-right (opens outward, kept clear). |
| Balcony 1, Com Toilet, Toilet | Sizes only (3′11″ × 11′0″, 9′3″ × 4′0″, 8′7″ × 4′0″) | Yes | Outside the 5 fit categories, so no fitted options. |

The engine's sketches print each room's assumption note. Only these points were guessed. Everything else was read straight from the labelled sizes and drawn openings.
