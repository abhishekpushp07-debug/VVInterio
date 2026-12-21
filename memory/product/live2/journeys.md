# LIVE2 journeys

superseded:
- The old rule "any /auth/me failure signs out".
- The non-sticky Inspiration tabs.
- Phone/browser back leaving the meeting directly.
- The old brand logo (as the default only; the Owner can still upload another).

- JRN-1940 · steps: sign in as the Owner → reload 3 times → open a new tab of the staff home → open a meeting → wait idle 2 min → continue · expected: still signed in throughout; the network log shows every request going to the page's own origin.
- JRN-1941 · steps: while signed in, simulate a network drop and then a 502 on a staff API call (fixture/interceptor) · expected: "Connection lost · Retry" appears; the user is NOT signed out; Retry works once the network is back.
- JRN-1942 · steps: a session close to half-life (fixture clock) makes an API call · expected: the session renews silently; after 7 days absolute (fixture clock) the user is asked to sign in again; logout still signs out at once.
- JRN-1943 · steps: Login page → tap Sign in twice quickly with the right password; then use a wrong password · expected: the right password signs in once, with no half state; the wrong one shows a clear reason; the full logo is on the login page.
- JRN-1944 · steps: meeting (a VV family) → Inspiration → World of Aesthetics → tap the Sofas chip → Show all → open a product viewer → Back, Back, Back · expected: the section tabs stay visible at every level except inside the full-screen viewer, which shows "‹ Back"; the breadcrumb reads "Inspiration › World of Aesthetics › Sofas"; each Back goes up one level.
- JRN-1945 · steps: the same on an older (legacy chapter) family: Specific → a space → SpecViewer; and Inspirational → a room → a category · expected: tabs always visible and Back works.
- JRN-1946 · steps: InDesign → Vibe Board → Show All → a board detail; Home Jewels → a category; Your home → a room plan; then use the phone/browser back button repeatedly · expected: each back press closes one level; at the chapter top, "Leave the meeting?" appears with Stay / Leave; Stay keeps the meeting.
- JRN-1947 · steps: check the logo in each place: public site header/footer, login, staff header (mark), staff home, favicon/tab title, Welcome chapter, meeting header, TV, share/microsite page · expected: the logo shows in every place, crisp, not stretched or recoloured, on a dark surface or badge; the mark is used in small places.
- JRN-1948 · steps: profile → Create PDF on a fixture version; open a quotation, receipt and agreement PDF from fixtures · expected: new PDFs carry the full logo on the cover and the mark in the page header/footer; an older frozen PDF is byte-identical.
- JRN-1949 · steps: Live setup (throwaway "live" brand with an old logo) → "Use the VV Interio logo" · expected: the step ticks; the logo changes everywhere; Studio → Brand can still upload a different one.
