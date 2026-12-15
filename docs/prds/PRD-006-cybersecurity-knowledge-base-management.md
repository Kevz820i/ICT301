# PRD-006: Cybersecurity Knowledge Base Management

| Field | Value |
| :--- | :--- |
| **Phase & Deliverable** | Phase 2: Zero-storage rule-based and AI-powered detection |
| **Release** | MVP |
| **Dependencies** | PRD-004 |
| **Feature Owner** | TBC |
| **Reviewer** | TBC |
| **Status** | Draft for Review |

## 1. Overview
This feature allows Administrators to upload vetted, public cybersecurity advisories and phishing guides to Amazon S3 and trigger ingestion into the Amazon Bedrock Knowledge Base, tracking document metadata and sync status in PostgreSQL.

## 2. Objective
Ground generative AI phishing explanations in curated, authoritative cybersecurity guidance rather than unverified model memory, reducing hallucinations.

## 3. User Roles
Administrator (upload, trigger ingestion, view status, and remove documents). Standard User and Visitor (strictly refused).

## 4. User Stories
1. As an administrator, I want to upload trusted phishing guidance documents and trigger knowledge base indexing so that AI explanations stay current and accurate.
2. As an administrator, I want to see ingestion status and clear error messages if a document fails processing so that I can fix or remove it.

## 5. Functional Requirements

| ID | Requirement |
| :--- | :--- |
| **FR-001** | Display a table of knowledge documents showing title, publisher, uploader, file size, sync_status, and upload timestamp. |
| **FR-002** | Allow Administrators to upload approved formats (PDF, DOCX, TXT, HTML) up to 10 MB with required title and publisher fields. |
| **FR-003** | Reject unsupported formats, empty files, oversized files (>10 MB), and duplicate uploads with clear feedback. |
| **FR-004** | Store uploaded files in Amazon S3, record metadata in KNOWLEDGE_DOCUMENTS, and trigger Amazon Bedrock KB ingestion. |
| **FR-005** | Track and display sync_status transitions (WAITING, PROCESSING, READY, FAILED) with plain-language failure details and retry/remove actions. |
| **FR-006** | Allow Administrators to remove documents after confirmation, deleting from S3/metadata and re-syncing Bedrock KB. |
| **FR-007** | Log all uploads, ingestion triggers, and removals in SECURITY_AUDIT_LOGS. |

## 6. Non-Functional Requirements
Enforce least-privilege IAM access to S3 and Bedrock. Treat uploaded documents strictly as reference data. Only non-sensitive public documents are permitted.

## 7. User Interface Requirements
Admin Knowledge Library screen with upload modal, file validation feedback, status badges, refresh/sync button, and delete confirmation dialog.

## 8. Data Requirements
Stores document files in Amazon S3 and metadata in KNOWLEDGE_DOCUMENTS (doc_id, uploaded_by, title, publisher, s3_object_key, file_size_bytes, sync_status, uploaded_at); logs actions to SECURITY_AUDIT_LOGS.

## 9. Business Rules
Maximum file size is 10 MB. Only public cybersecurity guidance (zero user PII) may be uploaded. Ingestion is triggered deliberately to control cloud costs.

## 10. Acceptance Criteria
1. Given a valid 2 MB PDF uploaded by an Administrator, when ingestion is triggered, then the file uploads to S3 and sync_status progresses to READY.
2. Given a 15 MB file or executable upload, when submitted, then it is rejected before reaching S3.
3. Given a standard USER attempting to access library endpoints, when called, then HTTP 403 is returned.

## 11. Error Handling and Edge Cases
Handle S3 upload errors, Bedrock ingestion failures, network timeouts, and duplicate files with clear status updates and retry controls.

## 12. In Scope
Admin library UI, S3 upload/delete, Bedrock KB ingestion trigger, KNOWLEDGE_DOCUMENTS tracking, and audit logging.

## 13. Out of Scope
Web scraping, in-app document editing, direct end-user browsing of raw PDFs, and document version history.

## 14. Dependencies
Requires PRD-004 and provisioned AWS S3 + Bedrock Knowledge Base sandbox resources. Required by PRD-007 and PRD-013.

## 15. Success Criteria
End-to-end test uploads a sample advisory, completes Bedrock KB ingestion to READY, and verifies RBAC blocks non-admins.
