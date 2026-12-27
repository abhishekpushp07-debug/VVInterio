# Running it — what is missing

There is **no runnable demo** in this package. The code is the module's import closure: every included file's imports resolve inside the package, every Python module imports cleanly once the backend fonts are present, and every JS relative import resolves. Running it end to end still needs the parts below, which belong to the platform shell or are deliberately excluded.

## Backend

| Missing | Why | What to provide |
|---|---|---|
| MongoDB with data | no data is shipped | A MongoDB instance; create projects, towers, models (with spaces) and a family through the staff API or your own seed. Use grey placeholder images. |
| Environment | secrets are never shipped | `MONGO_URL`, `DB_NAME`, `CORS_ORIGINS`, session / JWT secret, object-storage credentials (see `storage.py`); `EMERGENT_LLM_KEY` only if you enable the optional paid "Read with AI" PDF step |
| Fonts for the PDF book | assets are excluded | TTF files in `code/backend/fonts/` named as listed in `docs/closure.md` (Cormorant Garamond 500 + italic, Manrope 400/600, DejaVu Sans), plus a FreeSerif system font for Devanagari. `book1_pdf.py` and `design3_pdf.py` register them at import time. |
| System tools | not Python packages | `tesseract-ocr` (PDF cutter OCR) and `poppler` / MuPDF runtime libraries used by the PDF renderer |
| Staff sign-in | platform shell | the platform's auth endpoints are not part of the module; supply a user with a role (`core.py` contract) |
| Optional feature modules | imported only inside functions | listed in `docs/closure.md` ("Optional platform modules"); those code paths need your own implementation or stay off |

## Frontend

| Missing | What to provide |
|---|---|
| App shell | `index.js`, `App.js`, router and auth context: mount the screens listed in `integration.md` |
| Brand assets, fonts, imagery | your own; grey placeholders are fine |
| `REACT_APP_BACKEND_URL` | your backend's URL |
| Build tooling | CRA + craco + Tailwind (configs included), then `yarn install` with `code/frontend/package.json` |

## Quick check

```bash
cd code/backend && python -m compileall -q .        # compiles
python -c "import main; print(len(main.app.routes))" # imports (needs env + fonts)
```
