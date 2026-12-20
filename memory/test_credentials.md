# Test credentials — VV Interio Test Studio (fictional, test-only)

App URL: the preview URL in /app/frontend/.env (REACT_APP_BACKEND_URL). Sign-in at `/signin`.
Auth: JWT in httpOnly cookie `vv_session` (also returned as `token` in the login JSON; `Authorization: Bearer <token>` is accepted for API tests).

All seeded accounts share one password: `VVstudio#2026` (from backend .env SEED_STAFF_PASSWORD).

| Role | Name | Email |
|---|---|---|
| Owner | Meera Kapoor | owner@vvinterio.test |
| Consultant | Rohan Mehta | consultant@vvinterio.test |
| Sales Manager (Consultant + sales_manager flag, PRES4) | Ananya Rao | sales.manager@vvinterio.test |
| Designer | Kavya Iyer | designer@vvinterio.test |
| Publisher | Arjun Nair | publisher@vvinterio.test |
| Estimator | Sneha Pillai | estimator@vvinterio.test |
| Finance maker | Vikram Shah | finance.maker@vvinterio.test |
| Finance checker | Priya Desai | finance.checker@vvinterio.test |
| Front desk | Neha Joshi | frontdesk@vvinterio.test |

Branch for all seeded accounts: "Main showroom".
Employees added via People get a temporary password shown once in the UI toast / API response (`temporary_password`) and copied to the in-app Test outbox.


## Production (Cycle 10.5 deploy fix)
- A fresh production DB seeds ONLY the Owner account: owner@vvinterio.test, password = env SEED_STAFF_PASSWORD. The other test roles exist only in preview, or when VV_SEED_TEST_ACCOUNTS=1 is set.

## VV1 Veena Vatika module (/vv)
- No new accounts. Owner + Designer edit; Consultant + Front desk view only; Estimator / Publisher / Finance have no access.
- Do NOT click "Create Veena Vatika" in tests on the live preview (it creates the real project). Create a test project via API instead: `POST /api/vv/projects {"name":"tscheck …"}` (names starting "tscheck" are test_only) and open `/vv?project=<id>` or `/vv/towers/<tower id>`. Clean up: delete sites/towers/floors/units/vv1_log with that site_id.

- Real Owner (preview + production): mani@vvinterio.com / Manishankar — password ONLY in the OWNER_LOGIN_PASSWORD secret (never written here). Preview keeps owner@vvinterio.test for tests; production renames it in place to mani@vvinterio.com (the old login stops working there).
