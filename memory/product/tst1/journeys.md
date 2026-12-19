# TST1 journeys (all earlier journeys stay valid)

- JRN-1526 · steps: run the full backend suite in chunks · expected: 0 failures; retired tests listed with reasons in tst1/retired.md.
- JRN-1527 · steps: trigger a test-only unhandled error route (or a forced 500) from an allowed origin · expected: 500 response carries Access-Control-Allow-Origin.
- JRN-1528 · steps: open Inspiration → Inspirational and WoA on the Expo web preview 3 times · expected: ≤ 5 CORS-failed requests in total; images load progressively.
- JRN-1529 · steps: open a 60-card grid on web at 1024 px with cold cache · expected: first screen ≤ 2.5 MB; cards use thumb/card variants.
- JRN-1530 · steps: open the large viewer on 3 images of different sizes · expected: the displayed size never exceeds the natural size; the original is shown.
- JRN-1531 · steps: run the APP3 category-required check with a quiet network · expected: passes, including its cleanup.
- JRN-1532 · steps: after the final pass, query sites, families and boards · expected: no uitest/tscheck items left; `tscheck-mb23r-1` archived.
- JRN-1533 · steps: compare real families' selections/versions/shares and the Supabase trial before and after · expected: unchanged.
