# CONF2 · journeys

- JRN-2040 · steps: VV family with flat + model, heart 5 items incl. a Home Jewel and an AI concept → Heart page → Confirm · expected: "Confirmed · version N"; profile Confirmed selections shows version N.
- JRN-2041 · steps: same family, change one Keep toggle → Summary → Final confirmation → accept · expected: version N+1 confirmed.
- JRN-2042 · steps: tap Confirm again with nothing changed · expected: "Confirmed · version N+1 · nothing new to confirm", button visibly disabled, no error.
- JRN-2043 · steps: legacy (non-VV) family meeting, hearts incl. a CONT1-hidden hearted picture → Confirm on Heart and on Summary · expected: both confirm.
- JRN-2044 · steps: VV family with a flat but no model, nothing hearted → Confirm · expected: confirms (MEET3 rule).
- JRN-2045 · steps: meeting with no flat linked → Heart page and Summary · expected: plain "Add the family's flat to confirm" with a button that opens the link-flat step; never a missing/silent button.
- JRN-2046 · steps: simulate server 500 / network drop on confirm · expected: "Couldn't confirm · Ref … · Retry"; hearts unchanged; Retry confirms once the server is back.
- JRN-2047 · steps: Front desk, Consultant, Designer, Owner each confirm · expected: all allowed roles confirm; Estimator sees a read-only reason.
- JRN-2048 · steps: compare hearts/selections/notes before and after JRN-2040..2047 · expected: 0 changed except the new versions.
