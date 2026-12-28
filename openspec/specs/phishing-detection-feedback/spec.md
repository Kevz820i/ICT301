# phishing-detection-feedback Specification

## Purpose

The phishing detection feedback capability lets result owners report inaccuracies, add follow-up text while a report is open, and read resolution outcomes. It does not alter the original scan or expose feedback across users.

## Requirements

### Requirement: Owner-only feedback submission
The system SHALL require an active signed-in session and SHALL allow feedback only for a detection result owned by the same user.

#### Scenario: Owner reports a result
- **WHEN** an owner submits a required structured reason and optional comment
- **THEN** the system creates a `SUBMITTED` report for that result

#### Scenario: Another user reports a result
- **WHEN** a signed-in user submits feedback for another user's result
- **THEN** the system returns the same 404 as for an unknown result

### Requirement: One open report per result
The system SHALL allow at most one open report per result while its status is `SUBMITTED` or `IN_REVIEW`.

#### Scenario: User submits a duplicate open report
- **WHEN** an owner attempts to open another report on a result that already has an open report
- **THEN** the system returns 409 and includes the existing report ID

#### Scenario: Old report is resolved
- **WHEN** an existing report is resolved and a user submits a new report for the result
- **THEN** the system accepts a new report

### Requirement: Comment validation and lifecycle
The system SHALL accept plain-text comments of at most 500 characters while a feedback report remains open and SHALL refuse comments after resolution.

#### Scenario: Comment is added to open report
- **WHEN** an owner adds a comment to a `SUBMITTED` or `IN_REVIEW` report
- **THEN** the comment is stored and returned in text-only form

#### Scenario: Comment exceeds limit
- **WHEN** a comment contains more than 500 characters
- **THEN** the system rejects it

#### Scenario: Comment is added after resolution
- **WHEN** an owner attempts to add a comment to a `RESOLVED` report
- **THEN** the system refuses the addition

### Requirement: Owner-only feedback views
The system SHALL list and display only the signed-in user's reports and SHALL hide another user's report detail.

#### Scenario: User lists feedback
- **WHEN** a signed-in user requests My Feedback
- **THEN** the system returns only that user's reports newest first

#### Scenario: User requests another user's report
- **WHEN** a signed-in user requests another user's feedback ID
- **THEN** the system returns 404

### Requirement: Resolved feedback outcome
A resolved report SHALL expose its outcome and administrator note, if present.

#### Scenario: Report is resolved
- **WHEN** an administrator or reusable status service resolves a report with an outcome and note
- **THEN** the owner can see status `RESOLVED`, outcome, admin note, and resolution timestamp

### Requirement: History open-report indicator
The history detail response SHALL indicate whether the result has an open feedback report and SHALL include its ID.

#### Scenario: Open report exists
- **WHEN** an owner opens a result detail that has a `SUBMITTED` or `IN_REVIEW` report
- **THEN** the response identifies the open report and its ID

#### Scenario: No open report exists
- **WHEN** an owner opens a result detail with no open report
- **THEN** the response indicates no open report

### Requirement: Plain-text feedback UI
The system SHALL show a reason form and optional comment with live 500-character guidance on the history detail, SHALL display an already-reported state with an open-report link and comment box, and SHALL add My Feedback to signed-in navigation.

#### Scenario: User opens report form
- **WHEN** an owner opens a result without an open report
- **THEN** the UI provides structured reasons and an optional comment counter

#### Scenario: Result is already reported
- **WHEN** an owner opens a result with an open report
- **THEN** the UI shows "You already reported this", a link to the report, and comment form
