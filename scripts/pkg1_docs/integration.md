# Integration guide

## Backend

1. Python 3.11, then `pip install -r code/backend/requirements.txt`.
2. Set the environment (`run.md`): MongoDB URL and database name, object-storage credentials, session secret.
3. `code/backend/main.py` mounts every included router on one FastAPI app. Run `uvicorn main:app`. All paths are under `/api` (see `api/README.md`).
4. Replace the platform's auth dependency (`core.py`: current user + role checks) with your site's, keeping the same contract: a user with `id`, `name` and `role`.
5. Files go through `storage.py` (private object storage: put / get / stream). Point it at your bucket or provider.

## Frontend

1. React 18 with Tailwind and shadcn/ui, built with CRA + craco. Use `code/frontend/package.json` as the dependency subset.
2. Mount the screens from your router: meeting `pages/p5/Present.jsx` at `/present/:sid`, TV `pages/p5/Tv.jsx` at `/tv`, staff setup `pages/vv/*`, family profile `pages/vv/VvCustomer.jsx`.
3. `lib/api` reads `REACT_APP_BACKEND_URL` and sends the bearer token. Wire it to your auth.
4. Supply fonts and brand imagery (none shipped). Placeholder boxes in a neutral grey are fine during development.

## Consumer self-serve

The consumer website lets a family use the module **on their own**, without a staff member running a meeting. These are the changes:

| Area | Staff-run (today) | Consumer self-serve |
|---|---|---|
| **Auth** | Staff log in; the family has no account | The family signs in (email code / Google). The account links to **one family record** and its flat, by invitation code from the sales team or by verifying the booking. |
| **Roles** | Owner / Designer / Consultant / Front desk | **No staff roles in the consumer app.** A single `family` principal can only read its own flat's content and write its own hearts, Keeps and notes. Every staff endpoint (setup, PDF cutter, copy, Studio, Downloads) stays on the staff app and is **not exposed** to the consumer site. |
| **Meeting shell** | Staff drive chapters; back stack; TV | Same chapters, driven by the family. TV becomes "cast to my TV" (same link code mechanism) or is dropped. |
| **Confirm** | Done with a consultant present | The family presses Confirm and a version is created. Optionally the version is marked "family-confirmed" so staff review it before the book goes out. |
| **Design book** | Staff make and share | The family can download the book of any of their versions. |
| **Notes** | Family or staff voice | Family voice only; staff replies come from the staff app. |
| **Privacy** | Server-side role checks | Server-side **family ownership** checks on every read and write. Rate-limit writes. Content is private and streamed (no public file URLs). The family sees only their flat. |
| **Pricing** | Stays out | **Stays out.** Prices are not on these endpoints and must not be added. Quotes remain a human conversation (or a separate, explicitly designed estimating product). |
| **Content** | Prepared by staff | Unchanged: models, spaces, patterns, custom boards, jewels and vibe boards are still prepared by staff in the staff app. The consumer app only reads them. |

Steps:
1. Add a family principal.
2. Add an ownership guard (`family_id` from the session, never from the request body).
3. Split the router into *consumer* (read content, write own reactions, Confirm, own books) and *staff* (everything else).
4. Deploy them separately.
