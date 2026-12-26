# PRD-008: Suspicious URL, Domain and Sender Detection

Priority: High (MVP, must have)
Build order: 3

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 2: Zero-storage rule-based and AI-powered detection |
| **Release** | MVP |
| **Dependencies** | PRD-005; optional AI escalation uses PRD-007 when available |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
This feature allows signed-in users to check a web address, domain, or sender details including an email address, display name, and optional reply-to address. It checks sender-address and display-name/domain mismatches as well as link and domain warning signs. Inputs are treated as plain text and are never opened. Uncertain results may be checked by AI when PRD-007 is available, after which submitted details are discarded.

## 2. Objective
Protect users against phishing links shared by text, QR code, or social media, as well as spoofed sender addresses and misleading display names. Keep harmful links and active content from affecting users or the platform.

## 3. User Roles
Authenticated User and Administrator (can scan URLs, domains, and sender addresses). Visitor has no access.

## 4. User Stories
1. As a signed-in user, I want to check a suspicious link, bare domain, or sender's address and display name so I can identify suspicious URLs and sender mismatches without the platform opening a site.
2. As a platform owner, I want sender details and submitted links handled as plain text so unsafe content cannot affect the service.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Accept one scan request up to 2,000 characters containing a full URL, bare domain, or sender details (email address and optional display name and reply-to address). |
| **FR-002** | Treat submitted values as plain text and remove any active content before validation or scanning. |
| **FR-003** | Recognise a link, domain, or sender check and reject invalid values (e.g., plain sentences or phone numbers). |
| **FR-004** | Never open submitted links, load page content, or follow redirects for any submitted URL or domain. |
| **FR-005** | Check for look-alike brands, unusual address formats, suspicious domains, disguised or shortened links, sender-address/display-name mismatches, and From/reply-to mismatches. Use stable warning-sign names from the README Indicator Catalogue. |
| **FR-006** | When PRD-007 is available, offer AI analysis for uncertain inputs using the shared limit of 30 AI checks per user per day across email and link checks. Automatic escalations count toward the limit; if reached, show the rule result. |
| **FR-007** | Display inspected values strictly as non-clickable plain text with suspicious URL/domain segments or sender-address/display-name mismatches highlighted and explained. |
| **FR-008** | Discard submitted links, domains, sender addresses, display names, and reply-to addresses after the check; retain only non-sensitive scan details, including the stable warning-sign names. |

## 6. Non-Functional Requirements
Rule checks complete within 2 seconds; optional AI checks complete within 15 seconds. Never open submitted links or contact their destinations. Never retain raw links or sender details.

## 7. User Interface Requirements
Check a Link, Domain, or Sender page with inputs for URL/domain or sender address and optional display name/reply-to address, a zero-storage privacy notice, non-clickable highlighted results, plain-language explanations, and related lesson links.

## 8. Data Requirements
Processes submitted details only for the duration of the check and discards them immediately; retains only non-sensitive scan details.

## 9. Business Rules
Shortened links are flagged as hidden destinations rather than expanded by visiting them. Submitted strings are never displayed as clickable links.

## 10. Acceptance Criteria
1. Given a typosquatted domain or spoofed sender address, when submitted, then it is classified with highlighted warning signs and only non-sensitive scan details are retained.
2. Given a link containing active content, when submitted, then the content is removed and never runs.
3. Given an invalid string such as a phone number, when submitted, then local validation rejects it with no AI call or DB write.
4. Given a sender display name whose apparent organization does not match the sender address domain, when submitted, then the mismatch is identified with a stable warning-sign name and the sender details are discarded.
5. Given AI analysis is unavailable or the daily limit is reached, when an uncertain input is checked, then the rule result is shown without treating an unresolved case as safe.

## 11. Error Handling and Edge Cases
Handle malformed inputs, oversized submissions (>2,000 characters), unavailable AI analysis, and daily limits clearly.

## 12. In Scope
Link/domain/sender checks, sender address/display-name/domain mismatch checks, safe plain-text display, rule checks, optional AI analysis when PRD-007 is available, and non-sensitive scan details.

## 13. Out of Scope
Opening submitted web pages, screenshot capture, following redirects, bulk link scanning, and browser add-ons.

## 14. Dependencies
Requires PRD-005 for rule-based checks. Optional AI analysis uses PRD-007 when available. Feeds PRD-009 and PRD-015.

## 15. Success Criteria
Checks verify link/domain/sender detection, safe plain-text display, no visits to submitted destinations, and zero retention of submitted details.

## 16. Problem
Users need to check suspicious links and sender details without exposing themselves by opening them.

## 17. User Journeys
A signed-in user enters a link or sender details, reviews highlighted warning signs, and receives a rule-based result if AI is unavailable.

## 18. Assumptions
Submitted destinations are never visited. Optional AI analysis shares the 30-check daily limit with PRD-007.

## 19. Telemetry
Record input type, risk, stable warning-sign names, and result source; never record the submitted link or sender details.
