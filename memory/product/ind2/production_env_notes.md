# Production environment — do not copy
- `GAL1_ALLOW_LOOPBACK` (backend/.env, preview only): lets the GAL1 link reader reach the local fake walkthrough sites on 127.0.0.1:8765–8799 for tests.
  Never copy it to production. Since IND2 the reader ignores it whenever the app runs in production (APP_URL without "preview", or a request host that is not a preview / local host). Also listed as `prod_pack.ENV_DO_NOT_COPY`.
