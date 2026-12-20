# Rollback (what to do if a publish goes wrong)

1. **Code:** redeploy the previous release from the platform history (Emergent → Deployments → previous → Redeploy). Data written by the new release stays valid for the old one: every change in phases 13–24 is additive (new fields / collections), nothing old was renamed.
2. **Indexes:** harmless to keep. If needed: `db.present_sessions.dropIndex("open_key_1")`.
3. **Home Jewels bundle:** `python hj2_bundle.py revert <batch>` removes exactly what the import inserted.
4. **Owner switches:** Home Jewels chapter / Room complete moment off in Studio → Home Jewels; Paid AI switches off in Settings.
5. **Supabase trial:** Studio → Asset sync → Storage → Stop trial (files keep working through the adapter).
6. **Gallery import:** model page → Gallery → Undo.
7. **Never** restore a database dump over production without the Owner: confirmed versions and shared books must not change.
