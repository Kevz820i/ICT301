# url-domain-sender-detection Specification

## Purpose

Lets signed-in users inspect suspicious URLs, domains, and sender details without visiting destinations or retaining the submitted values. Results use consistent warning-sign names and remain plain text.

## Requirements

### Requirement: Submit an authenticated URL, domain, or sender check
The system SHALL accept a signed-in user's selected check type (URL, domain, or sender) and its corresponding value fields, with no more than 2,000 submitted characters in total.

#### Scenario: URL or domain submitted
- **WHEN** a signed-in user submits a full URL or bare domain as the selected check type
- **THEN** the system validates and analyzes the value locally

#### Scenario: Sender details submitted
- **WHEN** a signed-in user submits a sender address with an optional display name and reply-to address
- **THEN** the system validates and analyzes the sender details locally

#### Scenario: Visitor attempts a check
- **WHEN** a signed-out visitor submits a URL, domain, or sender check
- **THEN** the system refuses access and directs the visitor to sign in

### Requirement: Reject invalid or oversized checks without recording them
The system SHALL reject malformed values, plain sentences, phone numbers, and requests exceeding 2,000 characters without saving a scan record or invoking AI.

#### Scenario: Input is not a supported URL, domain, or sender
- **WHEN** a signed-in user submits a sentence, phone number, or malformed value
- **THEN** the system returns a clear validation error and saves no result

#### Scenario: Input exceeds the size limit
- **WHEN** a signed-in user submits more than 2,000 characters across the request
- **THEN** the system rejects the request and saves no result

### Requirement: Treat submitted values as inert text
The system SHALL remove active content before validation or scanning and SHALL NOT open, fetch, follow, or resolve any submitted destination.

#### Scenario: Active content is submitted
- **WHEN** a submitted value contains active markup or script content
- **THEN** active content is removed before validation and no submitted code executes

#### Scenario: URL or domain is analyzed
- **WHEN** a scan contains a URL or domain
- **THEN** the system analyzes its text locally without making an HTTP request, following a redirect, or performing a DNS lookup

### Requirement: Identify URL and domain warning signs
The system SHALL check supported URLs and domains for configured warning signs and return only stable warning-sign names from the Indicator Catalogue.

#### Scenario: A suspicious URL or domain feature is found
- **WHEN** a value matches a configured URL or domain rule
- **THEN** the result includes the applicable catalogue names, such as `LOOKALIKE_DOMAIN`, `BRAND_IMPERSONATION`, `DISGUISED_LINK`, `SHORTENED_URL`, `RAW_IP_ADDRESS`, `HIGH_RISK_DOMAIN_SUFFIX`, `EXCESSIVE_SUBDOMAINS`, `URL_AT_OBFUSCATION`, or `MISSING_HTTPS`

#### Scenario: A shortened URL is found
- **WHEN** a submitted URL uses a configured shortening domain
- **THEN** the result includes `SHORTENED_URL` without expanding or visiting the URL

### Requirement: Identify sender mismatches using shared detection rules
The system SHALL use the shared PRD-005 detection rules for brand impersonation and sender-address, display-name/domain, and reply-to mismatches, returning only catalogue warning-sign names.

#### Scenario: Sender address conflicts with the claimed sender
- **WHEN** the sender address does not fit the claimed sender or its display name
- **THEN** the result includes `SENDER_ADDRESS_MISMATCH`, `DISPLAY_NAME_DOMAIN_MISMATCH`, or both, as applicable

#### Scenario: Reply-to address differs suspiciously
- **WHEN** the reply-to address differs suspiciously from the sender address
- **THEN** the result includes `REPLY_TO_MISMATCH`

#### Scenario: Sender imitates a known brand
- **WHEN** the shared brand rules identify a look-alike or impersonated brand
- **THEN** the result includes `LOOKALIKE_DOMAIN` or `BRAND_IMPERSONATION`, as applicable

### Requirement: Return an explainable rule result
The system SHALL return a risk score, risk level, plain-language explanations, catalogue warning-sign names, and the result source without returning unrelated submitted values.

#### Scenario: Rule findings are returned
- **WHEN** one or more configured warning signs are found
- **THEN** the result explains each finding and identifies the rule source

#### Scenario: No configured warning signs are found
- **WHEN** no configured rule matches the submitted value
- **THEN** the result reports the rule-based outcome and reminds the user that automated checks are guidance, not a guarantee

### Requirement: Preserve uncertainty when AI analysis is unavailable
The system SHALL show the rule result when PRD-007 analysis is unavailable and SHALL NOT downgrade an unresolved medium-risk result to low risk.

#### Scenario: AI analysis is not available
- **WHEN** a rule result is medium and AI analysis is not built or unavailable
- **THEN** the system returns the medium rule result and does not present it as low risk

### Requirement: Retain only non-sensitive scan metadata
The system SHALL save bounded PRD-009 metadata and address preview only, with query/fragment text removed and path text limited to 80 characters. The system SHALL NOT store full URLs or sender details. See [docs/constitution-notes.md](/Users/gurkanwalsingh/Desktop/AI_PHISHING/ICT301/docs/constitution-notes.md).

#### Scenario: A scan result is saved
- **WHEN** a signed-in user completes a scan
- **THEN** only the permitted result metadata is retained using the existing detection-result record

#### Scenario: Submitted details are processed or rejected
- **WHEN** a request succeeds, fails validation, or encounters an error
- **THEN** submitted values do not appear in stored records or operational logs

### Requirement: Display inspected values as non-clickable text
The system SHALL display the inspected value and highlighted suspicious portions as plain text and SHALL NOT make submitted URLs or domains clickable.

#### Scenario: A result includes an inspected URL or domain
- **WHEN** the result page presents the submitted value or a suspicious portion
- **THEN** it is rendered as non-clickable text and is never opened by the application

### Requirement: Provide guidance with PRD-010 learning-centre links
The system SHALL provide plain-language next-step advice and SHALL show Learn more links to unread or read published PRD-010 lessons using the shared warning-sign → lesson-tag mapping.

#### Scenario: No learning-centre content is available
- **WHEN** a warning sign is returned and no matching published PRD-010 lesson is available
- **THEN** the result still includes next-step advice and does not create a broken lesson link
