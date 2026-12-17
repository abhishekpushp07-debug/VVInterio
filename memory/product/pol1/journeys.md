# POL1 journeys

- id: JRN-810
  steps: On a tscheck family with v1 sent and v2 edited (one qty change, one added line), the Consultant opens Compare v1 ↔ v2.
  expected: The changed quantity shows old → new, the added line is marked Added, and the total difference is in ₹.
- id: JRN-811
  steps: Consultant taps Send on WhatsApp on sent v1.
  expected: A wa.me link opens with the sign-off and the private link. The Timeline logs it.
- id: JRN-812
  steps: Try Send on WhatsApp on a draft version.
  expected: "Send the quotation first".
- id: JRN-813
  steps: Open the link signed out.
  expected: A read-only quotation page with totals and a working PDF. It has noindex, and /q/ is disallowed in robots.txt.
- id: JRN-814
  steps: Revoke the link, then open it again. Also try an unknown token.
  expected: "This link is no longer active" for both.
- id: JRN-815
  steps: Designer and Front desk try to create or revoke a link, or open Compare. A signed-out user tries too.
  expected: Designer and Front desk get 403. Signed-out gets 401.
- id: JRN-816
  steps: Owner opens Studio → Assets → Needs review.
  expected: Flagged cards show (about 155) with their pictures and flagged fields.
- id: JRN-817
  steps: Owner fills a blank material on a tscheck card (or confirms then restores a real one).
  expected: The flag clears, and who and when are recorded. The card leaves the queue when it has no flags left. Placements are unchanged.
