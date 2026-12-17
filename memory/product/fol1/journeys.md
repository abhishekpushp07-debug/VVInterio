# FOL1 journeys

- id: JRN-850
  steps: A tscheck family's link is opened today; the Consultant opens Studio → Quotations.
  expected: The Follow-ups panel lists it under "Opened today", with Q-number, family, flat, version, open time (IST) and a Call link.
- id: JRN-851
  steps: A tscheck link has an expiry within 2 days and was never opened.
  expected: It is listed under "Expiring, not opened". Resend creates a new link and opens wa.me with it, and the old link still works until its own expiry.
- id: JRN-852
  steps: A tscheck quotation was sent more than 7 days ago with no opened link (set via fixture).
  expected: It is listed under "No response in 7 days".
- id: JRN-853
  steps: An opened link at 23:50 IST yesterday.
  expected: It is not in "Opened today".
- id: JRN-854
  steps: Estimator, Designer and Front desk open the page and call the follow-ups API; a signed-out user calls it too.
  expected: Estimator, Designer and Front desk see no panel and get 403. Signed-out gets 401.
