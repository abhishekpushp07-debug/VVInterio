# WEB2 · journeys

- JRN-2080 · steps: open `/` signed out at 390 and 1280 · expected: new vibrant interior home page with logo, hero, calculators, how we work, why VV, contact, footer; 0 overflow; LCP within Q-2820.
- JRN-2081 · steps: tap Call, WhatsApp, Email, Map on `/` · expected: tel:, wa.me, mailto: and map links use the brand kit values; empty fields hidden; sticky Call + WhatsApp on phone.
- JRN-2082 · steps: Owner edits the phone in Studio → Brand kit · expected: `/` shows the new number within 60 s.
- JRN-2083 · steps: from `/` tap each calculator card · expected: each calculator opens in 1 tap; results and estimate links identical to before.
- JRN-2084 · steps: signed out, open /homes, /homes/<society>, a flat page, /portfolio, /inspiration, /inspiration/<slug>, /designs/<code>, /films · expected: home page opens; no design, product, flat or society data in the HTML or network responses.
- JRN-2085 · steps: call every /api/public* endpoint without auth · expected: closed ones 404 with no data; open ones (site, brand, calculators, visits, enquiry, health) expose no design/product/flat/society records or library images.
- JRN-2086 · steps: open fixture links /s/<token>, /f/<token>, /q/<token>, favourites, microsite, estimate link, selection PDF, TV pairing · expected: all work exactly as before.
- JRN-2087 · steps: read sitemap.xml and robots.txt · expected: only open pages listed; closed paths disallowed.
- JRN-2088 · steps: book a visit and send an enquiry from the site · expected: both work as before.
- JRN-2089 · steps: sign in as staff and use studio + a presentation · expected: unchanged.
