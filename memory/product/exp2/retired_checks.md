# Retired EXP1 checks (superseded by EXP2, 16 Dec 2026)
| Check | Why retired | Replaced by |
|---|---|---|
| backend/e1_tests/test_tscheck_exp1_settings.py | sitemap now never lists /experience; localhost = live scope (Off); same-site and `/marine`-suffixed bases rejected (REQ-1074) | e1_tests/test_tscheck_exp2_settings.py, tests/test_exp1_experience.py |
| exp-graceful-no-media (browser) | asserted the full-page `experience-prepared` screen; EXP2 keeps the overview usable and shows per-view notices (REQ-1077) | exp2-* browser checks |
| exp-marine-signed-out-390 (browser) | expected >0 media requests; an empty base now makes 0 (REQ-1077) | exp2-* browser checks (zero heavy requests) |
