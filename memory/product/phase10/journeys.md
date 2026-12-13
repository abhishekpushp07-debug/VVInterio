# Cycle 10 — Journeys (look films, public website)

Accounts: `/app/memory/test_credentials.md`. Earlier journeys remain valid. Seed: Green Meadows and Aranya Heights marked "Show on website" by the test setup only (restore after).
Superseded: any earlier expectation that `/` is the staff home (staff home is `/studio` if it moved).

## Look films
- JRN-330 · steps: Present → InDesign → play film on a Modern style card · expected: 20–45 s film; title card (style · Modern · 3 BHK Type C), one caption per room with sizes, palette card, logo end card; no prices.
- JRN-331 · steps: paired TV while playing, pausing, seeking · expected: TV mirrors within 1.5 s.
- JRN-332 · steps: Download film twice · expected: MP4 ≤15 MB; second request served from cache (same file hash).
- JRN-333 · steps: publish a new revision of that look, download again · expected: new MP4 rendered (different hash); old marked outdated.
- JRN-334 · steps: attach a YouTube film to a look · expected: "Studio film" option beside the auto film.
- JRN-335 · steps: reduced-motion on · expected: still slideshow with manual next.

## Public website
- JRN-336 · steps: signed out, open `/` · expected: public Home with brand logo, headline, imagery/film, "Find my flat" and "Get my estimate"; staff path while signed out → sign-in.
- JRN-337 · steps: Find my flat → Green Meadows → Tower C → 1102 · expected: flat page: 3 BHK Type C, carpet area, rooms with sizes, Minimal/Modern/Luxe looks with films; no family names, prices off by default.
- JRN-338 · steps: flat 9999 · expected: "We couldn't find that flat" + up to 3 nearest numbers.
- JRN-339 · steps: Owner turns public prices on · expected: looks show "from ₹… · GST extra"; off again hides them.
- JRN-340 · steps: crawl all public pages + public APIs · expected: no private catalogue image URLs, no family data, no draft looks, no supplier/internal fields.
- JRN-341 · steps: Owner marks 3 catalogue images Public on Rights page · expected: confirmation, audit row; those 3 may now appear publicly; others still private.
- JRN-342 · steps: submit enquiry with phone 12345 · expected: "Enter a 10-digit mobile number".
- JRN-343 · steps: submit valid enquiry · expected: "Thank you — we'll call you within 1 working day"; enquiry in staff inbox with source "website", society + flat.
- JRN-344 · steps: 11 enquiries in a minute / honeypot filled · expected: 11th blocked (429); honeypot submission silently dropped.
- JRN-345 · steps: toggle हिन्दी · expected: public page labels in Hindi; toggle back to English.
- JRN-346 · steps: WhatsApp button with and without Brand phone · expected: shown with wa.me link only when phone set.
- JRN-347 · steps: fetch sitemap.xml, robots.txt, OG tags of a flat page · expected: valid; OG image is Public-eligible.
- JRN-348 · steps: Owner edits headline + testimonials · expected: public Home updates without code.
- JRN-349 · steps: open `/no-such-page` and `/health` · expected: friendly 404; health page OK.
- JRN-350 · steps: Owner views visit counts · expected: daily page-view counts; no cookies set by counting.
- JRN-351 · steps: Home + flat page at 360 px, throttled · expected: no overflow; LCP ≤2.5 s.
