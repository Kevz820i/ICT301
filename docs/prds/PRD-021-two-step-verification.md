# PRD-021: Two-Step Verification

Priority: High (MVP, must have)
Build order: 1

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 1: Secure access for users and administrators |
| **Release** | MVP |
| **Dependencies** | PRD-002 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
Two-step verification adds an extra sign-in check using codes from an authenticator app. It is optional for standard users and required for administrators.

## 2. Objective
Reduce the risk of account takeover when a password is exposed, while giving users a safe recovery option.

## 3. User Roles
Signed-in users may enable two-step verification. Administrators must use it. Administrators may reset another user's setup.

## 4. User Stories
1. As a user, I want to protect my account with an authenticator-app code so a stolen password alone is not enough to sign in.
2. As a user, I want one-time backup codes so I can recover access if I lose my authenticator app.
3. As an administrator, I want to reset a user's two-step verification so they can securely set it up again.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Allow standard users to enable two-step verification; require it for every administrator account. |
| **FR-002** | Require a current authenticator-app code during sign-in for accounts with two-step verification enabled. |
| **FR-003** | Provide exactly 10 one-time backup codes when a user enables two-step verification. |
| **FR-004** | Accept each backup code once only, then mark it as used. |
| **FR-005** | Allow an administrator to reset another user's two-step verification; invalidate that user's old setup and backup codes and require a new setup at their next sign-in. |
| **FR-006** | Allow a standard user to turn off their optional two-step verification after confirming their password. |
| **FR-007** | Never display authenticator secrets or backup codes again after the initial setup and recovery-code display. |

## 6. Non-Functional Requirements
Verification and recovery should be clear and accessible. Codes must not be recorded in audit history or shown to another user.

## 7. User Interface Requirements
Provide a simple setup flow, authenticator-app code entry, a one-time display of 10 backup codes, and a clear administrator reset action.

## 8. Data Requirements
Keep only the information needed to confirm enrollment and prevent reuse of backup codes. Do not retain one-time codes or backup-code values in readable form.

## 9. Business Rules
Administrators cannot opt out. A user whose setup is reset must complete setup again before continuing to protected features. Backup codes are single-use.

## 10. Acceptance Criteria
1. Given a standard user who has not enabled two-step verification, when they sign in, then they can continue with the normal sign-in flow.
2. Given a standard user who enabled two-step verification or any administrator, when signing in, then a valid authenticator-app code is required.
3. Given a user enabling two-step verification, then exactly 10 backup codes are shown once and each can be used only once.
4. Given an administrator resetting a user's setup, then old authenticator and backup codes stop working and the user must enroll again.
5. Given a user attempting to disable an administrator's required verification, then the change is refused.

## 11. Error Handling and Edge Cases
Explain invalid or expired codes clearly. Provide a safe recovery path when the authenticator is unavailable, and prevent reuse of a backup code.

## 12. In Scope
Optional user enrollment, required administrator verification, authenticator-app codes, 10 one-time backup codes, administrator reset, and recovery guidance.

## 13. Out of Scope
Text-message codes, hardware security keys, and administrator access to users' authenticator secrets or backup codes.

## 14. Dependencies
Requires PRD-002 (sign-in and administrator roles).

## 15. Success Criteria
Checks confirm optional user enrollment, required administrator verification, single-use backup codes, secure administrator reset, and no code disclosure.

## 16. Problem
Password-only sign-in does not provide enough protection for sensitive accounts.

## 17. User Journeys
A user opts in and saves their recovery codes; an administrator signs in with a second step; a user who loses access requests an administrator reset.

## 18. Assumptions
Users can install and use an authenticator app. Administrators have a separate recovery path if their verification device is lost.

## 19. Telemetry
Record enrollment, reset, recovery, and verification outcomes without recording codes or authenticator secrets.
