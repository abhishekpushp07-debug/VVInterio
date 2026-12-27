# PKG1 tester facts

- Build: `python3 scripts/pkg1_build.py` (zip only) / `--store` (zip uploaded privately + `pkg1_builds` record). Version `pkg1-YYYYMMDD-<commit>`.
- Current: `pkg1-20261227-b5d396e`: 1,150,257 bytes (1.1 MB), 273 files — 152 frontend, 97 backend modules (29 entry modules + 60 serving the frontend's API calls, computed) + generated main.py, 13 docs, 621 API paths. Scan 0. Hand-written docs 14.6k words. Earlier `pkg1-20261227-403f501` (thin docs) still listed.
- The scan stops the build (exit 1) and lists matches. The first raw run found 309, all names, emails, fixture markers or env values. Redaction replaces them in copied code before the final scan.
- API: `GET /api/pkg1/builds`, `GET /api/pkg1/builds/{version}/download`. Owner gets 200; other roles get 403; signed-out gets 401.
- UI: `/studio/downloads` (Owner nav item `studio-downloads`). Test ids: `studio-downloads-page`, `pkg-build-<version>`, `pkg-build-download`, `pkg-build-github` / `pkg-build-github-pending`, `studio-downloads-forbidden`.
- Standalone check: unzip, then `compileall` passes, every backend module imports (with a fonts dir supplied) and 0 JS relative imports are unresolved. There is no runnable demo; see docs/run.md.
- GitHub: pushed `pkg1-20261227-b5d396e` to the PRIVATE repo https://github.com/abhishekpushp07-debug/vv-presentation-module as one commit on main (57dad61). Verified: private, 273 files, every blob sha1 matches the MANIFEST-checked package. Re-run: `python3 scripts/pkg1_github.py <version> <connection_id>`; it stops if the repo exists (`--resume-empty` only resumes our own empty repo after a failed push).
