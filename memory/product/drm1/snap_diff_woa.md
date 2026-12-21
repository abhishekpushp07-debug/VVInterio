# DRM1 P24 — the WoA part of the snapshot diff, classified (read only, 21 Dec)

Cause: the LIB1 free metadata refresh + aisle / WoA rebuild at 05:16:49 UTC (`test_tscheck_lib1_precedence.py`, before it was isolated); accepted by root as a legitimate free refresh under precedence (lib1/diffs/20261221T051649-pass1.json: 48 rows, 0 with an AI or staff decision).

- Member added (new card): 20 — LIB1 new aisles lights 7 · rug 5 · wall plates 4 · frames 3 · vases 1. None of them is one of the 48 pass-1 rows; they are already-filed rows that qualified when the aisles were rebuilt.
- Changed in place, same key: 55 — LIB1 new aisles lights 20 · baskets 10 · wall hangings 7 · frames 6 · wall plates 3 · sculptures · vases · mirror 1 · rug 1. Category / kind unchanged: none of the 55 is among the 48 rows whose kind / category / method changed, and none has an AI or staff decision.
- Which field: not recoverable exactly — the P1 snapshot stored one 16-character hash per card. Re-hashing each card with one field (or the title + tags + search text group, or rooms + areas) reset to any plausible old value reproduced none of the 55 old hashes, so each changed several descriptive fields at once. That fits the metadata refresh rewriting title / rooms / areas / tags together. Category moves, aisle-name changes and public-safe flips on their own were each ruled out; an image change was not tested.
- Rank / order: not part of the hash (excluded on both sides), so not counted.
- Gone or key changed: 0 (all 1,732 P1 keys still exist).
- Hearted, favourited, shared or in a confirmed version: 0 of the 75. No reference to their library ids in card1_selections, fav_shares, sel_shares, share_links, receipt_shares or pre5_versions.
- Next time: the DRM1 audit should store each card's (title, category, rooms, image) next to its hash, so a diff names the field.
