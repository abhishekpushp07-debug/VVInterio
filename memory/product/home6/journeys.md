# HOME · Phase H6 journeys

Fixtures: [../home4/tester_facts.md](../home4/tester_facts.md) and [../home5/tester_facts.md](../home5/tester_facts.md).

- JRN-2351 · steps: Owner → Model A (featured T-site) → Test my site · expected: every line ✓ within 20 s; nothing saved to any family.
- JRN-2352 · steps: Test my site on T-site `?features=0` and on OLIVE · expected: features / open space / theme show ✗ with the fix line "Paste Copy update into ChatGPT"; the other lines ✓.
- JRN-2353 · steps: Test my site on the never-loading link and on the DENY page · expected: "loads in a frame" ✗ with a plain reason; the check finishes.
- JRN-2354 · steps: send variant messages from a test site (pair colours, hex without #, string space, no story, no swatches) → ♥ · expected: saved correctly, normalised; a garbage message is ignored and nothing is saved.
- JRN-2355 · steps: with production mode simulated, try saving a Home link to this app's own domain, `https://localhost`, `https://10.0.0.5` · expected: each refused with a plain message; on production the T-site, deny and hang routes return 404.
- JRN-2356 · steps: 31 ♥ captures within a minute in one meeting (test) · expected: the 31st refused with "Too many saves — wait a moment" and a Ref.
- JRN-2357 · steps: Zoom on the TV, then check disk/storage · expected: no Zoom file anywhere; after 15 min the TV picture is gone (404).
- JRN-2358 · steps: Owner → Studio → How Home works · expected: the guide reads plainly; the rollout board lists every tower/model with its status; Olive shows connected (and update available until the Owner updates); others show "no link".
- JRN-2359 · steps: Studio → Error log → Book health / Live setup · expected: a Home section with links, connected count, last capture and 7-day errors.
- JRN-2360 · steps: Owner downloads the refreshed package from Studio → Downloads, and the GitHub repo shows a new commit · expected: Home docs and code included; the leak scan reports 0; checksums verify.
- JRN-2361 · steps: run the release regression by area · expected: all pass; any failure gets a root cause before H6 closes.
