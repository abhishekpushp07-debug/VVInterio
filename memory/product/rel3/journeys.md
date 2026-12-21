# REL3 journeys

- JRN-1980 · steps: run the crawl as each role at 1280 and 390 · expected: 0 console errors, 0 unexpected 4xx/5xx, 0 broken pictures, 0 overflow, every page under 3 s.
- JRN-1981 · steps: run the full backend suite · expected: all pass, or each failure is listed with an accepted reason; `test_tscheck_fix1_public` passes with its own fixture model.
- JRN-1982 · steps: Owner day walk: sign in → staff home → a family → Present → every chapter → hearts → Summary Keep → Final confirmation → profile Create PDF → Download → payment + receipt → sign out · expected: no error at any step; the logo shows; Back works everywhere.
- JRN-1983 · steps: public walk: a share link, the microsite, favourites, an estimate, the walkthrough, TV pairing · expected: everything loads with the logo; no amounts appear where they shouldn't.
- JRN-1984 · steps: mobile smoke (Expo) at 390/820 · expected: the APP5 and APP6 journeys pass.
- JRN-1985 · steps: read rel2/after_deploy.md; check the deploy pause and health · expected: one clear page in the live order; health 200; boot clean; jobs paused.
