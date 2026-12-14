# SEC1 — Change password (self-service) + Owner reset

Version: sec1 (Dec 14 2026). Overview: [../overview.md](../overview.md).

## Goal
The Owner and every staff member can change their own password inside the app, and the Owner can reset a staff member's password — needed because the seed Owner password is in old git history and the app has no way to change it today.

## Functional requirements
- REQ-710 [event] When a signed-in user submits current password + new password + confirmation on "Change password", the system shall replace their password and show "Password changed".
- REQ-711 [unwanted] If the current password is wrong, then the system shall keep the old password and show "Current password is incorrect".
- REQ-712 [unwanted] If the new password is shorter than 10 characters, then the system shall reject it with "Use at least 10 characters".
- REQ-713 [unwanted] If the new password and confirmation differ, then the system shall reject it with "Passwords do not match".
- REQ-714 [event] When a password is changed, the system shall end every other session of that user. (interpreted)
- REQ-715 [event] When the Owner presses "Reset password" for a staff member in People, the system shall set a new temporary password shown once. 
- REQ-716 [unwanted] If a non-Owner calls the reset, then the system shall answer 403 "Only the Owner can reset passwords".
- REQ-717 [always] The system shall never log or return any password except the one-time temporary password.

## Quality
```
Q-710  Tag: Security.Lockout   Scale: users locked out after a valid change   Meter: e2e, 3 runs   Must: 0   Plan: 0
Q-711  Tag: Security.Exposure  Scale: password values in logs / API responses (other than temp)   Meter: grep logs + responses   Must: 0   Plan: 0
Q-712  Tag: Ease.Find          Scale: taps from any screen to "Change password"   Meter: e2e   Must: ≤3   Plan: ≤2
```
