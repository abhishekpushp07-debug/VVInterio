# PDFX · journeys

- JRN-2220 · steps: test family with a confirmed version, 0 chosen → profile → Create PDF · expected: a PDF downloads (cover, Your home, notes, closing).
- JRN-2221 · steps: VV test family (model with 4 rooms, 5 hearts, 7 chosen) → Create PDF · expected: New design book downloads.
- JRN-2222 · steps: run the build in a prod-like process (no pod-only fonts/files, fresh start) · expected: book still builds.
- JRN-2223 · steps: force the new layout to fail · expected: classic book made; Error log shows stage + Ref.
- JRN-2224 · steps: force classic to fail too · expected: plain selection-summary PDF made; Error log shows both stages.
- JRN-2225 · steps: Owner opens Book health · expected: fonts, engine, storage, test build each OK / not OK in plain words.
- JRN-2226 · steps: compare older copies/versions/hearts · expected: unchanged.
