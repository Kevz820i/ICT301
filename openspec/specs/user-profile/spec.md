# user-profile Specification

## Purpose

Lets signed-in users view and update only their own profile and password, while showing security status and preserving secure session behavior.

## Requirements

### Requirement: View own profile details
The system SHALL show the signed-in person their own name, email, role, account-created date, and last-sign-in time without showing another person's profile.

#### Scenario: Signed-in user opens profile
- **WHEN** a signed-in user opens My profile
- **THEN** the page shows that user's name, email, role, account-created date, and last-sign-in time

#### Scenario: Signed-out visitor opens profile
- **WHEN** a signed-out visitor requests My profile
- **THEN** the system refuses access and sends the visitor to sign in

### Requirement: Enforce profile ownership
The system SHALL return 403 when a request identifies or attempts to edit a profile owned by another person, and SHALL record the refused attempt.

#### Scenario: User edits another profile link
- **WHEN** a signed-in user changes a profile URL or request identifier to another user's ID
- **THEN** the system returns 403 and does not reveal or change the other user's data

#### Scenario: User accesses their own profile
- **WHEN** a signed-in user requests their own profile ID
- **THEN** the system returns only that user's profile data

### Requirement: Update name and email
The system SHALL allow a user to update a valid name and unique valid email while keeping role and account status unchanged.

#### Scenario: Valid name is saved
- **WHEN** a user submits a name between 2 and 100 characters
- **THEN** the profile updates and the page shows a success message

#### Scenario: Duplicate or invalid email is submitted
- **WHEN** a user submits an invalid email or an email already used by another account
- **THEN** the change is refused with a clear field error that does not reveal another account

#### Scenario: User attempts to change role or status
- **WHEN** a user submits role or account-status changes
- **THEN** the request is refused and the values remain unchanged

### Requirement: Change password securely
The system SHALL require the current password and a new password that meets registration strength rules and differs from the current password.

#### Scenario: Wrong current password
- **WHEN** a user submits an incorrect current password
- **THEN** the password is unchanged and a clear error is shown

#### Scenario: New password is weak or matches the current password
- **WHEN** a user submits a password shorter than 12 characters, matching the email, found in the common-password list, or unchanged
- **THEN** the password is unchanged and the relevant strength or difference error is shown

#### Scenario: Valid password change succeeds
- **WHEN** a user provides the correct current password and a valid different password
- **THEN** the password is bcrypt-hashed and saved, the current session continues, and all other active sessions end

### Requirement: Show security settings status
The system SHALL display two-step verification status and remaining backup-code count, with links to the existing PRD-002 security actions.

#### Scenario: Security status is shown
- **WHEN** a user opens the security section
- **THEN** the page shows whether two-step verification is on and how many backup codes remain

### Requirement: Provide clear profile feedback
The system SHALL show clear success or error feedback and warn about unsaved changes before leaving the profile page.

#### Scenario: Profile change succeeds or fails
- **WHEN** a profile or password save returns success or validation failure
- **THEN** the page shows a visible success or actionable error message

#### Scenario: User leaves with unsaved changes
- **WHEN** a user attempts to leave while profile or password fields contain unsaved changes
- **THEN** the page asks the user to confirm before discarding them

### Requirement: Separate password-change experience
The system SHALL provide a separate Change Password form with live strength feedback and clear success or validation messages.

#### Scenario: Password requirements are shown
- **WHEN** a user types in the new-password field
- **THEN** the page shows length, uppercase, lowercase, number, and symbol requirements

#### Scenario: Password mismatch or success is reported
- **WHEN** confirmation differs or password change succeeds
- **THEN** the UI reports mismatch validation or a password-changed success status
