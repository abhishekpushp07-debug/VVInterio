# CUS4 — Accountant month pack + WhatsApp share (staff-tapped)

Version: cus4 (Dec 2026). CTO-chosen next pocket (Owner: "keep working, don't stop"). Builds on CUS2/CUS3/CUS3b. Owner + Consultants only.

## Goal
One click gives the accountant the month's GST CSV plus every receipt PDF. One tap opens WhatsApp with a polite, pre-filled reminder or receipt message for the family. Nothing is ever sent automatically.

## Functional requirements
- REQ-1079 [event] When staff press "Download month pack" on the GST summary, the system shall download `VV-Accounts-YYYY-MM.zip` containing the month's GST CSV, every receipt PDF (the frozen bytes, named by receipt number), and a `summary.txt` with totals.
- REQ-1080 [always] The system shall put cancelled receipts in a `cancelled/` folder inside the pack and leave them out of the totals.
- REQ-1081 [unwanted] If a month has no receipts, then the system shall disable the button and show "No receipts this month".
- REQ-1082 [event] When staff tap "WhatsApp reminder" on a Due-in-7-days or Overdue row (Collections) or on a milestone (family Payments), the system shall open `https://wa.me/<family mobile>` with a pre-filled, polite English + Hindi message: family name, milestone, amount due, due date (India time), VV Interio name and phone.
- REQ-1083 [event] When staff tap "Share receipt on WhatsApp" on a receipt, the system shall open wa.me with a pre-filled message carrying the receipt number, amount and date, plus a private expiring link (7 days) to that receipt's PDF.
- REQ-1084 [always] The system shall never send anything by itself: no WhatsApp API and no auto-messages. Each share is a staff tap that opens WhatsApp, logged on the family Timeline as "Reminder opened in WhatsApp" or "Receipt shared on WhatsApp".
- REQ-1085 [unwanted] If the family has no valid mobile, then the system shall disable the WhatsApp buttons with "Add a mobile number first".
- REQ-1086 [always] The system shall serve receipt share links only for that one receipt, expiring after 7 days, revocable from the receipt, with no other family data, and never listed on public pages.
- REQ-1087 [always] The system shall keep everything to Owner + Consultants (403 for others), change no payment, receipt or PDF bytes, use the LG kit and plain English, and make no paid AI call.

## Quality
```
Q-1001 Tag: Pack.Exact    Scale: mismatches between pack PDFs / CSV / summary and stored receipts for a month of 20 receipts   Meter: hash + script   Must: 0   Plan: 0
Q-1002 Tag: Share.Private Scale: data reachable via a receipt link beyond that receipt, or after expiry / revoke   Meter: API probes   Must: 0   Plan: 0
Q-1003 Tag: Auto.Send     Scale: messages sent without a staff tap   Meter: code + log review   Must: 0   Plan: 0
```

## Journeys
- JRN-722: GST summary → Download month pack → zip has CSV, receipt PDFs byte-identical to reprints, summary.txt totals = screen; cancelled receipts sit in cancelled/.
- JRN-723: Month with no receipts → button disabled, "No receipts this month".
- JRN-724: Collections Overdue row → WhatsApp reminder → wa.me URL with the right number and the message (name, milestone, ₹ amount, IST due date); Timeline logs it.
- JRN-725: Receipt → Share on WhatsApp → wa.me with the receipt no. + link; the link opens only that PDF signed out; after revoke (or 7 days, simulated) it is refused.
- JRN-726: Family without a mobile → WhatsApp buttons disabled with "Add a mobile number first".
- JRN-727: Designer / Front desk / Estimator → no buttons; APIs 403.
- JRN-728: Record payment form date defaults to today in India time at 00:30 IST.
- JRN-729: Regression: CUS1–CUS3b tests pass; no receipt bytes changed.
