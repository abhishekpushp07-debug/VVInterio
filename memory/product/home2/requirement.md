# HOME · Phase H2 — Heart the final design

Phase version: home2-v1 · Programme: [../plan_home.md](../plan_home.md) (H2 pockets 1–25) · Master spec: [../hlink1/requirement.md](../hlink1/requirement.md) · H1 delivered: [../home1/](../home1/requirement.md) (iteration_184 passed)

## Goal
- One ♥ on Home captures the family's FINAL customised design over VV Connect `capture`: the picture exactly as shown, look name, story, link, colours and every finish.
- The heart is filed under the right flat space and shown on the Heart page.
- A site that is not connected falls back to "Add screenshot of the final design".

## In scope
REQ-3050 … REQ-3061, REQ-3067 and REQ-3068 from the master spec.

## H1 follow-ups (first pockets, isolated)
- REQ-3075 [state] While the Home chapter is open at 1024 px wide, the system shall give the site frame at least 600 px of height by folding the meeting header to one row. (interpreted: tester/builder saw ~410 px)
- REQ-3076 [event] When a meeting is opened with `?chapter=home`, the system shall open on the Home chapter.
- REQ-3077 [always] The system shall keep the WoA aisle order: items before pictures. Find out why `test_tscheck_ind2::test_woa_one_aisle_per_category_and_stock_covers_out` now fails (independent test: not caused by H1; pre-existing or data). Fix the root cause in isolation, or prove it is test-data only and fix the test fixture. (interpreted)

## New in H2
- REQ-3078 [event] When ♥ is double-tapped or tapped twice within 2 s, the system shall save exactly one design. (idempotency)
- REQ-3079 [event] When a hearted Home picture is tapped on the Heart page, the system shall open it in the shared full-screen viewer.
- REQ-3080 [always] The system shall show hearted Home designs on the family share link / client room wherever other hearts show. (interpreted)
- REQ-3081 [unwanted] If saving a Home heart fails on the server, then the system shall show "Couldn't save — Ref XXXX" with Retry, and keep the ♥ empty.
- REQ-3082 [always] The system shall show the Home link box on every VV tower page right after Walkthrough, inherited by that tower's models that have no Home link of their own. (Owner looked for it on the Olive tower page, 29 Dec)

## Quality
Q-3028, Q-3029 and Q-3031 from the master spec apply.

## Out of scope in H2
- Summary, Confirm fingerprint, version freeze and PDF books (H3).
- TV follow (H4).
- Home step notes count chip (H4). Per-design notes via the filled ♥ ARE in H2.
