# OPS1 — Deploy safety: lightweight live build + secrets hygiene

Version: ops1 (runs first, before finishing ID3)
Overview: [../overview.md](../overview.md). Handoff: [../HANDOFF_GUIDE.md](../HANDOFF_GUIDE.md) §4.2–4.3.

## Goal
The next "Deploy" from preview to https://b2bpe.com must never fail on the local picture models, and no secret can ever be committed to GitHub. Picture curation keeps working in preview.

## Facts found (Dec 14 2026, orchestrator check)
- Main backend env `/root/.venv` still contains torch 2.15.0+cpu, torchvision 0.29.2+cpu, open_clip_torch, timm, transformers 4.47.1, tokenizers 0.21.4. The deployer installs a freeze of this env; "+cpu" wheels are not on PyPI → deploy crash.
- `/app/backend/requirements-preview-curation.txt` exists; `/app/backend/requirements.txt` holds onnxruntime (fine).
- `.gitignore` has no `.env` entry; no `.env` file is tracked in git today. Platform support confirmed: deployment reads the preview environment (not git), so ignoring `.env` is safe. `backend/.env` and `frontend/.env` must stay in place in the preview pod.

## Functional requirements
- REQ-702 [always] The system shall keep torch, torchvision, open_clip_torch, timm and transformers out of the main backend environment.
- REQ-703 [always] The system shall run the local picture models (OpenCLIP / SigLIP) from a separate curation virtualenv outside `/app` (`/root/vv-curation-venv`) that `backend/curation_env/make_env.sh` can recreate from `backend/curation_env/models.pip` (no second `requirements*.txt` anywhere in backend, so the deployer can never pick up torch). (interpreted)
- REQ-704 [event] When picture curation or auto-approval runs, the system shall call the curation virtualenv as a separate process.
- REQ-705 [unwanted] If the curation virtualenv is missing, then the system shall show "Picture models not installed on this server" on the curation screen while every other screen keeps working.
- REQ-706 [always] The system shall boot the backend with no torch stack installed.
- REQ-707 [always] The system shall resolve every package in the main env's `pip freeze` from public PyPI.
- REQ-708 [always] The system shall restore tokenizers to the version the main env needed before the torch stack was added. (interpreted)
- REQ-709 [always] The system shall list `.env` and `*.env` patterns in `/app/.gitignore` while leaving the preview pod's `backend/.env` and `frontend/.env` files untouched.

## Quality requirements
```
Q-702  Tag: Deploy.Resolvable
       Scale: packages in main-env pip freeze that fail `pip install --dry-run --no-deps` from PyPI
       Meter: dry-run against a clean temp venv, 1 run
       Must: 0
       Plan: 0
Q-703  Tag: Deploy.ColdStart
       Scale: s from backend start (fresh process, no torch) to /api/health 200
       Meter: 3 cold restarts
       Must: ≤ 20
       Plan: ≤ 8
Q-704  Tag: Curation.StillWorks
       Scale: pictures classified in one real local batch via the separate env
       Meter: 1 batch of ≥ 20 pending pictures
       Must: ≥ 20 classified, same labels as before on 5 re-checked pictures
       Plan: same
Q-705  Tag: Secrets.Exposure
       Scale: .env files or secret values tracked in git
       Meter: `git ls-files` + grep of key names' values, 1 run
       Must: 0
       Plan: 0
Q-706  Tag: Cost.AI
       Scale: paid AI calls during this work
       Meter: AI spend log
       Must: 0
       Plan: 0
```
