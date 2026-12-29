# HOME H1 · pocket 1: read-only audit (before any change)

## InDesign chapter: render path
- **Chapter keys**
  - Backend: `backend/families.py` `CHAPTERS` (PATCH `/present/{sid}` refuses unknown keys).
  - Web: `frontend/src/pages/p5/Stage.jsx` `CHAPTERS`.
  - `vvc2.py` `CHAPTER_ORDER` / `LABELS` (the "furthest chapter" on the profile's meeting list).
- **Chapter bar:** `Present.jsx` builds `chapters` from `CHAPTERS`, filtered for Home Jewels (an Owner setting plus approved jewels). `components/meeting/ChapterBar.jsx` has an `ICONS` map.
- **InDesign render:** `Present.jsx` renders `<InDesignShell>` (`present2/InDesignShell.jsx`) for `s.chapter === "indesign"`.
  - Its tabs are Home ♥ boards (IND4, `present2/vibe/HomeBoards.jsx`) and World of Vibes.
  - The Owner's tab settings: `pages/studio/InDesignViewSetting.jsx` (IND2 view, VB1 old tabs).
- **Hiding = filter the chapter list only.** IND4 code, `vv_items` boards, `vibe_boards`, `card1_selections` hearts, `pre5_versions` and PDFs are untouched. Deep links (`?chapter=indesign`) and a meeting already on InDesign still render, the same way Home Jewels behaves.
- **Other paths that name InDesign, all unchanged:**
  - Notes step (`noteStep`).
  - Heart → items "go to InDesign" (`goInDesign`).
  - Book chapters (`book2.VV_CHAPTERS`, `design3`): these list hearted boards from versions, not the meeting chapter.

## Owner switches (Studio / Live setup)
- **Pattern used:** `meet3.py` "PDF in meeting" stores `db.settings {id:"meet3"}`, served by GET (any signed-in user) and PATCH (Owner only). The UI section is `pages/Studio.jsx` `PdfInMeeting`, using `Toggle` from `components/kit`.
- **Live setup:** `pages/studio/LiveSetup.jsx` (Owner: Book health at the top).
- **H1:** the new `db.settings {id:"home1", indesign_in_meeting}`, default OFF because the document is missing. The toggle shows in Studio (next to PDF in meeting) and in Live setup.

## Walkthrough link storage (the pattern for the Home link)
- **Model walkthrough:** `tour_links {kind:"model", target_id, vv1:true}` plus a copy on `models.walkthrough` (MOD1 `PUT /vv/models/{mid}/walkthrough`).
- **Gallery:** `models.gallery_url`.
- **EDIT1 removal with Undo:** `edit1.py` writes a `vv1.log(...)` row with `undo_until` (+30 days) and registers `vv1.UNDO_HOOKS[kind]`. `/vv/changes/{id}/undo` serves both the toast Undo and the History panel.
- **H1:** the Home link lives on the model as `models.home_link {url, origin, by, at, check{connected, spaces, checked_at}, matches{site_space → model_space}}`.
  - History rows: `home_set` (add / edit) and `home_remove` (delete). Both can be undone for 30 days.
  - Roles follow `vv1.editor` (Owner / Designer) and `vv1.viewer`.

## Model page layout
- **`pages/vv/VvModel.jsx` main column order:** Spaces → InDesign type → Patterns → Custom InDesigns → Products → Recently deleted → PDFs → Walkthrough → Gallery → Plans.
- **H1:** the Home link box goes right after Walkthrough, before Gallery (`pages/vv/homeLink.jsx`).

## Pack resolver
- `mod1.py` `GET /vv/flats/{fid}/pack` resolves flat → model → tower → project for walkthrough, gallery, plans and spaces, then runs `PACK_HOOKS` (patterns, products, IND3/IND4 boards).
- **H1 adds a hook:** `pack.home` is the model's Home link (models only; one site per model).
- **The meeting reads a light resolver:** `GET /home1/meetings/{sid}` (session unit → VV unit → model). It returns `{home, indesign}`.
  - A no-flat or non-VV meeting gets `home: null`.

## TV sync
- **TV channel:** `families.py` builds `tv_state` from the session's chapter, sub and focus (`/present/{sid}` PATCH, read by the TV).
- **TV renderer:** `pages/p5/Stage.jsx` (`TvInDesign`, `TvHome` for Home ♥ boards).
- **H1:** a Home chapter key is accepted. The TV shows the generic chapter stage ("Home"). Following the site on the TV is H4 (REQ-3069/3070).

## Phone app (Expo)
- `mobile/src/p2/*` has its own chapter list. The backend keeps `"indesign"` valid, so the phone app is unaffected. Hiding InDesign and Home on the phone are H5.
