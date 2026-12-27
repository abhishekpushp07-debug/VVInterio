# vv-presentation-module

This package holds the presentation module of the VV Interio platform: the concept, the code and the API contract. A family uses it to look through ideas for their own flat, heart what they love, add notes, confirm their choices and get a design book. Staff use it to set up the flat behind the scenes.

It is meant for a developer who will build the company's consumer website. It ships **no assets** (images, fonts, PDFs, logos), **no data** and **no secrets**. Bring your own.

```
vv-presentation-module/
├── README.md            ← this file
├── LICENSE              Proprietary — VV Interio; all rights reserved
├── CHANGELOG.md         version, source commit, build date
├── MANIFEST.json        every file: sha256, size, source path in the platform repo
├── docs/                concept book (read in order)
│   ├── 01-concept.md          what the module is and the words it uses
│   ├── 02-design-system.md    colour, type, spacing, motion, components
│   ├── 03-data-model.md       collections and how they connect
│   ├── 04-measurements.md     dimensions, units, rounding
│   ├── 05-roles-privacy.md    who sees what (and why prices never show)
│   ├── 06-staff-setup.md      spaces, patterns, custom boards + PDF cutter, Home Jewels, Vibe boards, copy
│   ├── 07-meeting-and-tv.md   the meeting flow, the TV mirror
│   ├── 08-hearts-to-book.md   hearts, Keep, notes, Confirm, versions, design book
│   ├── integration.md         wiring it into another site, incl. consumer self-serve
│   ├── run.md                 what you need to run it (and what is missing)
│   └── closure.md             computed list of included code + what it refers to
├── api/
│   ├── openapi.json     API subset served by the included backend modules
│   └── README.md        endpoint table
└── code/
    ├── frontend/        React 18 sources (import closure of the module's screens) + package.json subset
    └── backend/         FastAPI modules (import closure) + main.py + requirements.txt subset
```

## How to read it

1. Read `docs/01-concept.md`, then the docs in number order.
2. Use `api/README.md` to see every endpoint.
3. Use `docs/closure.md` to find out where a feature lives in the code.
4. Read `docs/integration.md` before you plan the consumer site.

## Status

The code is a snapshot of the working platform at the commit given in `CHANGELOG.md`. It was cut along its imports, so every file in `code/` resolves its own imports. The ready-made app shell (sign-in, router, layout) is not part of the module. `docs/run.md` lists exactly what to provide.
