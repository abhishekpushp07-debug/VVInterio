# Test fixtures (uitest / tscheck / sdet — preview only, never real families). No tokens or passwords here; accounts are in test_credentials.md.

| Fixture | Script | What |
|---|---|---|
| uitest BOOK2 | `e1_tests/uitest_book2_fixture.py` | VV A (8 rooms, 41 hearts, gallery, 2D plan), VV B (same model), VV C (missing Study · Wall art), Older family |
| uitest HJ3 | `e1_tests/uitest_hj3_fixture.py [--reset]` | 14 tiny approved jewels `uhj3-00…13`, 1 ready, 1 rejected; reset clears jewel hearts + moments |
| uitest HRT1 | `e1_tests/uitest_hrt1_fixture.py` | 2 VV customers on one model + an older family |
| uitest IND2 / CARD1 | `e1_tests/uitest_ind2_fixture.py`, `uitest_card1_fixture.py` | InDesign hearts; CARD1 hub (also `drop(name)` for any uitest site) |
| uitest VVC1 | `e1_tests/uitest_vvc1_fixture.py` | 600 customers, two-flat family (Olive 121 / Pearl 205) |
| uitest REL2 528 | `e1_tests/rel2_load528.py` | 528 flats, 12 models — created and dropped by the load test |
| tscheck * | inside each `e1_tests/test_tscheck_*.py` | own families created and removed by the test |

Rules: fixtures are named `uitest …`, `tscheck …` or `sdet …`; Studio counts and the Home Jewels bundle skip `uitest` jewels; the residue sweep (`tst1/residue_sweep.md`) lists anything left behind.
