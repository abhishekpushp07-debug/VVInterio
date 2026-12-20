# REL2 screenshot polish sweep (20 Dec 2026)

Viewports: 1280×800, 1024×768, 768×1024, 390×844, TV 1920×1080. Screens: Present (Home Jewels, Heart, Summary/book), Studio → Home Jewels, Veena Vatika → Customers, TV (Home Jewels, Heart, book page — via the HJ3/BOOK2 TV tests and iteration_133/136 screenshots).

| # | Viewport | Screen | Defect | Fix |
|---|---|---|---|---|
| 1 | 390 | Present → Home Jewels | "Your jewels" tray spanned the full width, its hint wrapped to 2 lines and covered the filter chips | tray is now a compact centred pill (`w-max`, max width − 2 rem); hint hidden below `sm` |
| 2 | 1024 / 1280 | Studio → Home Jewels | header counts included the 14 uitest HJ3 fixture jewels ("14 approved") | Studio counts (categories, summary) skip `uitest` items |
| 3 | 1280 | Book reader (draft) | "Draft · <date>" eyebrow overlapped the page footer on loved / jewel pages | moved top-right (b31144a) |
| 4 | all | Home Jewels filters | active filter chip was white-on-glass (unreadable) | active chip solid ink (91fb37d) |
| 5 | 1280 | Home Jewels hero | fixture jewels are 160 px images, so the hero looks pixelated | fixture-only; real approved jewels use the `large` variant (≥ 1600 px) — no change |

Checked and fine: chapter bar 7 tabs at 1280/1024/768 (phone shows icon + "Jewels"), Heart rows + "See Home Jewels for <Room>" at 768, Customers at 1024, 390 aisles (290 px cards, horizontal scroll), no horizontal page overflow at 390.
