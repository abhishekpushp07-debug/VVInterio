# POL2 journeys

- id: JRN-830
  steps: Estimator signs in and opens Studio → Quotations.
  expected: The list shows quotations with number, family, flat, latest version, status and total.
- id: JRN-831
  steps: Estimator opens a tscheck quotation, changes a rate with a reason, and adds a line with a reason.
  expected: Both edits save, the totals update, and the reasons show. No deal, payment or receipt data is visible.
- id: JRN-832
  steps: Estimator tries to change a rate without a reason.
  expected: Refused.
- id: JRN-833
  steps: Create a WhatsApp link for a sent version and open /q/{token} signed out twice.
  expected: The link row shows "Opened <when>". The Timeline has exactly one "Family opened quotation" line.
- id: JRN-834
  steps: Check a fresh link that has not been opened.
  expected: "Not opened yet".
- id: JRN-835
  steps: Designer and Front desk open /studio/quotations and its API; a signed-out user opens the API.
  expected: Designer and Front desk get 403 or no menu entry. Signed-out gets 401.
- id: JRN-836
  steps: As Estimator, call GET /api/families/{id}.
  expected: Still 403 (contract unchanged).
