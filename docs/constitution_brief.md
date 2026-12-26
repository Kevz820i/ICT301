# Project Constitution Brief for GitHub Copilot (Spec Kit)

Use this document as the single source of truth when generating `.specify/memory/constitution.md` via GitHub Spec Kit. Every rule below is binding across all 20 vertical-slice PRDs in `docs/prds/`.

## Ready-to-Use Copilot Prompt
Paste the following prompt into GitHub Copilot Chat (Agent Mode) after saving this file in your repository:

```text
/speckit-constitution Read docs/architecture/constitution_brief.md and create .specify/memory/constitution.md for the AI-Driven Phishing Detection and Cybersecurity Awareness Platform. Enforce every architectural, security, zero-storage privacy, plain-text sanitisation, two-stage detection, 5-table PostgreSQL schema, testing, and SDD workflow rule defined in the brief. Do not alter or omit any non-negotiable constraints.
```

---

## 1. Project Identity and Delivery Scope
* **Project Name:** AI-Driven Phishing Detection and Cybersecurity Awareness Platform (ICT301 Capstone)
* **Deployment Model:** Web-only single-page application (SPA) packaged in Docker containers, integrated with external AWS generative AI services. No mobile or multi-platform clients are in scope.
* **User Roles:** Two roles only: `USER` (standard user) and `ADMIN` (administrator).
* **Methodology:** Spec-Driven Development (SDD) using vertical slices. Never create horizontal PRDs (such as "Build the frontend" or "Build the database"). Every feature PRD delivers the required UI, API, data migration, security controls, and automated tests together.
* **Release Roadmap:** 20 feature PRDs across 6 phases located in `docs/prds/`.
  * **MVP (10 PRDs):** `PRD-001`, `PRD-002`, `PRD-004`, `PRD-005`, `PRD-006`, `PRD-007`, `PRD-008`, `PRD-009`, `PRD-010`, `PRD-015`.
  * **Later / Post-MVP (10 PRDs):** `PRD-003`, `PRD-011`, `PRD-012`, `PRD-013`, `PRD-014`, `PRD-016`, `PRD-017`, `PRD-018`, `PRD-019`, `PRD-020`.

---

## 2. Approved Technology Stack and Runtime Standards

| Layer / Area | Mandatory Standard | Notes and Boundaries |
| :--- | :--- | :--- |
| **Frontend** | React.js (SPA) | Communicates with backend strictly via REST/JSON over HTTPS (outside local dev). |
| **Backend API** | Python, FastAPI (ASGI), Pydantic | Modular monolith initially. Use native `async/await` for concurrent DB and AWS I/O. |
| **Database & ORM** | PostgreSQL 15+, SQLAlchemy, Alembic | All schema changes must use versioned Alembic migrations. |
| **Authentication** | bcrypt, JWT, Server-side RBAC | Passwords hashed with salted bcrypt. JWT enforces session expiry; RBAC checked server-side. |
| **Local Runtime** | Docker & Docker Compose | Frontend, Backend, and PostgreSQL run in isolated containers on a private internal bridge network. |
| **AWS AI & RAG** | Boto3, Amazon Bedrock (`RetrieveAndGenerate`), Anthropic Claude, Bedrock Knowledge Bases, Titan Embeddings, OpenSearch Serverless, Amazon S3 | External to Docker. Backend initiates outbound-only HTTPS calls via temporary AWS credentials or IAM roles. |
| **Testing** | Pytest, Vitest, React Testing Library, Playwright | Required for every PRD: unit, integration, and end-to-end tests using synthetic data. |

---

## 3. Non-Negotiable Security and Privacy Rules
These rules apply from `PRD-001` onward and cannot be bypassed by any feature agent.

### 3.1 Ephemeral, Zero-Storage Processing
Emails, URLs, bare domains, and sender email addresses submitted by users exist strictly in volatile memory during active analysis and must be discarded immediately after the response is returned. Raw user submissions must never be written to PostgreSQL, Amazon S3, or application logs.

