# PKG1 tester facts

- Build: `python3 scripts/pkg1_build.py` (zip only) / `--store` (zip uploaded privately + `pkg1_builds` record). Version `pkg1-YYYYMMDD-<commit>`.
- Current: `pkg1-20261227-403f501`, 935,054 bytes (0.89 MB), 252 files: 163 frontend, 67 backend modules + generated main.py, 11 docs, API subset of 400 paths. Scan 0.
- The scan stops the build (exit 1) and lists matches. The first raw run found 309, all names, emails, fixture markers or env values. Redaction replaces them in copied code before the final scan.
- API: `GET /api/pkg1/builds`, `GET /api/pkg1/builds/{version}/download`. Owner gets 200; other roles get 403; signed-out gets 401.
- UI: `/studio/downloads` (Owner nav item `studio-downloads`). Test ids: `studio-downloads-page`, `pkg-build-<version>`, `pkg-build-download`, `pkg-build-github` / `pkg-build-github-pending`, `studio-downloads-forbidden`.
- Standalone check: unzip, then `compileall` passes, every backend module imports (with a fonts dir supplied) and 0 JS relative imports are unresolved. There is no runnable demo; see docs/run.md.
- GitHub: not pushed yet. Waiting for Root's connection_id.
