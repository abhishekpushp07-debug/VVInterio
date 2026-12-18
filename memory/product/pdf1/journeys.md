# PDF1 journeys

- id: JRN-980
  steps: Owner uploads a 10-page tscheck PDF (generated, with 2 product photos per page plus a logo on every page) to a tscheck tower's Specific panel.
  expected: A job starts with progress "Page n of 10". When it finishes, the review grid shows about 20 photo candidates grouped by page.
- id: JRN-981
  steps: Open "Filtered out".
  expected: The repeated logo and tiny images are listed there, not in the main grid.
- id: JRN-982
  steps: Select all on page 1 and 2 photos on page 2, set category Wardrobe, then Add.
  expected: 4 Specific items are created on the tower. They show in its flats labelled with the PDF name and page.
- id: JRN-983
  steps: Crop one candidate, then add it.
  expected: The added picture is the cropped one, and the original is kept.
- id: JRN-984
  steps: Leave the page mid-job and come back through "PDFs on this place".
  expected: The job shows its progress or its finished review set.
- id: JRN-985
  steps: Upload an encrypted PDF and a broken PDF.
  expected: Each is refused with a plain reason.
- id: JRN-986
  steps: Download the original PDF.
  expected: The bytes match the uploaded file.
- id: JRN-987
  steps: Consultant, Front desk and a signed-out user call the PDF upload API.
  expected: 403 / 403 / 401.
- id: JRN-988
  steps: While a 100-page tscheck PDF is processing, call /api/health 10 times.
  expected: p95 latency stays under 500 ms above baseline.
