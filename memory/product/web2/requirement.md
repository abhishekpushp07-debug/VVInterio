# WEB2 · Public website: beautiful home page + lock our designs, products and flats (Owner, 24 Dec 2026)

Version: web2-v1. Context: [overview.md](../overview.md) F-101. Current public surface (explore pass): `frontend/src/App.js:39-63`, `backend/public_site.py`, `designs.py` public routes, `routes_calc.py`, `media.py`, `brand.py` (brand kit: studio_name, tagline, address, phone, email, gstin, website).

Owner: "Customer ko jo hum website dikhayenge — beautiful home page redesigned with VV Interio contact details, all calculators easily accessible. Beautiful, vibrant, interior theme. Nobody can access our designs or products or flats."

## Goal
A visitor to vvinterio.com sees a beautiful, vibrant interior-themed home page, reaches VV Interio by call / WhatsApp / email / visit in one tap, uses every calculator in one tap — and cannot see any of our designs, products, flats, societies, inspiration or portfolio.

## Functional requirements
Home page
- REQ-2820 [always] The system shall show a redesigned home page at `/`: hero (VV Interio logo, tagline, warm vibrant interior imagery), calculators section, how we work, why VV Interio, contact section, footer.
- REQ-2821 [always] The system shall use only site imagery made for the website (new generic interior artwork/photography), never pictures from our design library, Vibe boards, WoA, Inspiration, Home Jewels or flats. (interpreted: "nobody can access our designs")
- REQ-2822 [always] The system shall show VV Interio contact details from the Owner's brand kit: phone (tap to call), WhatsApp (tap to chat), email (tap to mail), studio address with map link, working hours.
- REQ-2823 [unwanted] If a contact field is empty in the brand kit, then the system shall hide that line (never show a placeholder or a wrong city).
- REQ-2824 [always] The system shall let the Owner edit phone, WhatsApp, email, address, map link and hours in Studio → Brand kit, and the site shall show the change within 60 s.
- REQ-2825 [always] The system shall show sticky "Call" and "WhatsApp" buttons on phone widths. (interpreted)

Calculators
- REQ-2826 [always] The system shall show every public calculator on the home page as a card one tap from `/`, and in the top navigation.
- REQ-2827 [always] The system shall keep every calculator's maths, rates, estimate links (`/api/public/estimates/{token}`) and enquiry flow exactly as today.
- REQ-2828 [always] The system shall show calculator cards with site imagery or icons, not design-library pictures.

Lock-down
- REQ-2829 [always] The system shall close these public pages for visitors: /homes, /homes/:society, /homes/:society/:tower/:number, /portfolio, /inspiration, /inspiration/:slug, /designs/:code, /films — they open the home page with no design, product, flat or society data in the response.
- REQ-2830 [always] The system shall close the matching open APIs: public societies, society detail, flat-lookup, flat pages, look film/gallery, public inspiration, public designs/picture/view, and public img/media for any asset that is not marked site imagery — returning 404 with no data.
- REQ-2831 [always] The system shall keep token-gated family links working exactly as today: /s/:token, /f/:token, /q/:token, favourites, microsite, selection PDF, estimate links, TV pairing, /experience gate.
- REQ-2832 [always] The system shall list only open pages in sitemap.xml and disallow the closed paths in robots.txt.
- REQ-2833 [always] The system shall keep visit booking (/visit, /book-visit), process, why-VV, privacy, terms, sign-in and enquiry working.
- REQ-2834 [always] The system shall not change anything inside the staff studio or the presentation module.

## Quality requirements
Q-2820  Tag: Site.Speed
        Scale: Largest Contentful Paint of `/` on a mid phone over 4G
        Meter: Lighthouse mobile, 3 runs median
        Must: 2.5 s
        Plan: 1.8 s
Q-2821  Tag: Site.Leak
        Scale: count of design-library / product / flat / society records or images reachable without login or token
        Meter: crawl of every public route + every /api/public* endpoint without auth
        Must: 0
        Plan: 0
Q-2822  Tag: Site.Reach
        Scale: taps from `/` to (a) a phone call, (b) WhatsApp, (c) any calculator
        Meter: browser at 390 and 1280
        Must: 1
        Plan: 1
Q-2823  Tag: Site.Fit
        Scale: horizontal overflow at 360, 390, 768, 1280, 1920
        Meter: browser
        Must: 0 px
        Plan: 0 px
Q-2824  Tag: Trust.Links
        Scale: existing family token links that stop working
        Meter: browser + API on fixtures for each token kind
        Must: 0
        Plan: 0
Q-2825  Tag: Site.Accessibility
        Scale: Lighthouse accessibility score of `/`
        Meter: Lighthouse
        Must: 90
        Plan: 95
