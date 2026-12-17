# FOL1 — Follow-ups today (quotations)

Version: fol1 (17 Dec 2026). Builds on POL1 and POL2.

## Decisions (root, as CTO)
- The used_as_deal date and name in older COST1 responses stay as they are. They are not money figures and the UI hides them. Keeping the contract unchanged wins.
- Follow-ups are a passive list. Nothing is sent automatically, and resending is a WhatsApp tap.

## Functional requirements
- REQ-1220 [always] The system shall show Owner and Consultants a "Follow-ups" panel on Studio → Quotations with three groups:
  - Opened today (IST)
  - Link expiring within 2 days and not opened
  - Sent more than 7 days ago with no link opened
- REQ-1221 [always] The system shall show each follow-up with Q-number, family, flat, version, when it was sent or opened, and a "Call" tel: link where a mobile exists.
- REQ-1222 [event] When staff tap "Resend" on an expiring or expired item, the system shall create a fresh 7-day link for the same sent version through the existing POL1 link flow and open WhatsApp.
- REQ-1223 [always] The system shall compute "today" and the expiry windows in India time.
- REQ-1224 [state] While the user is an Estimator, Designer or Front desk, the system shall hide the Follow-ups panel and refuse its API (Estimator, Designer, Front desk 403; signed-out 401). (interpreted: follow-ups are a sales task)
- REQ-1225 [always] The system shall leave existing quotation, link and family contracts and the mobile app unchanged.
