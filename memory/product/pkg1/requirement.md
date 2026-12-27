# PKG1 · Presentation module package for the Private Limited (Owner, 26 Dec 2026)

Version: pkg1-v1. Context: [overview.md](../overview.md) F-105.

Owner: "Private Limited ke liye presentation module complete karo, uska saara kuch — assets nahi, sirf concept aur code. Ek zip mein do taaki main yahan se download kar sakun, ya GitHub mein daal do taaki main GitHub ka address unko de sakun — ya dono. Target: jab main Private Limited ki consumer-facing website banaunga, usme ye presentation module hoga."

## Goal
The Owner downloads one zip (and gets one GitHub address) that lets another team understand and rebuild/embed the VV presentation module in a new consumer-facing website: the full concept, the code and the contracts — with no design assets, no customer data and no secrets.

## Decisions (CTO)
- Package name: `vv-presentation-module`, versioned `pkg1-YYYYMMDD-<commit>`.
- GitHub: a new PRIVATE repository on the Owner's GitHub account (via the GitHub connector), only the package — not the whole platform. The Owner adds his developer as a collaborator.
- Download: Owner-only page in Studio; the zip lives in object storage, never public.

## Functional requirements
Contents
- REQ-2930 [always] The package shall contain a concept book (`docs/`): overview and purpose; every chapter (Welcome, Your home + walkthrough, InDesign Home ♥ / World of Vibes, Pattern, Specific, Inspirational, World of Aesthetics, Products / Customise, Colours, Home Jewels, Heart, Summary + Final confirmation); the meeting flow and TV pairing; hearts, Keep / Rejected, notes, Confirm, versions and the design book PDF; roles and privacy rules (no amounts in meeting/TV/book, notes never on TV/share); staff setup (spaces, patterns, custom boards, PDF cutter, Home Jewels, Vibe boards, copy to another flat); measurements (ft-in); data model; design system (colours, type, spacing, components); glossary.
- REQ-2931 [always] The package shall contain the presentation code (`code/frontend`, `code/backend`): every file the presentation, TV, Heart/Summary/Confirm, notes, design book and staff setup screens use, plus the shared code they import (the import closure), with a dependency file for each side.
- REQ-2932 [always] The package shall contain the API contract for the module (`api/openapi.json` subset + `api/README.md` listing each endpoint, its role and what it returns).
- REQ-2933 [always] The package shall contain an integration guide (`docs/integration.md`) for embedding the module in a consumer-facing website: what it needs (auth, database collections, object storage, PDF engine, TV pairing), the environment variable NAMES (no values), and a "consumer self-serve" section on what changes when a family uses it without a consultant.
- REQ-2934 [always] The package shall contain `README.md`, `MANIFEST.json` (every file with sha256 and source path), `CHANGELOG.md` (source commit, date) and a `LICENSE` notice "Proprietary — VV Interio; all rights reserved". (interpreted)
- REQ-2935 [always] The package shall include a runnable demo (seed script with grey placeholder pictures and one demo flat) if the import closure runs without the rest of the platform; otherwise `docs/run.md` shall list exactly what else is needed.

Exclusions
- REQ-2936 [always] The package shall exclude every asset: design-library images, Vibe boards, WoA, Inspiration, Home Jewels, patterns, boards, walkthroughs, logos, fonts files, generated site imagery, PDFs and review sheets.
- REQ-2937 [always] The package shall exclude secrets and private data: `.env` files, keys, tokens, `test_credentials.md`, database dumps, customer/family names, phone numbers, addresses, real flat data, internal memory/product docs, test reports and logs.
- REQ-2938 [unwanted] If the secret/PII scan finds a match, then the system shall stop the build and list the matches instead of producing the zip.

Delivery
- REQ-2939 [always] The system shall add an Owner-only "Downloads" page in Studio listing each package version with date, size and source commit, and a Download button.
- REQ-2940 [state] While the signed-in role is not Owner, the system shall hide the page and refuse the download (403).
- REQ-2941 [event] When the Owner's GitHub account is connected, the system shall push the package to a new private repository `vv-presentation-module` (one commit per package version) and show its address on the Downloads page.
- REQ-2942 [always] The system shall leave every existing screen, API and data unchanged.

## Quality requirements
Q-2930  Tag: Pkg.Leak
        Scale: secret / PII / asset files or strings found in the zip
        Meter: automated scan (secret regexes, phone/email patterns, known family names, image/font/PDF extensions) + manual spot check
        Must: 0
        Plan: 0
Q-2931  Tag: Pkg.Complete
        Scale: unresolved imports inside code/ (Python + JS)
        Meter: python compileall + import check; JS import-graph check
        Must: 0
        Plan: 0
Q-2932  Tag: Pkg.Size
        Scale: zip size
        Meter: file size
        Must: 25 MB
        Plan: 8 MB
Q-2933  Tag: Pkg.Clarity
        Scale: CEO rating of the concept book for a developer who has never seen the app (1–10)
        Meter: human review
        Must: 8
        Plan: 9
