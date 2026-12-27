# 5 · Roles & privacy

## Staff roles (platform)

| Role | In this module |
|---|---|
| Owner | Everything: setup, meetings, PDFs, every Studio switch, Coverage, Downloads |
| Designer | Staff setup (spaces, patterns, Specific, custom boards, PDF cutter, copy, Home Jewels review); runs meetings; makes PDFs |
| Consultant | Runs meetings, hearts, notes, Confirm; makes PDFs; views setup |
| Front desk | Opens meetings, pairs the TV, hearts, notes, Confirm; views setup; no PDFs |
| Estimator | Reads notes (read-only); no presentation access |
| Publisher, Finance maker / checker | Outside this module |

The full matrix is in `10-business-rules.md` §I.

Roles are checked on the server, on every endpoint. The client only hides what a role cannot use. A request from a role without access is answered with **403** and never with partial data.

## The family

In a staff-run meeting the family has no account. The meeting is the staff member's session, and the TV is a read-only follower holding a short-lived link code (`tv_links`). The code expires, can be revoked and only exposes that one meeting.

## Privacy rules (keep them on the consumer site)

1. **No prices, ever,** in meeting, TV, Summary, Confirm, version snapshots or the design book. Endpoints that serve these surfaces are built to leave price fields out. They are not filtered on the client.
2. **Family data stays with that family.** Hearts, notes, versions and books are keyed by `family_id`. Every read checks that the caller is allowed to see that family.
3. **TV shows only the current chapter or item.** It never shows a family list or other families' names.
4. **Files are private.** Images and PDFs live in private object storage and stream through authenticated endpoints. Do not hand out public URLs for customer material.
5. **Old versions and books are immutable** (audit trail).
6. **Minimal personal data.** The module needs only a display name for the family and the flat they belong to. Phone numbers and addresses belong to the CRM, not to this module.
