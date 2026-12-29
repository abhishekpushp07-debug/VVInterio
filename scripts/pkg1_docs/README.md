# vv-presentation-module

This package holds the presentation module of the VV Interio platform: the concept, the code and the API contract. A family is walked through ideas **for their own flat**. They heart what they love, add notes, keep or reject what came with a vibe, and confirm. Each confirmation becomes a frozen version and, later, a design book PDF. Staff prepare everything behind the scenes, per model space.

The package ships **no assets** (images, fonts, PDFs, logos), **no data** and **no secrets**. Bring your own.

## Start here (one page for a new developer)

**Day 1: understand it (≈ 90 min)**

| Read | Why |
|---|---|
| `docs/01-concept.md` | The idea, the vocabulary (Pattern, Look, Keep / Rejected, Home ♥…) and the system diagram |
| `docs/09-chapters.md` | **The heart of the book.** Every chapter: what the family sees, every interaction, switches, endpoints, TV, edge cases, wireframes |
| `docs/10-business-rules.md` | Every rule the server enforces (no amounts, notes never on TV, one look per room, limits, versions, roles) |
| `docs/11-home-and-vv-connect.md` | Home ("Staged") and VV Connect: the contract, the Owner's ChatGPT texts, the phone host-page rule, production safety |

**Day 2: the system behind it**

| Read | Why |
|---|---|
| `docs/03-data-model.md` | Collections and invariants |
| `docs/06-staff-setup.md` | How content gets in: spaces, patterns, Specific, custom boards + PDF cutter, Home Jewels, vibe boards, copy |
| `docs/07-meeting-and-tv.md` | End-to-end meeting sequence and TV pairing |
| `docs/08-hearts-to-book.md` | Hearts → Heart hub → Summary → Confirm → version → design book |
| `docs/04-measurements.md`, `docs/05-roles-privacy.md`, `docs/02-design-system.md` | Sizes, privacy, look and feel |

**Day 3: build on it**

| Read | Why |
|---|---|
| `docs/integration.md` | Embedding it in the consumer site, env variable names, **consumer self-serve** |
| `docs/run.md` | What you must provide to run it (there is no standalone demo) |
| `docs/closure.md` | How the code was cut, and what it refers to but doesn't ship |
| `api/README.md` + `api/openapi.json` | Every endpoint the included code serves |

## Where things live in the code

| Feature | Frontend (`code/frontend/src/`) | Backend (`code/backend/`) |
|---|---|---|
| Meeting shell, chapter bar, Leave the meeting | `pages/p5/Present.jsx`, `present2/backstack.jsx` | `families.py` (sessions), `pres4.py` |
| Welcome / Your home + walkthrough bar | `present2/Welcome.jsx`, `present2/HomeDetails.jsx`, `present2/Stage.jsx` | `present2.py`, `mod1.py` (pack) |
| InDesign: Home ♥ | `present2/InDesignShell.jsx`, `present2/vibe/HomeBoards.jsx`, `present2/vibe/BoardDetail.jsx` | `ind4.py` |
| InDesign: World of Vibes | `present2/vibe/VibeBoard.jsx` | `vb1.py`, `vb2.py`, `roomplan.py` |
| Inspiration (Pattern · Specific · Inspirational · WoA) | `present2/InspirationShell.jsx`, `present2/InspoBrowse.jsx`, `present2/cards/*` | `card1.py`, `pat1.py`, `spec1.py`, `insp6.py` |
| Home Jewels | `present2/JewelStore.jsx` | `hj3.py` (meeting), `hj1.py` / `hj4.py` (Studio) |
| Hearts | `present2/RoomHeart.jsx` | `card1.py` (`/heart`, `/unheart`, `/undo`) |
| Heart hub | `present2/HeartHub.jsx`, `present2/ChooseHub.jsx` | `hrt1.py` |
| Summary, Keep / Rejected, Final confirmation | `present2/VvSummary.jsx`, `present2/BookDraft.jsx` | `roomplan.py`, `pre5.py` (confirm, versions), `meet3.py` |
| Notes | `present2/notes/*` | `note1.py`, `note2.py` |
| TV | `pages/p5/Tv.jsx`, `pages/p5/Stage.jsx`, `present2/Tv*.jsx` | `families.py` (`/public/tv/*`) |
| Design book | `components/cus/ConfirmedSelections.jsx` | `meet3.py`, `design3.py`, `design3_pdf.py` (classic: `book1*.py`) |
| Staff setup | `pages/vv/*` (models, spaces, patterns, `boards.jsx`, `VvPdf.jsx`, copy), `pages/hj1/*`, `pages/studio/VibeSources.jsx` | `vv1.py`, `mod1.py`, `pat1.py`, `ind4.py`, `pdf2.py`, `copy1.py`, `hj*.py` |

## Package layout

```
vv-presentation-module/
├── README.md  LICENSE  CHANGELOG.md  MANIFEST.json (sha256 + source path per file)
├── docs/      01–10 concept book, integration, run, closure
├── api/       openapi.json (subset) + README.md (endpoint table)
└── code/
    ├── frontend/   React 18 import closure + package.json subset + Tailwind config
    └── backend/    FastAPI import closure + main.py (mounts every included router) + requirements.txt subset
```

The code is a snapshot at the commit in `CHANGELOG.md`, cut along its imports:
- Every relative import resolves inside `code/`.
- Every backend module imports once env values and fonts are provided.
- The app shell (sign-in, router, layout) is not included. `docs/run.md` lists exactly what to provide.

Licence: Proprietary — VV Interio; all rights reserved.
