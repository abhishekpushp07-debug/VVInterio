# OPS1 — journeys (deploy safety)

Requirement: [requirement.md](requirement.md).

- id: JRN-476
  steps: Owner presses Deploy after this work (simulated: list the main env's packages and dry-run install them from public PyPI in a clean temp venv).
  expected: Zero packages fail to resolve; no torch, torchvision, open_clip_torch, timm or transformers in the list.

- id: JRN-477
  steps: Restart the backend three times from cold.
  expected: /api/health answers 200 within 20 s each time; login, Families, InDesign, Selection PDF download and the public /designs/minimal-06 page all still work.

- id: JRN-478
  steps: Studio runs picture auto-approval on a batch of at least 20 pending pictures.
  expected: Pictures are classified by the local models through the separate curation env; 5 previously classified pictures re-checked get the same room/style labels.

- id: JRN-479
  steps: Temporarily rename the curation env, then open the picture curation screen and the rest of the app.
  expected: Curation shows "Picture models not installed on this server"; every other screen works normally; restoring the env brings curation back.

- id: JRN-480
  steps: Check what git would commit.
  expected: `.env` is listed in .gitignore; `git ls-files` shows no .env file; no secret value appears in any tracked file; backend/.env and frontend/.env still exist in the preview pod.

- id: JRN-481
  steps: Check the AI spend log after this work.
  expected: Zero paid AI calls.
