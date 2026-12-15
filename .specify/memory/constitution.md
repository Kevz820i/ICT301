<!--
SYNC IMPACT REPORT (temporary scratch material for human review; remove before commit)
Version change: unratified template (placeholders) -> 1.0.0 (initial ratification)
Modified principles: none renamed; all template placeholders replaced with project principles
Added sections: Core Principles I-VI; Technology Stack and Architecture Constraints; Delivery Workflow and Quality Gates
Removed sections: template example comments
Deferred TODOs: none
-->

# AI-Driven Phishing Detection and Cybersecurity Awareness Platform Constitution

## Core Principles

### I. Ephemeral Zero-Storage Privacy (NON-NEGOTIABLE)
Emails, URLs, bare domains, and sender email addresses submitted by users MUST exist only in volatile memory during active analysis and MUST be discarded immediately after the response is returned. Raw user submissions MUST NOT be written to PostgreSQL, Amazon S3, application logs, or any other persistent store. Rationale: user-submitted content is often sensitive; the platform must not become a repository of it.

### II. Plain-Text Sanitisation and Defanging (NON-NEGOTIABLE)
Before any submitted email or URL enters the Stage 1 pre-filter or the Stage 2 AI pipeline, the backend MUST strip executable HTML and JavaScript and convert all URLs into inert plain text. The platform MUST NOT visit, fetch, crawl, or follow HTTP redirects for user-submitted links. The frontend MUST render every inspected URL, domain, and address as non-clickable plain text. Rationale: inspecting a malicious link must never itself expose the analyst or the platform to it.

### III. Identity, Access Control, and Secret Management (NON-NEGOTIABLE)
- Passwords MUST be at least 12 characters and stored only as salted bcrypt hashes. Plain-text passwords and JWTs MUST NOT appear in logs or API responses.
- JWT sessions MUST expire after 30 minutes of inactivity or 8 hours total duration. Five failed logins within 15 minutes MUST lock the account for 15 minutes. Deactivated accounts MUST NOT sign in.
- Every protected endpoint MUST verify the caller's JWT and role (`USER` or `ADMIN`) on the server. A `USER` MAY only read or modify records matching their own `user_id`. Cross-user requests MUST return HTTP 403 or 404 without disclosing whether the record exists.
- At least one `ACTIVE` administrator MUST always exist. Administrators MUST NOT deactivate, demote, or delete themselves. Initial admin seeding MUST use a secure, non-public deployment mechanism.
- `.env` files, passwords, and AWS IAM keys MUST NOT be committed to Git. The repository MUST maintain `.env.example`, and AWS access MUST use least-privilege IAM roles or temporary credentials.

### IV. Two-Stage Detection and AI Safety
- Supported inputs are `EMAIL` (20 to 20,000 characters), `URL`, `DOMAIN`, and `SENDER` (up to 2,000 characters).
- Stage 1 (deterministic Python regex and heuristics) MUST screen inputs locally with no database writes and no AI calls. Clear-cut `LOW` or `HIGH` results MUST resolve with `resolved_by='PREFILTER'`.
- Stage 2 (Amazon Bedrock `RetrieveAndGenerate`) MUST receive ambiguous or `MEDIUM` submissions in sanitised plain text. Optional deep scans MUST respect the shared daily quota (default 30 per day).
- All user-submitted text and retrieved Knowledge Base passages are untrusted data. Instructions embedded in them MUST NOT alter classification rules or system behaviour.
- When Stage 1 and Stage 2 disagree, the higher risk level MUST be displayed with a note of the discrepancy. If Bedrock times out, throttles, or fails, the system MUST fall back to the Stage 1 verdict with `resolved_by='PARTIAL'`. The system MUST NEVER default to `LOW` risk on AI failure.
- Only `ADMIN` users MAY upload public, non-sensitive cybersecurity documents (PDF, DOCX, TXT, HTML up to 10 MB) to Amazon S3 and trigger Bedrock Knowledge Base ingestion. User inputs MUST NOT be used to train foundation models.

### V. Five-Table MVP Data Schema
The MVP PostgreSQL schema MUST consist of exactly five relations. No table may store raw email bodies, headers, or submitted URLs. All schema changes MUST use versioned Alembic migrations.

| Table | Primary key | Foreign keys | Key columns and constraints |
| :--- | :--- | :--- | :--- |
| `USERS` | `user_id` (UUID) | none | `full_name` VARCHAR(100), `email` VARCHAR(255) UNIQUE, `password_hash` VARCHAR(255), `role` CHECK (`USER`,`ADMIN`), `status` CHECK (`ACTIVE`,`DEACTIVATED`), `failed_login_count` INT DEFAULT 0, `locked_until` TIMESTAMP NULL, `created_at`, `last_login_at` TIMESTAMP NULL |
| `SCAN_METADATA` | `scan_id` (UUID) | `user_id` to `USERS` | `input_type` CHECK (`EMAIL`,`URL`,`DOMAIN`,`SENDER`), `risk_level` CHECK (`LOW`,`MEDIUM`,`HIGH`), `triggered_indicators` JSONB NULL, `resolved_by` CHECK (`PREFILTER`,`AI`,`PARTIAL`), `scanned_at` |
| `LESSONS` | `lesson_id` (UUID) | `author_id` to `USERS` | `title` VARCHAR(200), `category` VARCHAR(50), `summary` TEXT, `body_sanitised` TEXT, `reading_time_mins` INT, `status` CHECK (`DRAFT`,`PUBLISHED`), `updated_at` |
| `KNOWLEDGE_DOCUMENTS` | `doc_id` (UUID) | `uploaded_by` to `USERS` | `title` VARCHAR(255), `publisher` VARCHAR(100), `s3_object_key` VARCHAR(512), `file_size_bytes` BIGINT, `sync_status` CHECK (`WAITING`,`PROCESSING`,`READY`,`FAILED`), `uploaded_at` |
| `SECURITY_AUDIT_LOGS` | `log_id` (BIGINT IDENTITY) | `actor_id` to `USERS`; `target_user_id` to `USERS` NULL | `event_type` VARCHAR(50), `outcome` CHECK (`SUCCESS`,`FAILURE`), `reason` TEXT NULL, `ip_address` VARCHAR(45), `created_at`. Append-only at the application layer. |

