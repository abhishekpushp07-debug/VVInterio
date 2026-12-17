# POL1 — quotation compare, quotation sharing, picture-card review queue

Version: pol1 (17 Dec 2026). Builds on COST1 ([../cost1/requirement.md](../cost1/requirement.md)), CUS4 receipt links (private, 7-day, revocable) and ASSET1 A1.12 (155 cards flagged "needs review").

## Decisions (root, as CTO)
- Sending a quotation follows the receipt-link pattern: a private link that expires in 7 days, can be revoked, opens a read-only quotation page with a PDF, and goes out by WhatsApp tap only. (interpreted)
- The review queue edits metadata only. It never changes placements.

## Functional requirements
- REQ-1190 [event] When money-role staff pick two versions of a quotation, the system shall show the line-by-line differences: added, removed, quantity changed, rate changed, and the total change.
- REQ-1191 [event] When money-role staff tap "Send on WhatsApp" for a sent (frozen) version, the system shall create a private 7-day link and open wa.me with the studio sign-off and the link.
- REQ-1192 [unwanted] If the version is a draft, then the system shall refuse with "Send the quotation first".
- REQ-1193 [state] While a quotation link is valid, the system shall show the read-only quotation page and PDF without sign-in.
- REQ-1194 [unwanted] If a quotation link is revoked, expired or unknown, then the system shall show "This link is no longer active".
- REQ-1195 [always] The system shall keep quotation links out of the sitemap and search engines (noindex, robots).
- REQ-1196 [always] The system shall store only a hash of the quotation link token.
- REQ-1197 [always] The system shall log quotation link create and revoke on the Timeline for money roles.
- REQ-1198 [always] The system shall show the Owner a "Needs review" queue in Studio → Assets listing the flagged picture cards with the picture and each blank or flagged field.
- REQ-1199 [event] When the Owner fills or confirms a field, the system shall save it, record who and when, and clear that field's flag.
- REQ-1200 [event] When all of a card's flags are cleared, the system shall remove the card from the queue.
- REQ-1201 [always] The system shall leave asset placements, meetings and Present unchanged by review edits.
- REQ-1202 [unwanted] If a Designer, Front desk user or signed-out user calls a quotation-link or review-queue write API, then the system shall refuse with 403 (signed-out 401).
