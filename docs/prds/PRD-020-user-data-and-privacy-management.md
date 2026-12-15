# PRD-020: User Data and Privacy Management

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 6: Security, auditing, and privacy |
| **Release** | Later |
| **Dependencies** | PRD-003, PRD-009 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
Even though raw emails and URLs are never stored by design, users still own their account profile and SCAN_METADATA records. This feature provides self-service deletion of individual scan metadata entries, full history clearing, permanent account deletion, automated retention purges, and a plain-language 'Your Data' transparency page.

## 2. Objective
Give users full self-service control over their stored account and metadata records in alignment with the Australian Privacy Principles (APP) and GDPR.

## 3. User Roles
Authenticated User (delete own scan metadata and own account). Administrator (same for own account, except the last active Administrator cannot delete their account).

## 4. User Stories
1. As a signed-in user, I want to delete individual scan metadata records or clear my entire scan history so I stay in control of my account data.
2. As a user leaving the platform, I want to permanently delete my account and read in plain language what data the platform stores and does not store.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Allow users to permanently delete any single SCAN_METADATA record they own after confirmation. |
| **FR-002** | Allow users to permanently clear all their SCAN_METADATA records after typing 'DELETE' to confirm. |
| **FR-003** | Allow users to permanently delete their account after confirming with their current password, removing their USERS record and owned SCAN_METADATA (and any post-MVP quiz/feedback rows) and ending their session immediately. |
| **FR-004** | Block the last active Administrator from deleting their own account (preserving PRD-004 governance rule). |
| **FR-005** | Retain SECURITY_AUDIT_LOGS entries for deleted accounts with personal identifiers anonymised/nulled. |
| **FR-006** | Run an automated daily retention job removing SCAN_METADATA older than 12 months and DEACTIVATED accounts inactive for 12 months. |
| **FR-007** | Provide a plain-language 'Your Data' page clearly explaining the zero-storage policy for raw emails/URLs, what metadata is stored, and all retention periods. |
| **FR-008** | Log deletion events in SECURITY_AUDIT_LOGS without recording deleted personal details. |

## 6. Non-Functional Requirements
Deletions are permanent hard deletes (not soft-hidden flags). Every destructive action states clearly what will be lost and that it cannot be undone.

## 7. User Interface Requirements
Your Data & Privacy page with clear zero-storage explainer, retention schedule table, Clear All History confirmation modal ('DELETE'), and Delete Account password-confirmation flow.

## 8. Data Requirements
Hard-deletes owned rows from SCAN_METADATA and USERS; anonymises user references in SECURITY_AUDIT_LOGS; logs deletion event.

## 9. Business Rules
Because raw emails and URLs are never stored, no raw-text purge job is required. Last active Administrator cannot delete their account.

## 10. Acceptance Criteria
1. Given a user deleting a single scan metadata record, when confirmed, then it disappears permanently from history and dashboards.
2. Given a user confirming account deletion with their password, when completed, then they are signed out, cannot log back in, and their personal data is removed.
3. Given the last active Administrator attempting account deletion, when submitted, then the request is refused.

## 11. Error Handling and Edge Cases
Reject wrong password on account deletion, incorrect 'DELETE' confirmation text, unowned scan_id deletion attempts, and last-admin deletion.

## 12. In Scope
Single metadata deletion, clear-all history, permanent account deletion, daily 12-month retention job, and 'Your Data' transparency page.

## 13. Out of Scope
Full personal data JSON/ZIP archive download and formal legal privacy-policy review.

## 14. Dependencies
Requires PRD-003, PRD-009, and all features storing user-owned records.

## 15. Success Criteria
Automated tests verify permanent DB deletion, audit-log anonymisation, last-admin protection, and automated retention job execution.
