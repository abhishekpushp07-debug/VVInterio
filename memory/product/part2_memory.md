# PART 2 — parked idea (memory only, DO NOT PLAN OR BUILD YET)

Status: PARKED by the Owner (Dec 13, 2026). "These are the second half, not for now, but after on. Make it part 2, phase 1 to 30. Do not start these phases right now. We'll talk about it later on: the company, the application, everything. Firstly, we need to first complete the website, which is part 1 ongoing."
- Part 1 = the current VV Interio website + ERP (all phases in overview.md, incl. the picture plan and LG). Part 1 finishes first.
- Part 2 = Phases P2-01 … P2-30. Content of those 30 phases is NOT decided — plan them together with the Owner later.

## What the Owner described (verbatim intent, captured as said)
1. Anyone can open a sign-up / sign-in page and create a company.
2. Company code: the owner types the company name, e.g. "KK Construction". The first word "KK" is taken automatically as the first 2 letters of the code; the owner then types 4 more characters, e.g. "FF24". The company code becomes "KKFF24". (Owner's words: "a 4-digit, 6-digit code, a 4-digit code with the first 2 letters as alphabets, like KKFF24".)
3. The owner makes his own login with his phone number + a 4-digit PIN.
4. The owner gives the company code to his staff. A staff member signs up as staff by entering the code, their phone number and their own PIN. The request goes to the owner for approval.
5. Once the owner approves, the staff member gets access.
6. "Everybody, all the companies, will get access to our database." All companies use the shared VV database.
7. "You will have to build an app also for this" — a mobile app as well as the website.

## Open questions to ask the Owner when Part 2 is discussed (do not ask now)
- Company code: are the 4 owner-chosen characters letters and/or digits? What if the first word has 1 letter or 3+ letters, or is in Hindi? What if "KKFF24" is already taken?
- Exactly which data is shared with all companies (catalogue, InDesign designs, pictures, mood boards, societies / towers / flats, rate book?) and which stays private to each company (families, leads, visits, quotes, payments, PDFs, staff). Default assumption to propose: shared library, private customers and money.
- Does each company get its own logo / brand on PDFs, website pages and TV?
- Staff roles on approval (the current 8 roles?) and who can approve besides the owner.
- Phone verification (SMS OTP has a per-message cost) and PIN safety (lockout after wrong tries, PIN reset).
- What happens to today's VV Interio staff logins (email + password) — migrate to phone + PIN?
- Is it free or paid for other companies (subscription / plans)?
- Picture licences when other companies use the shared pictures (Unsplash / Pixabay / CC terms, VV-owned AI images, VV's own project photos) — needs a rights review before sharing.
- Mobile app: Android + iPhone, which features first (staff on site? families?).

## Build notes for later (CTO)
- Web app is built first (Part 1); the mobile app is a separate Expo build that mirrors it (e1_expo_frontend_dev), against the same backend.
- Multi-company means every private record gets a company id and every request is checked against it; this is a large, sensitive change and needs its own isolation tests.