### 3.2 Plain-Text Sanitisation and Defanging
Before any submitted email or URL enters the Stage 1 pre-filter or Stage 2 AI pipeline, the backend must strip executable HTML and JavaScript and convert all URLs into inert plain text. The platform must never visit, fetch, crawl, or follow HTTP redirects for user-submitted links. The frontend must render all inspected URLs, domains, and addresses strictly as non-clickable plain text.

### 3.3 Identity, Access Control, and Secret Management
1. **Password Policy:** Minimum 12 characters, irreversibly hashed with salted bcrypt. Plain-text passwords and JWTs must never appear in logs or API responses.
2. **Session & Lockout Controls:** JWT sessions expire after 30 minutes of inactivity or 8 hours total duration. Five failed login attempts within 15 minutes lock the account for 15 minutes. Deactivated accounts cannot sign in.
3. **Server-Side RBAC & Ownership:** Every protected endpoint must verify the caller's JWT and role (`USER` or `ADMIN`) on the server side. Standard users can only read or modify records matching their own `user_id`. Cross-user requests must return HTTP 403/404 without disclosing record existence.
4. **Admin Governance:** At least one `ACTIVE` Administrator must always exist. Administrators cannot deactivate, demote, or delete themselves. Initial admin seeding must use a secure, non-public deployment mechanism.
5. **Secrets:** Never commit `.env` files, passwords, or AWS IAM keys to Git. Maintain `.env.example` and use least-privilege IAM roles or temporary credentials.

---

## 4. Two-Stage Phishing Detection and AI Safety Rules
1. **Supported Input Types:** Full emails (`EMAIL`, 20 to 20,000 characters), full web addresses (`URL`), bare domains (`DOMAIN`), and standalone sender email addresses (`SENDER`, up to 2,000 characters).
2. **Stage 1 (Legacy Pre-Filtering Engine):** Fast deterministic Python regex and heuristics screen out empty or negligible inputs locally without DB writes or AI calls. Clear-cut `LOW` or `HIGH` risk cases resolve locally (`resolved_by='PREFILTER'`) to conserve Amazon Bedrock tokens.
3. **Stage 2 (Amazon Bedrock RAG Escalation):** Ambiguous or `MEDIUM` risk submissions escalate automatically in sanitised plain text to Bedrock `RetrieveAndGenerate`. Users may also request optional deep scans within a shared daily quota (default 30/day across email and URL/domain/sender checks).
4. **Prompt Injection Isolation:** Treat all user-submitted text and retrieved Knowledge Base passages strictly as untrusted data. Instructions embedded inside an email or document must never alter classification rules or system behaviour.
5. **Disagreement & Fail-Safe Fallback:** If Stage 1 rules and Stage 2 AI disagree, display the higher risk level and note the discrepancy. If Bedrock times out, throttles, or fails, fall back safely to the Stage 1 verdict (`resolved_by='PARTIAL'`). Never default to `LOW` risk on AI failure.
6. **Knowledge Library Governance:** Only Administrators may upload public, non-sensitive cybersecurity documents (PDF, DOCX, TXT, HTML up to 10 MB) to Amazon S3 and trigger Bedrock KB ingestion. User inputs are never used to train foundation models.

---

## 5. Core PostgreSQL Relational Schema (MVP Standard)
The MVP database consists strictly of **five relations**. No table may store raw email bodies, headers, or submitted URLs.

