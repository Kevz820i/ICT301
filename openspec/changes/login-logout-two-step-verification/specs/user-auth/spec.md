# Spec Delta

## Purpose

Provides secure account sign-in, authenticator-based two-step verification, and predictable session controls for users and administrators of the platform.

## ADDED Requirements

### Requirement: Sign in with an active account
The system SHALL authenticate a person using their registered email and password, and SHALL establish authenticated access only after all required verification steps succeed.

#### Scenario: Successful password-only sign-in
- **WHEN** an active user without two-step verification submits the correct email and password
- **THEN** the system signs them in and returns them to their requested page or dashboard

#### Scenario: Generic credential failure
- **WHEN** a visitor submits an unrecognized email or an incorrect password
- **THEN** the system displays the same message, "Email or password is incorrect," without revealing whether the email is registered

#### Scenario: Deactivated account
- **WHEN** a deactivated account submits otherwise correct credentials
- **THEN** the system refuses sign-in and tells the person to contact an administrator

### Requirement: Pause repeated password failures
The system SHALL pause sign-in attempts for an account after five failed password attempts within a rolling 15-minute period, for 15 minutes.

#### Scenario: Account reaches password failure limit
- **WHEN** a sixth password sign-in attempt is made within 15 minutes of five failed attempts for the account
- **THEN** the system refuses the attempt and tells the person to wait 15 minutes before trying again

### Requirement: Protect private pages and actions
The system SHALL refuse unauthenticated access to every page and action that requires an account and preserve the requested destination for use after successful sign-in.

#### Scenario: Visitor opens a protected page
- **WHEN** a signed-out visitor requests a protected page or action
- **THEN** the system denies access and sends the visitor to sign-in

#### Scenario: Sign-in returns to requested page
- **WHEN** a visitor completes all required sign-in steps after requesting a protected page
- **THEN** the system opens that requested page

### Requirement: Expire sessions and sign out
The system SHALL end a session after 30 minutes without activity or eight hours after it began, whichever occurs first, and SHALL make signed-out private content unavailable.

#### Scenario: Idle session expires
- **WHEN** a person attempts an action after 30 minutes without activity
- **THEN** the system ends the session, requires sign-in, and explains that the session expired due to inactivity

#### Scenario: Maximum session duration expires
- **WHEN** a person attempts an action more than eight hours after sign-in, even if active
- **THEN** the system ends the session, requires sign-in, and explains that the session reached its maximum duration

#### Scenario: Person signs out
- **WHEN** a signed-in person selects sign out from any page
- **THEN** the system immediately ends the session, navigates to sign-in, and does not reveal private content through browser back navigation

### Requirement: Enroll authenticator-app verification
The system SHALL let users enroll authenticator-app TOTP, and SHALL activate two-step verification only after the user confirms setup with a valid six-digit code.

#### Scenario: Enroll using a QR code
- **WHEN** a user starts setup and scans the displayed QR code in a compatible authenticator app
- **THEN** the system accepts a valid current six-digit code before activating two-step verification

#### Scenario: Enroll using a text key
- **WHEN** a user cannot scan the QR code
- **THEN** the system provides the equivalent text key for entry into an authenticator app

#### Scenario: Abandon unconfirmed setup
- **WHEN** a user leaves setup without confirming a valid code
- **THEN** two-step verification remains inactive for that account

### Requirement: Require a second factor when enabled
The system SHALL require a valid six-digit authenticator code after the password for every account with two-step verification enabled, and SHALL not grant private access on password verification alone.

#### Scenario: Complete two-step sign-in
- **WHEN** a user with two-step verification enabled submits a valid password and a valid current authenticator code
- **THEN** the system signs the user in

#### Scenario: Reject invalid or replayed authenticator code
- **WHEN** a user submits an invalid code or a code already accepted for sign-in
- **THEN** the system refuses the second step and grants no private access

#### Scenario: Second-factor step expires
- **WHEN** the person does not complete the second-factor step within five minutes
- **THEN** the system cancels the pending sign-in and requires the person to start again with their password

#### Scenario: Repeated second-factor failures
- **WHEN** a person submits five consecutive incorrect second-factor codes
- **THEN** the system cancels the pending sign-in and requires a new password step, with repeated failures subject to the account pause requirement

### Requirement: Provide single-use backup codes
The system SHALL show ten one-time backup codes after successful enrollment, allow each code to substitute for one authenticator code once, and allow users to replace the set.

#### Scenario: View backup codes after enrollment
- **WHEN** a user confirms authenticator setup successfully
- **THEN** the system displays ten backup codes once and asks the user to confirm they have saved them

#### Scenario: Use a backup code
- **WHEN** a user submits an unused backup code at the second-factor step
- **THEN** the system signs them in and permanently marks that code as used

#### Scenario: Reuse a backup code
- **WHEN** a user submits a previously used backup code
- **THEN** the system refuses it and grants no access

#### Scenario: Regenerate backup codes
- **WHEN** a user requests a fresh backup-code set
- **THEN** the system invalidates all prior backup codes and displays the replacement codes once

### Requirement: Enforce administrator two-step verification
The system SHALL require two-step verification for administrators and SHALL prevent an administrator who has not enrolled from accessing administrator features until setup is complete.

#### Scenario: Administrator signs in without enrollment
- **WHEN** an administrator signs in with a correct password but has not enrolled two-step verification
- **THEN** the system directs them to setup and blocks administrator features until enrollment is confirmed

#### Scenario: Administrator tries to disable verification
- **WHEN** an administrator attempts to turn off two-step verification
- **THEN** the system refuses the request

### Requirement: Manage user two-step settings
The system SHALL let a non-administrator user turn two-step verification off only after they re-enter their password and a current authenticator code, and SHALL show backup-code availability.

#### Scenario: User disables two-step verification
- **WHEN** a user submits their correct password and current authenticator code to turn verification off
- **THEN** the system disables two-step verification for that user

#### Scenario: User sees backup-code status
- **WHEN** a user opens their security settings while two-step verification is enabled
- **THEN** the system shows the number of unused backup codes and warns when two or fewer remain

### Requirement: Administrator-assisted verification reset
The system SHALL allow an authenticated administrator who has completed two-step verification to reset another account's verification setup by account email, without requiring PRD-004.

#### Scenario: Administrator resets another account
- **WHEN** an enrolled administrator resets another account's two-step verification
- **THEN** the system invalidates its old authenticator setup, backup codes, pending challenges, and active sessions, and records the reset without secrets

#### Scenario: Reset account signs in again
- **WHEN** a reset account next submits valid credentials
- **THEN** it must enroll two-step verification again before accessing protected features

#### Scenario: Refuse unauthorised reset
- **WHEN** a standard user, an administrator without completed two-step verification, or an administrator targeting their own account requests a reset
- **THEN** the system refuses the request without changing the target account

### Requirement: Protect authentication secrets and record security events
The system SHALL protect stored authenticator secrets and backup codes so a copy of stored data cannot be used to sign in, and SHALL record required security events without recording passwords or verification codes.

#### Scenario: Record authentication security events
- **WHEN** a sign-in succeeds or fails, an account is paused, two-step verification is enabled or disabled, a backup code is used or regenerated, or a user signs out
- **THEN** the system records the event for the security log without including passwords, TOTP codes, or backup-code values