Tables for deferred features (for example quizzes, interactive training, or detection feedback) MUST NOT appear in the MVP schema and MAY only be introduced through Alembic migrations when their PRD is scheduled.

### VI. Vertical-Slice SDD and Test Coverage
- Work MUST be specified as vertical-slice PRDs in `docs/prds/`. Horizontal PRDs (for example "Build the frontend" or "Build the database") are prohibited.
- Each PRD MUST deliver its UI, API, data migration, security controls, and automated tests together.
- Each PRD MUST follow the Spec Kit cycle on a dedicated feature branch: `/speckit-specify`, `/speckit-clarify`, `/speckit-plan`, `/speckit-checklist`, `/speckit-tasks`, `/speckit-analyze`, `/speckit-implement`, `/speckit-converge`.
- Each PRD MUST include unit, integration, and end-to-end tests using synthetic data (Pytest, Vitest, React Testing Library, Playwright). Tests MUST cover valid flows, invalid inputs, unauthorised access (401/403), and AWS or external service failures, and MUST pass before merge.

## Technology Stack and Architecture Constraints

- **Delivery model:** Web-only single-page application (SPA) packaged in Docker containers. No mobile or multi-platform clients are in scope.
- **User roles:** Exactly two roles, `USER` and `ADMIN`.
- **Frontend:** React.js SPA communicating with the backend only via REST/JSON over HTTPS outside local development.
- **Backend:** Python with FastAPI (ASGI) and Pydantic, as a modular monolith. Concurrent database and AWS I/O MUST use native `async/await`.
- **Database:** PostgreSQL 15+ accessed through SQLAlchemy, with schema managed exclusively by Alembic.
- **Local runtime:** Docker Compose runs the frontend, backend, and PostgreSQL in isolated containers on a private internal bridge network.
- **AWS AI and RAG:** Boto3, Amazon Bedrock (`RetrieveAndGenerate`), Anthropic Claude, Bedrock Knowledge Bases, Titan Embeddings, OpenSearch Serverless, and Amazon S3. These sit outside Docker; the backend MUST use outbound-only HTTPS calls with temporary credentials or IAM roles.
- **Authentication:** bcrypt, JWT, and server-side RBAC. No other authentication mechanism MAY be introduced without a constitution amendment.
- Any technology outside this list MUST be justified in a PRD plan and approved through the amendment procedure before adoption.

## Delivery Workflow and Quality Gates

- The repository layout MUST contain `docs/architecture/`, `docs/prds/` (`PRD-001` to `PRD-020` and `README.md`), `.specify/memory/constitution.md`, `specs/<feature>/` (`spec.md`, `plan.md`, `tasks.md` per PRD), `frontend/`, `backend/`, `tests/`, `docker-compose.yml`, `.env.example`, and `README.md`.
- The MVP PRDs are `PRD-001`, `PRD-002`, `PRD-004`, `PRD-005`, `PRD-006`, `PRD-007`, `PRD-008`, `PRD-009`, `PRD-010`, and `PRD-015`. The Later PRDs (`PRD-003`, `PRD-011` to `PRD-014`, `PRD-016` to `PRD-020`) are post-MVP.
- A PRD is done only when all of its acceptance criteria are met, all tests in Principle VI pass, and the Spec Kit cycle is complete.
- Every pull request MUST receive peer review against the PRD acceptance criteria and this constitution.
- No feature agent MAY silently alter architecture rules, database tables, or security policies. Any such change MUST be made through the amendment procedure below.

## Governance

This constitution supersedes all other development practices for this project. The source brief is `docs/constitution_brief.md`; where this document and the brief differ, this document governs.

- **Amendments:** Any change MUST be proposed as a pull request that edits this file and includes a Sync Impact Report. It MUST be human-approved by the project owner and MUST include a migration plan for any affected PRDs, specs, or Alembic migrations.
- **Versioning:** Semantic versioning applies. MAJOR for removing or redefining a non-negotiable rule; MINOR for adding a principle or materially expanding guidance; PATCH for clarifications and wording fixes.
- **Compliance:** Every plan, task list, and pull request MUST be checked against the Core Principles. Any added complexity or deviation MUST be justified in writing.

**Version**: 1.0.0 | **Ratified**: 2026-12-15 | **Last Amended**: 2026-12-15
