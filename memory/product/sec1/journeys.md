# SEC1 — journeys

Requirement: [requirement.md](requirement.md).

- id: JRN-482
  steps: Owner signs in, opens Change password (≤2 taps from the profile/menu), enters current + new 10+ char password twice, saves; signs out; signs in with the new password.
  expected: "Password changed" shown; old password now fails with "Email or password is incorrect"; new password signs in.
- id: JRN-483
  steps: Enter a wrong current password.
  expected: "Current password is incorrect"; old password still works.
- id: JRN-484
  steps: Enter a 6-character new password; then enter two different new passwords.
  expected: "Use at least 10 characters"; then "Passwords do not match"; nothing changed.
- id: JRN-485
  steps: Owner signed in on two browsers; changes password in browser A; refreshes browser B.
  expected: Browser B is sent to sign-in; browser A stays signed in. (interpreted)
- id: JRN-486
  steps: Owner opens People, presses Reset password for the Consultant.
  expected: A temporary password is shown once; the Consultant can sign in with it; the old one fails.
- id: JRN-487
  steps: Consultant calls the reset API for another staff member.
  expected: 403 "Only the Owner can reset passwords".
- id: JRN-488
  steps: Search backend logs and API responses after the above.
  expected: No password value appears except the one-time temporary password in the reset response.
