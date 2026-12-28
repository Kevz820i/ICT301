# Technical Details Moved Out of the PRDs

The PRDs describe user and business outcomes. Keep the implementation details below in the project constitution or engineering rules instead of putting them in PRD bodies.

## Technology and implementation terms

- PostgreSQL and relational database setup.
- Amazon S3 and Amazon Bedrock, including its knowledge-base and retrieval services.
- Terraform-managed AWS infrastructure, including service access, knowledge-base/vector-store setup, IAM roles, networking, secrets, and manual-console setup. Preserve the `terraform apply`/`terraform destroy` lifecycle and keep secret values out of source control.
- Docker and Docker Compose.
- bcrypt password hashing.
- JWT session tokens, HTTPS, HTTP status codes, API endpoints, server-side middleware, role-based access-control rules, and 4xx/5xx response codes.
- OAuth social sign-in.
- SQL queries and Alembic migrations.
- HTML and JavaScript sanitisation, XSS prevention, prompt-injection handling, and browser sandboxing.
- Retrieval-augmented generation (RAG), model training, and vector stores.
- Document ingestion/indexing, staged pre-filter pipelines, and implementation-specific interface patterns such as modals, dropdowns, drawers, and loading spinners.
- CSV formula-injection escaping and file-format-specific processing.
- WCAG terminology, CMS terminology, SIEM alerting, and platform-specific document-format details.
- PDF, DOCX, TXT, and HTML format-specific validation and processing.

## Data model names

The five core data sets and later extensions should be named and defined in engineering documentation, not in the PRD bodies:

- `USERS`
- `SECURITY_AUDIT_LOGS`
- `SCAN_METADATA`
- `KNOWLEDGE_DOCUMENTS`
- `LESSONS`
- `QUIZ`
- `QUIZ_ATTEMPT`
- `DETECTION_FEEDBACK`

## Data field identifiers

The following implementation-level identifiers were removed from PRD prose and should be defined in the data model:

- Account and ownership: `user_id`, `full_name`, `email`, `password_hash`, `role`, `status`, `failed_login_count`, `locked_until`, `last_login_at`, `created_at`.
- Audit history: `log_id`, `actor_id`, `target_user_id`, `event_type`, `outcome`, `reason`, `ip_address`.
- Scans: `scan_id`, `input_type`, `risk_level`, `triggered_indicators`, `resolved_by`, `scanned_at`.
- Knowledge documents: `doc_id`, `uploaded_by`, `title`, `publisher`, `s3_object_key`, `file_size_bytes`, `sync_status`, `uploaded_at`.
- Lessons: `lesson_id`, `author_id`, `summary`, `body_sanitised`, `reading_time_mins`, `updated_at`.
- Quiz and feedback identifiers, status values, and relationship fields.
- Implementation-only status and outcome values, including `ACTIVE`, `DEACTIVATED`, `PUBLISHED`, `DRAFT`, `SUBMITTED`, `IN_REVIEW`, `RESOLVED`, `PREFILTER`, `PARTIAL`, `READY`, `FAILED`, `PROCESSING`, and `WAITING`.

## Implementation decisions retained as outcomes

The PRDs still state user-visible and policy outcomes—such as zero storage of submitted content, a five-core-data-set model, one-time recovery codes, shared daily AI limits, reproducible infrastructure, and retention rules. The project rules should specify how those outcomes are implemented without changing their intended behaviour.

## Detection history privacy previews

For phishing detection history, persist only bounded personal previews: a subject preview cut to 80 characters, the sender address without display name, and a link preview containing only the domain plus a path cut to 80 characters with the query string and fragment removed. The final address preview is limited to 200 characters. These are the only personal text fields stored for history: original email bodies and full submitted URLs are never retained. The bounds make history useful without preserving private message content or URL tokens. PRD-020 will govern deletion and retention policy for these previews and the remaining detection metadata.
