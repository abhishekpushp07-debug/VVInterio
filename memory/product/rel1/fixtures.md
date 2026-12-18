# REL1 E2E fixtures (seeded 18 Dec 2026; leave in place until root says drop)

Base URL: https://vv-interiors--7a7aqah4.preview.emergentagent.com. Staff sign-in: see /app/memory/test_credentials.md.

| Fixture | Ids | Present | Share token |
|---|---|---|---|
| uitest REL1 (528 flats: Aqua 48, Marine 144, Olive 144, Pearl 72, Aries 72, Orion 48) | project b058a6a6e29e · models Aqua 58db7925e85c, Marine 23079fd098eb, Olive aaf4f0b2eefe, Pearl 115a45b461e2, Aries eb0da765bcbf, Orion ce51af113729 · family R c8e6938dfab5 on Marine 101 (unit 9b444d0aeb44), v1 confirmed | /present/985f82a71102 | zK_-KnCZc9crVcqYITw3Xhstons8JSEn (TV token SqSJdJtFW6yavnCCHo-nwLMqF8hKcO4F) |
| uitest PRE5 A | project f9652849295e · family 6625606bdc8d · unit 8ce6fc4b2f23 (AQUA-101) | /present/1400fa8e1cb0 | MglStn_4x1Kwwwmdmc0XoGcCjNNkmxXT (no version yet, so the calm unavailable state) |
| uitest PRE5 B | family 7d9d7e54522d · unit 2ba4afd0ab5f | /present/097f59d7fcb7 | IbP1ECFF0mnMZZeNOmIcVqrxG03Y6efZ |
| uitest PRE5 C | family 56d5b2d693a3 · unit 8ce6fc4b2f23 | /present/8cad907dadec | 8pxXsZpEX8xzTpmfusJn5l0o77xrIcd5 |
| PRE5 "older" BOOK1 family (hardcoded in card1 fixture) | family 7211078ba654 · session d78e368963b1 (un-archived: the tscheck residue test had archived it during the suite; its old share stays revoked) | /present/d78e368963b1 | use the BOOK1 fixture below |
| uitest COPY1 | project b8718acf97d9 · towers Aqua 2fb1b96d0172, Marine 51d3acd49221, Olive 3f8e8d72c2b6, Pearl 9151507a40ed, Aries 1e3766957cce, Orion 916174061862 · Model A 630ce47bd5d9, P 5b325d1b3a27, O 8366b63353b1, T 8920d6792aa3 (144 Olive flats) · independent home ae48f5044977 · Pearl flat 3cebd9492633 · family c1e3eebd9cd0 | /present/a07f2fd7ccff | — |
| BOOK1-style older family (book1_fixture make()) | family e26bd34d68b0 · unit 5c8e99951de3 · live Specific sp-d0e2880fbaba · archived sp-0a62630aac41 · loose pic:2476d44d6cfe · Balcony board MB-224 | — | DPbMC2mOLytutuC9IS9BHl0S0Vl6kxLN |

Raw JSON: /app/.vv_local/rel1/fx/{rel1,pre5,copy1,book1}.json


Note: `tests/test_vv_c10_3_step0.py` archives every "tscheck…" family as test residue. Do not run it while the BOOK1 fixture is needed.
