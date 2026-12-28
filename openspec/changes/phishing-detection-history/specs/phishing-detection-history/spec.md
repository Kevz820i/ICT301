# Spec Delta

## Purpose

The phishing detection history lets signed-in users review their own metadata-only past checks without retaining private email bodies or full submitted URLs. It provides combined search and filters, safe result details, and consistent owner privacy.

## ADDED Requirements

### Requirement: Owner-scoped paginated history
The system SHALL require an active signed-in session and SHALL return only that user's detection records, 20 per page, newest first.

#### Scenario: User opens history
- **WHEN** an active signed-in user requests the first history page
- **THEN** the system returns at most 20 owned records ordered by newest creation time

#### Scenario: New user opens history
- **WHEN** a signed-in user with no detection records opens My History
- **THEN** the system returns an empty result set and the UI shows "You haven't checked anything yet"

#### Scenario: Administrator opens history
- **WHEN** an administrator opens My History
- **THEN** the system returns only the administrator's own checks

### Requirement: Combined history search and filters
The system SHALL allow query search over bounded subject/sender/address previews and SHALL combine it with input type, risk level, and date-range filters.

#### Scenario: User filters high-risk recent checks
- **WHEN** a signed-in user combines high-risk and last-30-days filters
- **THEN** only owned records matching both filters appear

#### Scenario: User searches subject or sender metadata
- **WHEN** a signed-in user searches a subject or sender/address preview
- **THEN** only matching owned records appear

#### Scenario: Filters have no matches
- **WHEN** search or filters match no owned records
- **THEN** the UI shows "No checks match these filters"

#### Scenario: Invalid date range is submitted
- **WHEN** a date range has an end before its start
- **THEN** the system rejects the request with clear validation feedback

#### Scenario: Sydney whole-day dates are used
- **WHEN** filters include `from` or `to`
- **THEN** dates represent whole Australia/Sydney calendar days and `to` includes the full end day

#### Scenario: Invalid filter values are submitted
- **WHEN** type, risk, or date values are outside the accepted formats or enums
- **THEN** the system returns 422

#### Scenario: Page is past the end
- **WHEN** a signed-in user requests a page beyond the available result count
- **THEN** the system returns an empty item list and preserves the correct total and total-pages values

### Requirement: Owner-safe history detail
The system SHALL return full saved result metadata to the owner and SHALL return the same not-found response for missing and foreign-owned IDs.

#### Scenario: Owner opens a result
- **WHEN** the owner requests a saved detection result ID
- **THEN** the system returns warning signs, explanation/findings, advice, sources, and AI-completion status

#### Scenario: User requests another user's result
- **WHEN** a signed-in user requests a result ID owned by someone else
- **THEN** the system returns 404

#### Scenario: User requests unknown result
- **WHEN** a signed-in user requests an unknown result ID
- **THEN** the system returns the same 404 response as for a foreign-owned ID

### Requirement: Metadata-only privacy
The system SHALL never list or return submitted email body text or full submitted URLs and SHALL keep all list addresses and links inert.

#### Scenario: History list is inspected
- **WHEN** the system returns history rows
- **THEN** only bounded preview, type, date, risk, warning signs, and source metadata are present

#### Scenario: Address or link is displayed
- **WHEN** history UI renders sender, address, or URL preview text
- **THEN** it renders as plain text and does not create a clickable link

### Requirement: AI completion status
The system SHALL return whether saved AI analysis completed and SHALL default unresolved or rule-only checks to an explicit false status.

#### Scenario: Rule-only result is opened
- **WHEN** a saved result has no completed AI analysis
- **THEN** the detail shows AI analysis as not completed

#### Scenario: Older row has no preview or findings
- **WHEN** a result predates the history metadata fields
- **THEN** list preview is "(no preview)" and detail shows "No findings are available"

### Requirement: History URL and pagination UX
The system SHALL keep active search, type, risk, date, and page values in the URL and SHALL provide clear filters and two empty states.

#### Scenario: User changes pages or filters
- **WHEN** a user paginates or changes filters
- **THEN** the URL reflects the active state and paging remains usable

#### Scenario: User clears filters
- **WHEN** the user selects one-click Clear filters
- **THEN** search, type, risk, and date filters are removed

### Requirement: History performance
The system SHALL use only `(user_id, created_at)`, `(user_id, risk_level, created_at)`, and `(user_id, input_type, created_at)` indexes to load at least 1,000 owned scan records within 2 seconds in normal local use.

#### Scenario: Large owner history is listed
- **WHEN** an owner with 1,000 or more records loads a page
- **THEN** the system returns the first 20 newest records through indexed queries
