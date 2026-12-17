# POL2 — Estimator quotations page, link-opened notice

Version: pol2 (17 Dec 2026). Builds on COST1 and POL1.

## Decisions (root, as CTO)
- Estimators work on quotations from a dedicated Studio page, so the family-page contract (Estimator gets 403) does not change. The page shows only the quotation data the Estimator already has rights to. (interpreted)
- The link-opened notice is passive (a chip and a Timeline line). There are no push messages and no auto-WhatsApp.

## Functional requirements
- REQ-1210 [always] The system shall show Owner, Consultant and Estimator a Studio → Quotations page listing every non-archived quotation with number, family, flat, latest version, status (Draft / Sent / Used as deal) and total.
- REQ-1211 [event] When an Estimator opens a quotation from that page, the system shall show its lines and allow rate edits and line add/remove with a reason, using the existing COST1 rules.
- REQ-1212 [state] While the user is an Estimator, the system shall hide deal, payment and receipt data on the quotation page.
- REQ-1213 [event] When a family first opens a quotation link, the system shall record the time once and add "Family opened quotation Q-… v… link" to the Timeline for money roles.
- REQ-1214 [always] The system shall show "Opened <when>" or "Not opened yet" on each link row and on the Quotations list.
- REQ-1215 [unwanted] If a Designer, Front desk user or signed-out user opens the Quotations page or its API, then the system shall refuse with 403 (signed-out 401).
- REQ-1216 [always] The system shall keep the GET /api/families/{id} contract and the mobile app unchanged.
