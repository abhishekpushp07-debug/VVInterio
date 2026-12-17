# MBR3 journeys

- id: JRN-870
  steps: Owner opens Studio → Board library → Held.
  expected: It shows the MBR3 spend "₹x of ₹1,500" and the count of AI images made, and fewer held boards than 109.
- id: JRN-871
  steps: Open the credits of an approved board that uses an AI picture.
  expected: The slot reads "AI-made picture · VV Interio", source AI (Gemini), licence VV-owned (AI-generated).
- id: JRN-872
  steps: Look at the approved AI-picture boards for Pooja, Kitchen, Kids room and Study.
  expected: Each shows the named room in an Indian home in the board's style, with no people, text, logos or festival setups.
- id: JRN-873
  steps: Present → Colours for the test family.
  expected: The approved count = 354 + newly approved. No held, rejected or draft codes appear.
- id: JRN-874
  steps: Run the e1 suite and check the ai_calls ledger.
  expected: The tests make 0 paid calls. Total phase spend is ≤ ₹1,500.
- id: JRN-875
  steps: Check Owner settings for other paid-AI features.
  expected: They are all still OFF.
- id: JRN-876
  steps: Designer tries to approve; a signed-out user calls the held API.
  expected: Designer gets 403. Signed-out gets 401.
- id: JRN-877
  steps: Compare the 354 previously approved boards and the 163 non-library boards before and after.
  expected: 0 changed.
