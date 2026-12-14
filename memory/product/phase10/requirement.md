# Cycle 10 — Look films · Public website & society showcase (plan phase 19 + F-59)

Version: cycle-10
Overall product: `/app/memory/product/overview.md` (F-59; plan phase 19 in `master_plan_v4.md`). Design: `design_system.md` (light UI; Lucid · Pearl · Droplet); brand kit from cycle 8. Builds on cycles 1–9; every earlier journey keeps passing. Leads + visit booking (plan phases 20–21) follow in Cycle 10.2; sales boosters in Cycle 10.3.

## Goal
Families "feel the space" before choosing: every InDesign look plays a short cinematic film built from that look's own rooms, board and palette — in Present mode, on the TV, and as an MP4 to share. Residents of a society can open VV Interio's public website, type their tower + flat number and see their own ready-made looks, then enquire.

## Image-rights rule for anything public
Public pages show only images that are Public-eligible: AI images generated for VV Interio (editorial boards, approved concepts) and assets explicitly marked Public. Supplied catalogue images stay private until the Owner marks them Public on a Rights page (bulk, with confirmation and audit). A look whose cover needs a private image shows the look's editorial board imagery instead.

## Functional requirements

### Look films (F-59; pockets X10.01–X10.08)
- REQ-521 [always] The system shall provide a film for every active InDesign look, built from the look's rooms (cover / board images), the flat's room names and sizes, the style's palette and its editorial board.
- REQ-522 [event] When a look film plays, the system shall show 20–45 s of slow pan-and-zoom shots with cross-fades, a title card (style · level · flat type), one caption per room ("Living · 14' × 12'"), a palette card and an end card with the logo.
- REQ-523 [always] The system shall play the film in the InDesign chapter (on the style card and in the tour) and mirror play / pause / position to the paired TV within 1.5 s.
- REQ-524 [always] The system shall hide prices in films.
- REQ-525 [event] When "Download film" is tapped, the system shall render an MP4 (1080p, ≤ 15 MB) once per look revision, cache it, and reuse it afterwards.
- REQ-526 [event] When a look gets a new revision, the system shall mark its cached MP4 outdated and render a new one on next request.
- REQ-527 [optional] Where a YouTube film is attached to a look (from the Films library), the system shall offer "Studio film" alongside the auto film.
- REQ-528 [always] The system shall respect reduced-motion settings by showing a still slideshow with manual next.

### Public website (plan phase 19; pockets X10.09–X10.25)
- REQ-529 [always] The system shall serve a public site at `/` (logged out) with Home, Homes, Portfolio, Process, Visit us, Price calculator, Inspiration, Films, Privacy and Terms.
- REQ-530 [always] The system shall keep staff pages at their existing paths behind sign-in, and send signed-out visitors of staff paths to the sign-in page. (interpreted: staff home moves to `/studio` if `/` is currently staff home)
- REQ-531 [always] The system shall show the Home hero with the brand, a headline, a film or editorial imagery, and "Find my flat" + "Get my estimate" buttons.
- REQ-532 [event] When a resident picks a society and tower and types a flat number, the system shall open that flat's public page with flat type, carpet area, rooms with sizes, and the Minimal / Modern / Luxe looks with their films.
- REQ-533 [unwanted] If the flat number is unknown, then the system shall show "We couldn't find that flat" with up to 3 nearest flat numbers.
- REQ-534 [always] The system shall never show on public pages any family name, selection, price band internals, supplier cost, staff notes or unpublished / draft looks.
- REQ-535 [always] The system shall show public price only as the look's starting range "from ₹… · GST extra" when the Owner enables public prices (default off).
- REQ-536 [always] The system shall show society pages (project → flat types → looks) for projects the Owner marks "Show on website".
- REQ-537 [event] When the enquiry form (name, phone, society, flat, preferred visit type, message) is submitted, the system shall save an enquiry with source "website" and show "Thank you — we'll call you within 1 working day".
- REQ-538 [unwanted] If the phone is not a valid 10-digit Indian mobile, then the system shall show "Enter a 10-digit mobile number".
- REQ-539 [always] The system shall rate-limit public enquiry and flat lookup (10 per minute per IP) and include a honeypot field.
- REQ-540 [always] The system shall provide a WhatsApp click-to-chat button using the Brand phone, hidden when no phone is set.
- REQ-541 [always] The system shall offer an English / हिन्दी toggle on public pages.
- REQ-542 [always] The system shall set SEO titles, descriptions, Open Graph share images, a sitemap.xml and robots.txt.
- REQ-543 [always] The system shall show Inspiration (editorial boards), public Films and testimonials blocks.
- REQ-544 [always] The system shall let the Owner edit public content blocks (headline, sub-headline, process steps, branches + hours + map link, testimonials, privacy, terms) without code.
- REQ-545 [always] The system shall give the Owner a Rights page to mark supplied catalogue images Public in bulk with confirmation and audit.
- REQ-546 [always] The system shall count page views privacy-friendly (no cookies, no third-party trackers) and show daily counts to the Owner.
- REQ-547 [always] The system shall show friendly 404 and error pages, and a public `/health` page.

## Quality requirements
```
Q-399  Tag: Web.Speed          Scale: LCP on Home and flat page (mobile, 4G throttled)
       Meter: Lighthouse-style browser timing, 3 runs   Must: ≤2.5 s   Plan: ≤1.8 s
Q-400  Tag: Web.Privacy        Scale: private images / family data / internals reachable from public pages or public APIs
       Meter: API + crawl of public pages               Must: 0   Plan: 0
Q-401  Tag: Web.Access         Scale: AA violations (contrast, labels, keyboard) on public pages
       Meter: axe-style check                           Must: 0 serious   Plan: 0
Q-402  Tag: Film.Smooth        Scale: dropped-frame look (visible stutter) on a 2019 mid-range tablet / 1080p TV browser
       Meter: human + frame timing                      Must: none visible   Plan: none
Q-403  Tag: Film.Size          Scale: MP4 size for a 30 s film
       Meter: file size                                 Must: ≤15 MB   Plan: ≤8 MB
Q-404  Tag: Film.Sync          Scale: ms tablet → TV for play / pause / seek
       Meter: browser, 5 trials                         Must: ≤1500   Plan: ≤800
Q-405  Tag: Web.Phone          Scale: horizontal overflow / overlapping controls at 360 px
       Meter: screenshots                               Must: 0   Plan: 0
```
