# Spec Delta

## Purpose

The Cybersecurity Learning Centre gives signed-in users a safe, filterable library of plain-English lessons and gives administrators a controlled workflow for authoring and publishing those lessons. It also records which published lessons a user has read while keeping drafts hidden and the lesson body free of executable browser content.

## ADDED Requirements

### Requirement: Signed-in users may browse published lessons
The system SHALL require an active signed-in session and SHALL list only published lessons, optionally filtered by category.

#### Scenario: Signed-in user browses all published lessons
- **WHEN** an active signed-in user requests the lesson directory
- **THEN** the system returns published lessons with title, category, summary, reading time, updated date, and read status

#### Scenario: User filters by category
- **WHEN** an active signed-in user requests published lessons for a category
- **THEN** the system returns only published lessons in that category

#### Scenario: Visitor requests the directory
- **WHEN** an unauthenticated visitor requests the lesson directory
- **THEN** the system refuses the request

### Requirement: Signed-in users may read published lessons
The system SHALL return a published lesson only to an active signed-in user and SHALL never return a draft lesson to a standard user.

#### Scenario: User reads a published lesson
- **WHEN** an active signed-in user requests an existing published lesson
- **THEN** the system returns its safe body, descriptive metadata, reading time, and updated date

#### Scenario: User requests a draft
- **WHEN** a standard user requests a draft lesson
- **THEN** the system refuses the request

### Requirement: Lesson read state is tracked per user
The system SHALL allow an active signed-in user to mark a published lesson as read and SHALL preserve one read record per user and lesson.

#### Scenario: User marks a lesson read
- **WHEN** a signed-in user marks a published lesson as read
- **THEN** the lesson directory shows that lesson as read for that user

#### Scenario: User marks the same lesson read twice
- **WHEN** the same signed-in user marks the same published lesson read more than once
- **THEN** the system keeps one read record and returns success

### Requirement: Lesson content is sanitised on the server
The system SHALL remove scripts, event handlers, unsafe URLs, and unsupported active content from lesson bodies before storing or returning them.

#### Scenario: Unsafe lesson content is submitted
- **WHEN** an administrator submits lesson body content containing executable or unsupported markup
- **THEN** the system stores and returns only the sanitised safe content

#### Scenario: Lesson image lacks alternative text
- **WHEN** an administrator submits an image element without useful alternative text
- **THEN** the system rejects or removes the unsafe image entry

### Requirement: Reading time is estimated from word count
The system SHALL estimate reading time from the sanitised lesson body at approximately 200 words per minute and SHALL use a minimum of one minute.

#### Scenario: Short lesson is saved
- **WHEN** an administrator creates or edits a lesson
- **THEN** the system stores and returns a reading-time estimate calculated from its sanitised word count

### Requirement: Administrators may manage categories and lessons
The system SHALL allow only active authenticated administrators to create and edit lesson categories and lessons, preview drafts, publish lessons, and unpublish lessons.

#### Scenario: Standard user attempts lesson management
- **WHEN** a signed-in standard user requests a lesson management action
- **THEN** the system refuses the request

#### Scenario: Administrator previews a draft
- **WHEN** an administrator requests preview for a draft lesson
- **THEN** the system returns the draft with its sanitised body

#### Scenario: Administrator publishes and unpublishes
- **WHEN** an administrator publishes a draft or unpublishes a published lesson
- **THEN** the lesson status changes immediately and standard-user visibility follows the status

### Requirement: Categories have local management
The system SHALL allow administrators to create, edit, and remove categories only when removal will not leave lessons without a category.

#### Scenario: Administrator creates a category
- **WHEN** an administrator supplies a non-empty unique category name
- **THEN** the system creates the category

#### Scenario: Administrator removes an unused category
- **WHEN** an administrator removes a category with no assigned lessons
- **THEN** the category is removed

### Requirement: Related lessons are resolved by tag
The system SHALL provide a signed-in helper endpoint that returns published lessons whose stable tags match a requested tag.

#### Scenario: Related tag matches published lessons
- **WHEN** a signed-in user requests `/lessons/related?tag=<tag>`
- **THEN** the system returns matching published lessons only

#### Scenario: No tag matches
- **WHEN** a requested tag has no matching published lesson
- **THEN** the system returns an empty lesson list

### Requirement: Starter lessons are available locally
The system SHALL provide a local seed operation that adds or updates five starter lessons covering fake web addresses, fake invoices, password managers, two-step verification, and QR code scams.

#### Scenario: Seed script runs for an empty library
- **WHEN** the local seed operation runs
- **THEN** it creates five readable starter lessons in plain English

#### Scenario: Seed script runs again
- **WHEN** the local seed operation runs after the starter lessons exist
- **THEN** it does not create duplicate lessons
