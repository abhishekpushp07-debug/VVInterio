# Rollback (what to do if a publish goes wrong)

1. **Code:** redeploy the previous release from the platform history (Emergent → Deployments → previous → Redeploy). Data written by the new release stays valid for the old one: every change in phases 13–24 is additive (new fields / collections), nothing old was renamed.
2. **Indexes:** harmless to keep. If needed: `db.present_sessions.dropIndex("open_key_1")`.
3. **Owner switches:** Home Jewels chapter / Room complete moment off in Studio → Home Jewels; Paid AI switches off in Settings.
4. **Supabase trial:** Studio → Asset sync → Storage → Stop trial (files keep working through the adapter).
5. **Gallery import:** model page → Gallery → Undo.
6. **Owner identity:** nothing to undo on a code rollback — the older release reads the same user record (now Manishankar). To change name / email / password use Team → Owner in the app.
7. **Fresh start:** Studio setup → Fresh start → last run → type RESTORE (within 30 days). It needs this release's code; restore **before** rolling the code back.
8. **Home Jewels import:** Studio → Home Jewels → Undo import (or `python hj2_bundle.py revert <batch>`).
9. **Never** restore a database dump over production without the Owner: confirmed versions and shared books must not change.
