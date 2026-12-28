# Spec Delta

## Purpose

The personal cybersecurity dashboard gives each signed-in user a private overview of their checks, recent risk trend, learning activity, and predictable next action. It extends the existing dashboard and reads only existing application data.

## ADDED Requirements

### Requirement: Owner-only dashboard summary
The system SHALL require an authenticated user and SHALL return only that user's detection, lesson, quiz, and 2FA dashboard data.

#### Scenario: Signed-in user opens dashboard
- **WHEN** an active signed-in user requests the dashboard
- **THEN** the system returns that user's total checks, High-risk count, current Sydney calendar-month count, recent checks, training, and suggested next step

#### Scenario: Two users open dashboards
- **WHEN** two users open their dashboards
- **THEN** neither response includes the other's checks, lesson reads, quiz attempts, or personal metrics

#### Scenario: Administrator opens dashboard
- **WHEN** an authenticated administrator requests the dashboard
- **THEN** the system returns the administrator's own personal numbers, not platform-wide data

### Requirement: Sydney monthly risk trend
The system SHALL group risk counts into each of the current and previous two Australia/Sydney calendar months and SHALL include zero-count months.

#### Scenario: Month has no checks
- **WHEN** one of the last three Sydney calendar months has no checks
- **THEN** the dashboard includes that month with `"Low risk"`, `"Medium risk"`, and `"High risk"` counts of zero

The result SHALL use the exact keys stored by detection: `"Low risk"`, `"Medium risk"`, and `"High risk"`.

#### Scenario: Sydney month boundary is crossed
- **WHEN** a check timestamp falls outside Sydney midnight boundaries for a calendar month
- **THEN** it is counted in the Sydney month containing that timestamp

### Requirement: Private recent-check list
The system SHALL return the five newest owned checks with date, input type, bounded preview, and risk level, and SHALL never return an email body or full submitted URL.

#### Scenario: Recent checks are returned
- **WHEN** a user with checks opens the dashboard
- **THEN** the system returns at most five newest owned checks with bounded preview metadata

#### Scenario: Recent URL preview is displayed
- **WHEN** a recent URL check is returned
- **THEN** the preview contains domain/path metadata only and no query or fragment

### Requirement: Training metrics
The system SHALL display a lesson-read count and average quiz score when activity exists. The average SHALL use the user's best attempt for each quiz, and no training tile SHALL be shown without corresponding activity.

#### Scenario: User has read lessons
- **WHEN** a user has lesson-read rows
- **THEN** the dashboard includes the lesson-read count

#### Scenario: User has quiz attempts
- **WHEN** a user has one or more quiz attempts
- **THEN** the dashboard includes the percentage average of that user's best attempt for each attempted quiz

#### Scenario: User has no training activity
- **WHEN** a user has no lesson reads and no quiz attempts
- **THEN** the dashboard omits or nulls training fields and the UI hides training tiles

#### Scenario: Lessons exist without quizzes
- **WHEN** a user has lesson reads but no quiz attempts
- **THEN** `lessons_read` is populated and `average_quiz_score` is null

### Requirement: Ordered suggested next step
The system SHALL choose one deterministic suggested next step in the following order: 2FA off, unread published lesson matching a recent High-risk warning sign, lesson category without a quiz attempt, otherwise check an email.

#### Scenario: 2FA is off
- **WHEN** the user has no completed 2FA setup
- **THEN** the dashboard suggests turning on two-step verification before lower-priority suggestions

#### Scenario: Recent High-risk warning matches a lesson
- **WHEN** 2FA is on and a `High risk` check from the last 30 Sydney days contains a real warning-sign code that matches an unread published lesson tag
- **THEN** the dashboard suggests that lesson

#### Scenario: A category has no quiz attempt
- **WHEN** 2FA is on and no matching unread lesson is found
- **THEN** the dashboard chooses the first category by name that has published quizzes and no attempt on any quiz in that category, then suggests the lowest-id published quiz

#### Scenario: No higher-priority suggestion exists
- **WHEN** none of the preceding rules produces a suggestion
- **THEN** the dashboard suggests checking an email

### Requirement: New-user state
The system SHALL mark is_new_user true only when the user has no checks, no lesson reads, and no quiz attempts.

#### Scenario: Brand-new user opens dashboard
- **WHEN** no personal checks, lesson reads, or quiz attempts exist
- **THEN** the UI shows a friendly welcome with email, lesson, and 2FA actions

### Requirement: Accessible dashboard display
The dashboard SHALL include summary tiles, a plain HTML/CSS or SVG chart, a screen-reader text table, recent-check links to history detail, and the suggested-next-step card.

#### Scenario: Risk chart is displayed
- **WHEN** the dashboard loads risk-by-month data
- **THEN** it provides visual bars plus a text table with the same month/risk counts

#### Scenario: Recent check is selected
- **WHEN** a user selects a recent check
- **THEN** it links to `/history/{id}` without displaying the original email body or full URL

### Requirement: Dashboard query performance
The system SHALL use aggregate/limited owner queries rather than one query per row and SHALL load under 2 seconds in normal local use with 1,000 checks.

#### Scenario: 1,000 checks exist
- **WHEN** a user with 1,000 checks requests the dashboard
- **THEN** totals, month aggregates, recent rows, and training summaries return from a few efficient queries
