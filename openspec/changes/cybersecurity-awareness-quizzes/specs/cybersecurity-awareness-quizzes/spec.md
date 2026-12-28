# Spec Delta

## Purpose

The Cybersecurity Awareness Quiz capability lets signed-in users test knowledge with published topic quizzes and review constructive explanations while allowing administrators to author and publish validated quizzes. It preserves private attempt history and freezes quiz content in each submitted attempt.

## ADDED Requirements

### Requirement: Published quiz directory
The system SHALL require an active signed-in session and SHALL list only published quizzes with category, question count, latest score, and best score for the current user.

#### Scenario: Signed-in user lists quizzes
- **WHEN** an active signed-in user requests the quiz directory
- **THEN** the system returns published quizzes with category, question count, latest score, and that user's best score

#### Scenario: Visitor requests the quiz directory
- **WHEN** a visitor requests the quiz directory
- **THEN** the system refuses the request

### Requirement: Quiz execution hides answer keys
The system SHALL return published quiz questions and options without correct-answer flags, explanations, or the correct option in a quiz start/get payload.

#### Scenario: User starts a published quiz
- **WHEN** an active signed-in user starts or gets a published quiz
- **THEN** the response contains questions and options but not correct answers or explanations

#### Scenario: User requests an unpublished quiz
- **WHEN** a standard user requests an unpublished quiz
- **THEN** the system refuses the request

### Requirement: Server-side submission scoring
The system SHALL score a complete submitted quiz on the server and SHALL save the attempt, score, total, submitted date, and per-question answer results.

#### Scenario: Submitted answers are complete
- **WHEN** a signed-in user submits one option for every quiz question
- **THEN** the system calculates the score server-side and returns each answer's right/wrong status, correct option, and explanation

#### Scenario: Submitted answers are incomplete
- **WHEN** a signed-in user submits missing or unknown question or option identifiers
- **THEN** the system rejects the submission and does not record a partial attempt

### Requirement: Retakes and private attempt history
The system SHALL allow unlimited retakes and SHALL return only the active user's own attempt history.

#### Scenario: User retakes a quiz
- **WHEN** a signed-in user submits a second attempt for the same quiz
- **THEN** the system records another attempt and updates latest and best scores

#### Scenario: Quiz scores are compared by percentage
- **WHEN** the quiz directory displays latest and best scores
- **THEN** each is compared by score divided by total and formatted with score, total, and percentage text

#### Scenario: User lists attempts
- **WHEN** a signed-in user requests quiz attempt history
- **THEN** the system returns only that user's attempts

#### Scenario: User refreshes a completed quiz result
- **WHEN** the owner of a submitted attempt requests `GET /quizzes/attempts/{attempt_id}`
- **THEN** the system returns that attempt's snapshot review

#### Scenario: Another user requests the attempt
- **WHEN** a signed-in user requests another user's attempt by attempt ID
- **THEN** the system refuses the request

### Requirement: Attempt snapshots preserve historical content
The system SHALL preserve submitted question text, options, correct answer, explanation, and optional lesson link in attempt-answer snapshots so editing a published quiz does not alter saved attempts.

#### Scenario: Published quiz is edited after an attempt
- **WHEN** an administrator edits or replaces quiz content after a user has submitted an attempt
- **THEN** prior results and reviews remain unchanged and retain the original answer content

#### Scenario: Question or option is deleted after an attempt
- **WHEN** a question or chosen option is deleted after a saved attempt
- **THEN** the attempt remains readable and the snapshot review still shows the original question and option text

### Requirement: Administrator quiz management
The system SHALL allow only active authenticated administrators to create, edit, preview, publish, and unpublish quizzes.

#### Scenario: Standard user requests quiz management
- **WHEN** a signed-in standard user requests a quiz management action
- **THEN** the system refuses the request

#### Scenario: Administrator publishes a valid quiz
- **WHEN** an administrator publishes a draft quiz with 5 to 10 questions that satisfy all question rules
- **THEN** the quiz becomes available to signed-in users

#### Scenario: Administrator lists drafts
- **WHEN** an authenticated administrator requests the admin quiz list
- **THEN** drafts and published quizzes are both included

#### Scenario: Administrator previews a draft
- **WHEN** an administrator previews a draft quiz
- **THEN** the preview uses the same concealed question/option payload as a user will receive after publication

### Requirement: Quiz publication validation
The system SHALL permit publication only when the quiz has 5 to 10 questions, every question has an explanation, every multiple-choice question has at least two options and exactly one correct option, and every true/false question has exactly two options and exactly one correct option.

#### Scenario: Quiz fails publication validation
- **WHEN** an administrator publishes a quiz that lacks the required question count or has an invalid question structure
- **THEN** the system refuses publication and leaves the quiz unpublished

#### Scenario: Question count boundaries are enforced
- **WHEN** an administrator attempts to publish a quiz with 4 or 11 questions
- **THEN** publication is refused

#### Scenario: Valid question count boundaries are accepted
- **WHEN** an administrator publishes a quiz with 5 or 10 questions that otherwise satisfy validation
- **THEN** publication is allowed

#### Scenario: Multiple choice option count is invalid
- **WHEN** a multiple-choice question has fewer than 2 options or has 0 or 2 correct options
- **THEN** the question prevents quiz publication

#### Scenario: True/false option count is invalid
- **WHEN** a true/false question does not have exactly 2 options or does not have exactly 1 correct option
- **THEN** the question prevents quiz publication

### Requirement: Accessible constructive quiz experience
The system SHALL present one question at a time with clear progress, keyboard-operable controls, screen-reader labels, and encouraging non-shaming result feedback.

#### Scenario: User completes a quiz
- **WHEN** a signed-in user reaches the results screen
- **THEN** the system shows the score, right/wrong review, explanations, and lesson links in an encouraging presentation

### Requirement: Starter quiz data
The system SHALL provide a local idempotent seed that creates two published five-question quizzes linked to existing Learning Centre categories.

#### Scenario: Seed runs repeatedly
- **WHEN** the local seed script runs before or after the starter quizzes exist
- **THEN** it creates the two starter quizzes once and does not duplicate them
