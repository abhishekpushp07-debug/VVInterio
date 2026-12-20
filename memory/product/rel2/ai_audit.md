# REL2 paid-AI audit

Every paid call goes through an Owner switch in `paid_ai_switch` (checked in code before the call) and is logged in `ai_calls` with an estimated ₹ cost. Tests never call AI: `e1_tests/test_qa1_zero_spend.py` guards it, and every HJ2/HJ3/BOOK2 suite asserts 0 new `ai_calls`.

## Modules that can call a model
- `editorial.py`
- `eng0_ai.py`
- `growth.py`
- `helper.py`
- `hj1.py`
- `hj2.py`
- `mbr3_ai.py`
- `pdf2_ai.py`
- `pdf3_vision.py`
- `selprice.py`
- `vibe2_ai.py`

## Owner switches (now)
| Switch | State |
|---|---|
| pitch_coach | off |
| eng0_proof | off |
| mbr3 | off |
| mbr4 | off |
| mbr5 | off |
| vibe2 | off |
| vibe3 | off |
| mbr6 | off |
| mbr6b | off |
| hj | **ON** |
| pdf2 | **ON** |

`hj` is ON only because the HJ2 collection run is active (the finisher turns it OFF at 07:00 IST). `pdf2` is ON by design (`paid_ai.DEFAULT_ON`: user-triggered, runs only when staff tap Run, max $0.50 per PDF).

## Spend by kind (all time)
| Kind | Calls | ₹ |
|---|---|---|
| vibe3_image | 243 | 1,496.88 |
| vibe2_image | 243 | 1,496.88 |
| mbr3_image | 139 | 856.24 |
| mbr6_image | 129 | 794.64 |
| mbr6b_image | 110 | 677.60 |
| mbr4_image | 100 | 616.00 |
| hj1_judge | 12845 | 576.74 |
| eng0_image | 104 | 550.88 |
| mbr5_image | 83 | 511.28 |
| fm2b_image | 94 | 496.32 |
| eng0_judge | 105 | 190.04 |
| fm2b_judge | 86 | 158.51 |
| fm2b_prompt | 60 | 26.75 |
| eng0_prompts | 14 | 23.54 |
| hj2_tag | 291 | 21.01 |
| eng0_probe | 1 | 0.02 |
| narrative | 269 | 0.00 |
| growth_match | 210 | 0.00 |
| growth_spec | 270 | 0.00 |
| pdf_ai | 111 | 0.00 |
| band | 66 | 0.00 |
| growth_vision | 209 | 0.00 |

**Total ₹8,493.32** across 15782 calls. Home Jewels (HJ1+HJ2): ₹597.75 of the ₹1,000 cap.

## Findings
1. `pdf2` and `price_narrative` are default-on by design (staff-triggered, capped); everything batch-like is off. `pdf_ai` calls log ₹0 (cost not estimated) — counts only.
2. No paid call path without a switch check was found (each module above checks `paid_ai.is_on(<feature>)` or a run-scoped switch before calling).
3. Narrative / growth kinds log ₹0 (cost not estimated) — counts only.
