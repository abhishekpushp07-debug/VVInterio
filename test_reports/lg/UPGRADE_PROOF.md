# UPGRADE proof: live code (8f89de7, Dec 14 deploy) → today's code, on scratch DB vv_upgrade_check

1. **Live code** booted on an empty scratch DB; all steps ok. As Owner I then created: project "Upgrade Proof Residency", Tower A, new flat type UP2 (5 rooms), flat A-101, family "Suman Uncle test" with design minimal-1 and confirmed Selection SEL-2026-00001-v1 (PDF 4.6 MB), and a Consultant who then changed their own password.
2. **Switched to today's code** and booted 2 replicas at the same time: health 200 on both in about 2 s; boot "done" on both with 0 failed steps and 0 errors.
3. **0 duplicates** by id, e-mail, board code or item key.
4. **Unchanged** (document hashes before vs after): family, flat, flat type, flat-type revision, project and staff user.
5. **Old frozen PDF is byte-identical** (sha256 b9eda178…).
6. **Password:** the changed password signs in; the old one is refused.
7. **New flat type UP2:** has 72 looks (made by the live code) and got fitted options on upgrade (0 → 1).
8. **Content:** 1,851 pictures, 1,873 fit cards, and OWNER-3BHK in the library (no project) with 72 looks and its 22 VV pictures.
9. **Meeting for "Suman Uncle test"** started fine: InDesign "Fits my rooms" has 100 options, and the meeting payload has 0 price, ₹ or budget words.
10. **A second boot of both replicas changed no collection count.** What the upgrade added (live → today):
    - OWNER-3BHK (+1 layout, +72 looks, +1 plan) and +22 VV pictures
    - +1,873 fit cards, +43 fitted flat types, +79 room groups
    - Nothing else changed apart from records made by my own test logins and the test meeting (sessions, one login failure, one present session).

Evidence: `upgrade_fixture.json`, `upgrade_verify_run1.json`, `upgrade_proof.py`. The scratch DB was dropped afterwards.
