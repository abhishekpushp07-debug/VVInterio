# TST1 — retired tests

Retired only when a test no longer describes product behaviour. Each one is kept in the file as `@pytest.mark.skip(reason=…)` so its history stays readable.

| Test | Why retired | What still covers the rule |
|---|---|---|
| `e1_tests/test_t1_m57h.py::test_25f9_boards` | A one-off M5.7h data report: the list of boards whose 25f9 picture was swapped in that phase. MBR6 later held and re-rendered several of them, so the list describes a past operation, not behaviour | `test_t1_m57h.py::test_total_423` (gallery = live approved boards), `test_mb432_present` (approved ⇒ shown) |
| `e1_tests/test_t1_m57h.py::test_repeats_report` | A one-off M5.7h "repeated pictures" report keyed by board code (MB-432 is now held). The report was a phase deliverable | POOL1 dedupe tests (`test_tscheck_pool1.py`) and the lightness audit (0 duplicated stored files) |
| `e1_tests/test_tscheck_foot1.py::test_reviewed_posters_moved_to_footer_fixed_render` | Checked FOOT1's render-chain ids (`-f1` / `-t1` / `-n1` suffixes), an implementation snapshot. Later phases re-rendered boards (e.g. MB-001 is on `-v5-arch_grid`) | `test_tscheck_foot1_sdet.py::test_footer_once` (every approved board's current poster PDF has its code once, no "MB-MB") |

All other snapshot tests from `rel1/preexisting.md` were rewritten to assert rules on live data or on their own fixtures (see the TST1 report).

## REL2 (Phase 24)
No test retired. Rewritten against their own fixture or the live rule: pres1 films (own single-flat link), pres2 colours (own C-1102 family), pres3 delete (own confirmed family), pres4 frozen (every family with a stored hash), insp1 old contracts (live family), hrt1_gaps (live HRT1 rule: no patterns offered = no pattern row), VVC2 chosen-flat (root rule: switching ends + one new meeting), app4 olive/pearl (starts with no open meeting).
