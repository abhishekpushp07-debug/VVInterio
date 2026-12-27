# PKG1 · journeys

- JRN-2160 · steps: Owner signs in on preview → Studio → Downloads · expected: "vv-presentation-module" with version, date, size, source commit and Download.
- JRN-2161 · steps: tap Download · expected: the zip downloads in the browser (no new tab); it opens with README.md, MANIFEST.json, CHANGELOG.md, LICENSE, docs/, code/frontend, code/backend, api/.
- JRN-2162 · steps: read docs/ · expected: every chapter, the meeting flow, Confirm/versions/book, roles/privacy, staff setup, data model, design system, integration guide incl. consumer self-serve, glossary.
- JRN-2163 · steps: scan the zip · expected: 0 secrets, 0 .env, 0 phone/email/customer names, 0 image/font/PDF files.
- JRN-2164 · steps: run the import checks on code/ · expected: 0 unresolved imports; demo runs per docs/run.md (or run.md says exactly what's missing).
- JRN-2165 · steps: sign in as Designer / Front desk · expected: no Downloads page; download API 403.
- JRN-2166 · steps: after GitHub is connected · expected: private repo vv-presentation-module has the same files as the zip; its address shows on the Downloads page.
- JRN-2167 · steps: use the app afterwards (meeting, studio, website) · expected: nothing changed.