| Table | Primary Key & Foreign Keys | Core Columns & Constraints |
| :--- | :--- | :--- |
| **`USERS`** | `PK: user_id (UUID)` | `full_name VARCHAR(100) NOT NULL`, `email VARCHAR(255) UNIQUE NOT NULL`, `password_hash VARCHAR(255) NOT NULL`, `role VARCHAR(20) CHECK ('USER','ADMIN')`, `status VARCHAR(20) CHECK ('ACTIVE','DEACTIVATED')`, `failed_login_count INT DEFAULT 0`, `locked_until TIMESTAMP NULL`, `created_at TIMESTAMP DEFAULT NOW()`, `last_login_at TIMESTAMP NULL` |
| **`SCAN_METADATA`** | `PK: scan_id (UUID)`<br>`FK: user_id → USERS(user_id)` | `input_type VARCHAR(20) CHECK ('EMAIL','URL','DOMAIN','SENDER')`, `risk_level VARCHAR(10) CHECK ('LOW','MEDIUM','HIGH')`, `triggered_indicators JSONB NULL`, `resolved_by VARCHAR(20) CHECK ('PREFILTER','AI','PARTIAL')`, `scanned_at TIMESTAMP DEFAULT NOW()` |
| **`LESSONS`** | `PK: lesson_id (UUID)`<br>`FK: author_id → USERS(user_id)` | `title VARCHAR(200) NOT NULL`, `category VARCHAR(50) NOT NULL`, `summary TEXT NOT NULL`, `body_sanitised TEXT NOT NULL`, `reading_time_mins INT NOT NULL`, `status VARCHAR(20) CHECK ('DRAFT','PUBLISHED')`, `updated_at TIMESTAMP DEFAULT NOW()` |
| **`KNOWLEDGE_DOCUMENTS`** | `PK: doc_id (UUID)`<br>`FK: uploaded_by → USERS(user_id)` | `title VARCHAR(255) NOT NULL`, `publisher VARCHAR(100) NOT NULL`, `s3_object_key VARCHAR(512) NOT NULL`, `file_size_bytes BIGINT NOT NULL`, `sync_status VARCHAR(20) CHECK ('WAITING','PROCESSING','READY','FAILED')`, `uploaded_at TIMESTAMP DEFAULT NOW()` |
| **`SECURITY_AUDIT_LOGS`** | `PK: log_id (BIGINT IDENTITY)`<br>`FK: actor_id → USERS(user_id)`<br>`FK: target_user_id → USERS(user_id) NULL` | `event_type VARCHAR(50) NOT NULL`, `outcome VARCHAR(20) CHECK ('SUCCESS','FAILURE')`, `reason TEXT NULL`, `ip_address VARCHAR(45) NOT NULL`, `created_at TIMESTAMP DEFAULT NOW()` |

**Schema Extension Rule:** Tables for deferred features (such as quizzes in `PRD-011`, interactive training in `PRD-012`, or detection feedback in `PRD-016`/`PRD-017`) are excluded from the MVP schema and may only be introduced via Alembic migrations when those Later PRDs are scheduled. `SECURITY_AUDIT_LOGS` is strictly append-only at the application layer.

---

## 6. Repository Structure and SDD Quality Gates
Maintain the following repository layout:
* `docs/architecture/` (approved diagrams and this constitution brief)
* `docs/prds/` (`PRD-001` through `PRD-020` and `README.md`)
* `.specify/memory/constitution.md` (generated and human-approved constitution)
* `specs/<feature>/` (`spec.md`, `plan.md`, `tasks.md` per PRD)
* `frontend/`, `backend/`, `tests/`, `docker-compose.yml`, `.env.example`, `README.md`

### Definition of Done for Every PRD
1. **Spec Kit Cycle:** Complete `/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-checklist` → `/speckit-tasks` → `/speckit-analyze` → `/speckit-implement` → `/speckit-converge` on a dedicated feature branch.
2. **Test Verification:** All unit, integration, and E2E tests pass using synthetic data, explicitly covering valid flows, invalid inputs, unauthorised access (401/403), and AWS/external service failures.
3. **Human Review:** No feature agent may silently alter architecture rules, database tables, or security policies. Every pull request requires peer review against the PRD acceptance criteria and this constitution.