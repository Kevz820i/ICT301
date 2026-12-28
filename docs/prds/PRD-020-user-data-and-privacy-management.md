# PRD-020: User Data and Privacy Management

Priority: High (MVP, must have)
Build order: 14

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 6: Security, auditing, and privacy |
| **Release** | MVP |
| **Dependencies** | PRD-002, PRD-009 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
Even though original emails and links are never stored, users still own their accounts and scan history. This feature provides self-service deletion of individual scan results, full history clearing, permanent account deletion, one daily retention process, and a plain-language 'Your Data' page.

## 2. Objective
Give users full self-service control over their stored account and metadata records in alignment with the Australian Privacy Principles (APP) and GDPR.

## 3. User Roles
Signed-in user (delete own scans and account). Administrator (same for their own account, except the last active Administrator cannot delete their account).

## 4. User Stories
1. As a signed-in user, I want to delete individual scan results or clear my entire scan history so I stay in control of my account data.
2. As a user leaving the platform, I want to permanently delete my account and read in plain language what data the platform stores and does not store.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Allow users to permanently delete any single scan they own after confirmation, including its related feedback and any correction records. |
| **FR-002** | Allow users to permanently clear their entire scan history and all related feedback/correction records after typing 'DELETE' to confirm. |
| **FR-003** | Allow users to permanently delete their account after confirming with their current password, removing their account, owned scans, and related quiz, feedback, and correction records, and ending their session immediately. |
| **FR-004** | Block the last active Administrator from deleting their own account (preserving PRD-004 governance rule). |
| **FR-005** | Retain audit history for deleted accounts with personal identifiers anonymised. |
| **FR-006** | Run one daily retention process that permanently removes scans older than 12 months, removes deactivated accounts inactive for 12 months, and anonymises IP addresses on audit records older than 12 months. Keep other audit details for governance. |
| **FR-007** | Provide a plain-language 'Your Data' page explaining the zero-storage policy, stored scan details, account and scan retention periods, and that IP addresses in audit records are anonymised after 12 months. |
| **FR-008** | Record deletion events in the security audit history without recording deleted personal details. |

## 6. Non-Functional Requirements
Deletions permanently remove the selected information. Every destructive action states clearly what will be lost and that it cannot be undone.

## 7. User Interface Requirements
Your Data & Privacy page with a clear zero-storage explanation, retention schedule, IP address anonymisation details, Clear All History confirmation ('DELETE'), and Delete Account password-confirmation flow.

## 8. Data Requirements
Permanently removes the user's account, scans, and related records; anonymises account references in audit history; records the deletion event.

## 9. Business Rules
Because original emails and links are never stored, no raw-content purge is required. The retention schedule is defined in FR-006. The last active Administrator cannot delete their account. Deleting a scan also deletes its feedback and any associated correction records.

## 10. Acceptance Criteria
1. Given a user deleting a single scan, when confirmed, then it and its feedback/correction records disappear permanently from history and dashboards.
2. Given a user confirming account deletion with their password, when completed, then they are signed out, cannot log back in, and their personal and related feature records are removed.
3. Given the last active Administrator attempting account deletion, when submitted, then the request is refused.
4. Given an audit record older than 12 months, when the daily retention process runs, then its IP address is anonymised and the Your Data page explains this period.

## 11. Error Handling and Edge Cases
Reject an incorrect password on account deletion, incorrect 'DELETE' confirmation text, attempts to delete another user's scan, and last-administrator deletion.

## 12. In Scope
Single scan deletion, clear-all history, permanent account deletion, the single daily retention process, and 'Your Data' transparency page.

## 13. Out of Scope
Downloadable personal-data archives and formal legal privacy-policy review.

## 14. Dependencies
Requires PRD-002 (account access and ownership) and PRD-009 (scan history).

## 15. Success Criteria
Checks verify permanent deletion, audit-history anonymisation, last-administrator protection, related feedback/correction deletion, and the daily retention process.

## 16. Problem
Users need meaningful control over their account and retained scan details, including a clear explanation of what remains.

## 17. User Journeys
A user deletes one scan, clears their history, or deletes their account, then can review the retention and IP anonymisation policy.

## 18. Assumptions
Deleting a scan also removes its related feedback and correction records. Audit history is retained for governance while old IP addresses are anonymised.

## 19. Telemetry
Record deletion and retention outcomes without recording the personal details being removed.
