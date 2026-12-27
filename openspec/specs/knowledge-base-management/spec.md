# knowledge-base-management Specification

## Purpose

The knowledge base lets authorized administrators curate public cybersecurity references and make trusted passages available to downstream AI analysis. It provides an auditable document lifecycle while keeping local development and testing independent of paid AWS services.

## Requirements

### Requirement: Administrator-only knowledge library
The system SHALL allow knowledge-library operations only to authenticated, active administrators and SHALL refuse access to visitors and standard users.

#### Scenario: Standard user requests the library
- **WHEN** a signed-in standard user requests knowledge-library data or an action
- **THEN** the system refuses the request and does not expose document data

#### Scenario: Visitor requests the library
- **WHEN** an unauthenticated visitor requests knowledge-library data or an action
- **THEN** the system refuses the request

### Requirement: Public guidance admission
An administrator SHALL attest that each submitted document is public cybersecurity guidance and provide a non-empty title and publisher; the system SHALL reject submissions that do not meet these conditions.

#### Scenario: Upload lacks public-guidance attestation
- **WHEN** an administrator submits a document without confirming it is public cybersecurity guidance
- **THEN** the system rejects it before storing document metadata or content

#### Scenario: Upload lacks required descriptive metadata
- **WHEN** an administrator submits a document with a missing or blank title or publisher
- **THEN** the system rejects it before storing document metadata or content

### Requirement: Validate documents before storage
The system SHALL accept only non-empty PDF, DOCX, TXT, or HTML documents no larger than 10 MB and SHALL reject unsupported, oversized, empty, or duplicate documents before storing their metadata or content.

#### Scenario: Valid document is accepted
- **WHEN** an administrator submits an attested public cybersecurity document in a supported format within the size limit with required metadata
- **THEN** the system accepts it and creates its document record with status `WAITING`

#### Scenario: Invalid or duplicate document is rejected
- **WHEN** an administrator submits an unsupported, empty, oversized, or duplicate document
- **THEN** the system returns clear validation feedback and stores neither a document record nor document content

### Requirement: Knowledge library status and metadata
The system SHALL show administrators each document's title, publisher, uploader, file size, status, and upload date.

#### Scenario: Administrator lists documents
- **WHEN** an administrator opens the knowledge library
- **THEN** each listed document shows its required descriptive metadata and current processing status

### Requirement: Deliberate processing and retry
The system SHALL leave an accepted document in `WAITING` until an administrator requests processing, then report `PROCESSING` followed by `READY` or `FAILED` with clear failure details; administrators SHALL be able to retry a failed document.

#### Scenario: Processing succeeds
- **WHEN** an administrator requests processing for a waiting document and the knowledge-base service completes successfully
- **THEN** the document progresses through `PROCESSING` to `READY` and becomes available for trusted-guidance retrieval

#### Scenario: Processing fails and is retried
- **WHEN** processing fails for a document and an administrator retries it
- **THEN** the system reports `FAILED` with clear failure details, accepts the retry, and starts a new processing attempt

### Requirement: Confirmed document removal
The system SHALL require confirmation before removal and, after confirmed removal, SHALL remove the document from the active library and trusted-guidance retrieval.

#### Scenario: Administrator confirms removal
- **WHEN** an administrator confirms removal of a document
- **THEN** the system removes its stored content and makes it unavailable to downstream retrieval

#### Scenario: Administrator cancels removal
- **WHEN** an administrator cancels a removal confirmation
- **THEN** the document remains in the library and available according to its status

### Requirement: Audit knowledge-library actions
The system SHALL record each upload submission and processing, retry, or removal request, including rejected or failed attempts, in the security audit history with the actor when available, action, outcome, and safe document metadata, without recording document content or file bytes.

#### Scenario: Knowledge-library action is attempted
- **WHEN** an upload, processing/retry, or removal action succeeds or fails
- **THEN** the audit history records the actor, action, outcome, and applicable document metadata, but not document content

### Requirement: Local development without AWS
The system SHALL support exercising document management and processing with a local fake that does not require AWS credentials, contact AWS, or incur AWS charges.

#### Scenario: Local fake processes a document
- **WHEN** development or automated tests use the local fake for upload, processing, retry, or removal
- **THEN** the lifecycle can be exercised without AWS credentials, network access to AWS, or paid AWS services
