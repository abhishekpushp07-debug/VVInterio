# Production pack — what publishing changes (REL1, Phase 12a)

Written for the Owner, in plain words. Nothing here has been published: **you publish when you are ready**.

## 1. What is new when you publish

**Present 2.0 (the meeting on the tablet)**
- Welcome → Your home → InDesign → Inspiration → Choose items → Summary, one tap each from the chapter bar.
- Inspiration has four tabs: **Pattern**, **Specific**, **Inspirational** (pool pictures + "From other homes") and **World of Aesthetics**. Every card can be hearted into a room and category.
- **Choose items**: one page per space showing what is chosen, what is the default and what is still missing, with "Options" that jump back to the right row.
- **Confirm** (Owner/Designer only) freezes the choices as version v1, v2 … with its own PDF book. Old versions never change.
- **Summary** shows the latest confirmed book; the family share link shows that same book. The share page never shows prices or the flat code.
- **TV** follows the tablet within about 2 seconds (chapter, tab, space, open picture, Choose items). There are no staff buttons on the TV.

**Veena Vatika Studio (the red module)**
- Projects → towers → flats (type a code or paste a list), models with spaces, patterns and product categories.
- **Copy** content between flats, models, towers, projects and independent homes. Linking is the default; copying reuses the same stored picture, so no file is ever stored twice. You get a preview first, a history with Undo, and a typed confirmation before a real project changes.
- Patterns and products show **Used in** (how many flats see them), with Move to tower / project / Move down.
- **Coverage** (Owner): how many pictures there are, how many are used, how many are shown.
- **Asset sync** and the Supabase storage trial (see section 3).

## 2. One-time data changes on publish

- **New database indexes** are created automatically when the server starts (selections, versions, Veena Vatika items, store files, copy batches, flats, sessions, TV links). They only make reads faster. No record is added, changed or removed.
- **No migration** of families, selections, versions, books or shares. Existing families open exactly as before.
- **Existing picture links keep working.** No file is moved, renamed or deleted.
- The share page for Veena Vatika flats now shows "project · tower" instead of "tower · flat code" (this is a display change only; stored versions and PDFs stay as they are).

## 3. Settings that stay OFF in production until you turn them on

Each setting lives in each environment's own database, so publishing does **not** copy preview's state.

| Setting | Production after publish | Where to turn it on |
|---|---|---|
| Experience mode (Experience Centre) | **Off** (default "off") | Studio → Website → Experience Centre |
| Supabase uploads trial | **Off** — the trial running on preview (ends 25 Dec 2026, 23:03 IST) does not carry over | Studio → Asset sync → Storage → Start trial |
| Mirror to Supabase | **Off** — nothing is mirrored until you press "Mirror" on a collection | Studio → Asset sync → Storage → Mirror |
| Paid AI features | **Off** for every image/growth/board feature; they only run after the Owner switch is turned on and someone presses Run | There is no screen for this yet: the switch is Owner-only and the team sets it when you ask |

One exception to know about: **"AI price explanation"** is ON by default (it was set that way earlier because staff trigger it themselves in the Selection flow). Each use is one small paid call. If you want every paid call to need your switch, ask the team to turn it off after publishing.

Automated tests never make paid calls: the test gate skips any test that could call the AI key. REL1 counted the AI ledger before and after the full test suite (see the REL1 report).

## 4. Veena Vatika is not created yet

Production has **no Veena Vatika project**. After publishing, open Studio → Veena Vatika → **Create Veena Vatika**, then add flats tower by tower (Aqua 48 · Marine 144 · Olive 144 · Pearl 72 · Aries 72 · Orion 48). Until then, Present behaves exactly as it does today for every existing family. The "Focus project" switch (Studio → Focus project) has nothing to focus on until the project exists.

All test projects you may have seen on preview (names starting with "uitest") exist only on preview and were removed at the end of REL1.

## 5. If something goes wrong (rollback)

- Use **Rollback** to the previous deployment in the publish screen. It restores the earlier code in about a minute.
- Data stays safe either way: REL1 changes no family data, and the new indexes are harmless to older code.
- Families' confirmed versions and their PDFs are never rewritten, so a rollback cannot change what a family has already signed off.
- If you started the Supabase trial in production and want to stop it, press **Stop** on the trial card first; files already uploaded stay readable.
