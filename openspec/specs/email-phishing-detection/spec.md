# email-phishing-detection Specification

## Purpose

Lets signed-in users assess pasted email text using consistent rules and understand which phishing signals influenced its risk score.

## Requirements

### Requirement: Submit email text for a rule-based check
The system SHALL accept non-empty email text up to 20,000 characters from a signed-in user and SHALL refuse invalid submissions without saving a result.

#### Scenario: Empty submission
- **WHEN** a signed-in user submits empty or whitespace-only text
- **THEN** the system rejects the request and saves no result

#### Scenario: Oversized submission
- **WHEN** a signed-in user submits more than 20,000 characters
- **THEN** the system rejects the request and states the maximum length

#### Scenario: Visitor attempts a check
- **WHEN** a signed-out visitor submits email text
- **THEN** the system refuses access and directs the visitor to sign in

### Requirement: Treat submitted email content as inert data
The system SHALL inspect submitted text without opening, fetching, or following any link contained in it.

#### Scenario: Email contains external links
- **WHEN** an email containing one or more external URLs is checked
- **THEN** the system analyzes the URL text only and makes no network request to those destinations

### Requirement: Detect urgent language
The system SHALL identify predefined urgent or threatening language and provide a reason explaining that it pressures the recipient to act quickly.

#### Scenario: Urgent wording is present
- **WHEN** submitted email text matches a configured urgency or threat rule
- **THEN** the result includes an urgency reason

### Requirement: Detect credential and payment requests
The system SHALL identify requests for passwords or authentication codes and requests for payment or gift cards as separate warning signs.

#### Scenario: Credential request is present
- **WHEN** submitted email text matches a configured password or authentication-code request rule
- **THEN** the result includes a credential-request reason

#### Scenario: Payment request is present
- **WHEN** submitted email text matches a configured payment or gift-card request rule
- **THEN** the result includes a payment-request reason

### Requirement: Detect deceptive links
The system SHALL identify shortened URLs and links whose displayed destination differs from their actual URL as warning signs.

#### Scenario: Displayed link text and URL differ
- **WHEN** submitted email content contains a supported link representation with visible text that differs from its destination
- **THEN** the result includes a mismatched-link reason

#### Scenario: Link uses a known shortener
- **WHEN** a submitted URL uses a configured URL-shortening domain
- **THEN** the result includes a shortened-link reason

### Requirement: Detect lookalike sender domains
The system SHALL compare a parsed sender domain against the prototype's configured brand-domain list and identify configured lookalike matches.

#### Scenario: Sender resembles a configured brand domain
- **WHEN** a pasted sender address has a domain that matches the configured lookalike rule for a known brand
- **THEN** the result includes a lookalike-sender-domain reason

### Requirement: Produce a deterministic weighted risk result
The system SHALL assign fixed weights to matched warning signs, cap the total score at 100, and classify scores 0–29 as Low risk, 30–69 as Medium risk, and 70–100 as High risk.

#### Scenario: Same email is checked repeatedly
- **WHEN** identical submitted text is checked against the same rule configuration
- **THEN** the system returns the same score, risk label, and warning reasons

#### Scenario: Score falls into each risk band
- **WHEN** the calculated score is within a defined score band
- **THEN** the result uses that band's corresponding Low, Medium, or High risk label

### Requirement: Explain and save each result without submitted content
The system SHALL return a score, risk label, and plain-language reasons. It SHALL save bounded PRD-009 metadata and SHALL NOT persist the email body or full links. See [docs/constitution-notes.md](/Users/gurkanwalsingh/Desktop/AI_PHISHING/ICT301/docs/constitution-notes.md).

#### Scenario: Warning signs are found
- **WHEN** a check matches one or more rules
- **THEN** the result lists each matched reason and includes general next-step advice for its risk label

#### Scenario: No warning signs are found
- **WHEN** a check matches no configured rule
- **THEN** the result has a Low risk score, states that no configured warning signs were found, and reminds the user that automated checks may be wrong

#### Scenario: Result metadata is persisted privately
- **WHEN** a signed-in user completes a check
- **THEN** the system saves only bounded PRD-009 preview/detail metadata under that user and discards the submitted content

#### Scenario: Submitted content is never retained or logged
- **WHEN** the system processes, stores, or returns an email check
- **THEN** email body text and full links do not appear in stored records or application, access, and error logs

### Requirement: Return owner-scoped result history
The system SHALL list only the signed-in user's saved bounded result metadata. `/history` is the main PRD-009 history API; `GET /detection/email-checks` remains a working compatibility endpoint and neither SHALL return email body text or full links.

#### Scenario: History returns metadata only
- **WHEN** a signed-in user requests their check history
- **THEN** each result includes bounded previews and no submitted email body or full link

#### Scenario: History excludes other users' results
- **WHEN** a user requests their check history
- **THEN** the response contains no results owned by another user
