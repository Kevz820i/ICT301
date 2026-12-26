# PRD-006: Cybersecurity Knowledge Base Management

Priority: High (MVP, must have)
Build order: 4

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 2: Zero-storage rule-based and AI-powered detection |
| **Release** | MVP |
| **Dependencies** | PRD-002 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
This feature allows administrators to add vetted, public cybersecurity advisories and phishing guides to the shared knowledge base used by PRD-007 and PRD-013. Content must be organised into useful passages so AI can find relevant guidance. The supporting environment must be reproducible from project-maintained setup definitions.

## 2. Objective
Ground generative AI phishing explanations in curated, authoritative cybersecurity guidance rather than unverified model memory, reducing hallucinations.

## 3. User Roles
Administrator (add approved documents, request that they be prepared for AI use, check readiness, and remove them). Standard User and Visitor (strictly refused).

## 4. User Stories
1. As an administrator, I want to add trusted phishing guidance so that AI explanations stay current and accurate.
2. As an administrator, I want to see whether a document is ready for AI use and receive clear error messages if it cannot be prepared so that I can fix or remove it.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Display a list of knowledge documents showing title, publisher, uploader, file size, status, and upload date. |
| **FR-002** | Allow Administrators to upload approved guidance documents up to 10 MB with required title and publisher details. |
| **FR-003** | Reject unsupported formats, empty files, oversized files (>10 MB), and duplicate uploads with clear feedback. |
| **FR-004** | Store approved guidance and its descriptive details in the shared knowledge base, and make them available to PRD-007 and PRD-013. |
| **FR-005** | Show whether a document is ready for AI use and clear failure details, with retry and removal actions. |
| **FR-006** | Allow Administrators to remove documents after confirmation and update the shared knowledge base. |
| **FR-007** | Record uploads, processing requests, and removals in the security audit history. |
| **FR-008** | Ensure the supporting environment can be set up and removed from project-maintained definitions without manual setup. Protect access and keep sensitive setup details out of public project files. |

## 6. Non-Functional Requirements
Restrict access to the minimum needed. Treat uploaded documents strictly as reference material. Only non-sensitive public documents are permitted.

## 7. User Interface Requirements
Administrator Knowledge Library page with document upload, clear validation feedback, readiness information, retry action, and removal confirmation.

## 8. Data Requirements
Stores approved document content and descriptive details; records actions in the security audit history.

## 9. Business Rules
Maximum file size is 10 MB. Only public cybersecurity guidance (no personal information) may be uploaded. Processing is triggered deliberately to control costs.

## 10. Acceptance Criteria
1. Given a valid 2 MB guidance document uploaded by an Administrator, when processing is requested, then it becomes available in the shared knowledge base.
2. Given a 15 MB file or executable upload, when submitted, then it is rejected before storage.
3. Given a standard user requesting the administrator library, when access is checked, then access is refused.
4. Given a valid knowledge document, when it is processed, then its content is organised so PRD-007 can find relevant passages.
5. Given the supporting environment is unavailable, when the project-maintained setup is used, then it is created without manual setup and can later be removed.

## 11. Error Handling and Edge Cases
Handle document storage or preparation failures, service interruptions, and duplicate files with clear updates and retry options.

## 12. In Scope
Administrator library, document storage and removal, preparing guidance for AI use, readiness tracking, and audit history.

## 13. Out of Scope
Automated collection of online content, in-app document editing, direct end-user browsing of original documents, and document version history.

## 14. Dependencies
Requires PRD-002 (administrator access). Required by PRD-007 and PRD-013.

## 15. Success Criteria
Checks confirm that an administrator can add approved guidance, it becomes available to AI checks, and non-administrators are refused.

## 16. Problem
AI explanations need trusted, current public guidance rather than unsupported model responses.

## 17. User Journeys
An administrator adds approved guidance, checks its processing status, and retries or removes it when needed.

## 18. Assumptions
Only public, non-sensitive guidance is added. PRD-007 and PRD-013 use this shared knowledge base.

## 19. Telemetry
Record document title, publisher, processing status, and administrator action; never store private user submissions.
