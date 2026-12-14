# VV startup vision + scale architecture (Owner, Dec 14 2026)

Status: MEMORY ONLY. Nothing here is approved for coding until the Owner approves a stage. Read with [overview.md](overview.md), [part2_memory.md](part2_memory.md), [plan_liquid_glass.md](plan_liquid_glass.md).

## Owner's vision (his words, condensed)
1. Start with the website + sales pitch for ONE company: VV Interio (the Owner's company).
2. Grow slowly into a proper **interior-management startup**: all management features (ERP) + a great design / product / picture **database for choosing**, **open to all our customers** (other interior companies and their clients).
3. Later customer tools (≈1 month+ away, NOT now): **video-making tools**, **image-making tools**.
4. Long term: a proper interior-management website + mobile app, "not the normal one" — grow up to a **5D planner** and more, with a **proper Pinterest system**.
5. Scale target asked: **1 lakh (100,000) concurrent users** doing interior work.
6. Foundation must be strong, powerful, capable, ultra-functional, efficient. Quality and low cost go hand in hand. Always follow the golden / diamond rules (small isolated pockets, never disturb finished work).

## Owner decisions (Dec 14 2026)
| Topic | Decision | Status |
|---|---|---|
| Heavy work (picture sorting, auto-assign, sourcing) on live site + app | Separate "VV Engine" service, never inside the website server | Approach agreed |
| Where VV Engine runs | Owner PREFERS **Google Cloud Run** ("building a proper startup") over Modal | FINAL APPROVAL PENDING — ask again only after his questions are answered |
| Posters + look films | Move to the same VV Engine after picture sorting is proven | Approved |
| Mobile app | ONE app for staff + clients, screens by login role; same backend + data; points at live b2bpe.com; +10 credits/month | Approved; planned to start Dec 15 2026 |
| Customer video / image tools | Later (≈1 month+) | Parked |
| Multi-company (Part 2) | Still parked until Owner discusses; vision confirms it is the direction | Parked |

## Why heavy work cannot run inside the live site (facts, support_agent Dec 14)
- Deploy rebuilds from a `pip freeze` of preview; only public PyPI; torch "+cpu" builds are not there → crash (fixed by OPS1).
- Emergent hosting tiers: Starter 0.05→0.25 vCPU / 200→512 MB · Launch 0.25→0.5 / 1→2 GB · Grow 0.5→1 / 2→4 GB · Scale 1→2 / 4→8 GB · Elite 2→4 / 8→16 GB. Web app = 2 arm64 replicas. Disk is wiped on restart/redeploy. No Chromium / Playwright / ffmpeg in the production image. Emergent advises hosting ML externally.

## Honest assessment of today's architecture (CTO, Dec 14 2026)
Strong (keep): FastAPI + MongoDB + React is a proven stack that large products run at scale; clean data model (property taxonomy, looks/recipes, families, pictures with model labels); role-based auth (8 roles); money in paise; idempotency keys; versioned frozen PDFs; picture pipeline with licences + credits; content packs that never overwrite production.

Gaps before multi-company / big scale (evidence):
- Single company only — 0 `company_id` / tenant fields in backend code.
- Heavy jobs (picture models, poster rendering via Chromium, look films via ffmpeg) live in the API server process.
- Images are streamed through the API server (`media.py` returns bytes) — no CDN.
- Content reaches production only via seed packs at boot; an open shared database needs a live content pipeline.
- Hosting ceiling on Emergent: max ~4 vCPU / 16 GB burst, 2 replicas — realistically hundreds to low thousands of concurrent users (estimate), not 100,000.
- No cache layer, no job queue, no search / "more like this" index, no load tests.
- Unsplash pictures are hotlinked (rate limits + licence terms at scale).

## Scale stages (proposal — Owner to approve per stage)
| Stage | When | Goal | Main changes | Concurrent users (estimate) |
|---|---|---|---|---|
| S1 VV Interio | now → ~1 month | One company, website + app, sales pitch | VV Engine on Google Cloud Run (pictures → posters → films); mobile app; Liquid Glass; ID3/MB work | ~500 |
| S2 Foundation | before the 2nd company | Multi-company-ready core | `company_id` on every record + shared "open" library vs private company data; images via CDN; job queue (Cloud Pub/Sub + Cloud Run jobs); proper identity (phone + PIN per Part 2); move hosting to Owner's Google Cloud (Cloud Run autoscaling + MongoDB Atlas + Cloud Storage + Cloud CDN) | ~10,000 |
| S3 Pinterest system | after S2 | Save / pin / boards / follow / feed on the open database; "more like this" visual search using the VV Engine's picture embeddings (vector search); official Pinterest API import for users who connect their account | ~25,000 |
| S4 Scale + 5D | after S3 | 100,000 concurrent | Database sharding + read replicas, Redis cache, multi-region, rate limits, load tests at 100k; 5D planner (3D model + 4D time schedule + 5D cost/BOQ) running mostly on the user's device (WebGL), server saves models / costs / schedules, GPU workers for photo-real renders | 100,000 |

Cost guide (estimate): S1 ≈ free tier + small; 100k concurrent ≈ thousands of USD per month in cloud bills (traffic-dependent) — Google for Startups cloud credits can offset it.

## Definitions
- 5D planner: 3D room/flat model + 4D (time: site schedule, stages) + 5D (cost: live BOQ / quotation from the rate book). Builds on existing flats, layouts, rate books, packages.
- Pinterest system: (a) our OWN pin/board/feed system on the open VV database (scales, we own data, legal); (b) official Pinterest API / embeds only for import of a user's own boards (no scraping; Pinterest/Google images stay inspiration-only per the imagery rule).

## Rules for future agents
- Do not start S2–S4 or customer video/image tools without Owner approval.
- New code from now on should avoid making S2 harder: no new heavy work inside API requests, no new byte-streaming image routes without cache headers, keep data access in shared helpers so a company filter can be added in one place.
