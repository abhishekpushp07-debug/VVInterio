# VVC3 journeys

superseded: the VV "Customers" labels, and the VV profile without payments or agreement.

- JRN-1900 · steps: open the Veena Vatika module and walk through its pages · expected: the list, tab and titles read "Families of Veena Vatika"; no visible "Customer" or "Customers" text remains; "Add family" works.
- JRN-1901 · steps: open a VV fixture family profile · expected: the sections appear in order (Overview, Home & rooms, Confirmed selections, Measurement, Quotation, Deal & payments, Agreement, Documents & VV files, Visits & log, Timeline); the VV stage, next step, visits and log are as before.
- JRN-1902 · steps: on the VV profile, add a payment with GST % and amount, and download its receipt · expected: the payment and receipt appear; the same payment appears on that family's Families profile; the totals match.
- JRN-1903 · steps: on the VV profile, generate the deal agreement PDF, then upload a signed copy · expected: both appear on the VV profile and on the Families profile; they download in-app.
- JRN-1904 · steps: sign in as a role without payment rights (per the CUS2 rules) and open the VV profile · expected: the payment and agreement controls are hidden or read-only exactly as on the Families profile; the API refuses the writes.
- JRN-1905 · steps: open a meeting for that family → Heart, Summary, TV · expected: no payment or agreement amounts anywhere.
- JRN-1906 · steps: view the VV profile at 390 and 1280 · expected: 0 sideways overflow; long sections collapse on the phone.
- JRN-1907 · steps: run the snapshot diff and the MEET3/VBL1/INSP6 regressions · expected: 0 changed existing families, payments, agreements, VV stages, logs or files; Confirmed selections still works on the VV profile.
