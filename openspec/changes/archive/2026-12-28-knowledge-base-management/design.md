# Design

## Context

See [proposal.md](./proposal.md) for motivation and [the capability spec](./specs/knowledge-base-management/spec.md) for required behavior. The backend uses FastAPI, SQLAlchemy, and Alembic; backend tests use temporary SQLite databases. The frontend uses React/Vite and Vitest.

`get_current_user` already enforces active accounts and administrator two-step setup; the existing admin-reset route adds an explicit role/session check. `record_security_event` and `SecurityAuditLog` provide the audit path, but the current audit model has no structured document metadata. There is no existing Terraform layout. Local development must remain the default and must not contact AWS.

## Goals / Non-Goals

**Goals:**
- Validate public documents before creating a database record or storing content.
- Keep document metadata and lifecycle state in PostgreSQL, with public document bytes in the configured provider.
- Make AWS storage and synchronization replaceable by a local implementation.
- Keep audit events useful while excluding document bytes and credentials.
- Provide deployable Terraform definitions and a cost estimate without provisioning resources.

**Non-Goals:**
- Implement PRD-007 AI analysis or PRD-013 features; expose only the trusted-guidance retrieval boundary needed by downstream consumers.
- Collect documents from the internet, render original documents for end users, or maintain document versions.
- Run `terraform apply` or `terraform destroy`, or place AWS credentials in the repository.

## Decisions

### Document intake and persistence

Require an explicit administrator attestation that the file is public cybersecurity guidance. Validate title and publisher, supported content type, non-empty content, the 10 MB limit, and a SHA-256 duplicate check before object storage or document-row creation. Interpret 10 MB as 10,000,000 bytes and test both the accepted limit and the first rejected byte. Validate the actual file signature/structure rather than trusting the submitted filename or MIME type.

Store only accepted public documents in the knowledge-document store. Keep their metadata, content hash, opaque object key, uploader, upload time, status, and safe failure detail in PostgreSQL; do not store document bytes in the database or expose them through the library API. Extract PDF/DOCX/TXT/HTML text for indexing with bounded parsing; HTML is parsed as text and never rendered or executed. Use an opaque generated object key rather than the original filename.

If a provider upload succeeds but the database transaction fails, issue a compensating provider removal and surface the failure. Rejected files create no document row or content object; their audit event contains only safe fields and a reason code.

### Authorization, API, and audit

Use `get_current_user` plus an explicit administrator-role dependency for every library route; retain CSRF protection on mutations. This reuses active-account and two-step checks while avoiding the current inline-only role-check pattern. Keep endpoints limited to list, upload, request processing, retry, status refresh, and confirmed removal. The upload/list responses contain descriptive metadata and status only, never document content.

The UI asks for removal confirmation, and the mutation request must also carry an explicit confirmation value so the API enforces the same guard. Processing is an explicit administrator action, not an automatic upload side effect.

Extend `SecurityAuditLog` with structured safe details and extend `record_security_event` to accept them. Record each upload submission and sync/retry/removal request, including validation, authorization, provider, and database failures where an actor/request is available. Include the actor, action, outcome, document identifier, title, publisher, file size, status, and bounded reason code as applicable; never include file bytes, extracted text, credentials, or arbitrary provider responses. Use a database migration. Audit attempts before external mutations and update the outcome when the operation finishes; use compensating cleanup and idempotent provider operations to handle failures across the database/object-store boundary.

### Processing and provider boundary

Define a small provider interface for storing and removing an object, starting synchronization, reading synchronization status, and retrieving ready passages. A document starts as `WAITING`; an explicit sync or retry changes it to `PROCESSING`; provider completion maps to `READY` or `FAILED` with a safe, actionable failure detail. Persist the provider job identifier, and refresh its status through the provider interface so state survives backend restarts. Retry is allowed for `FAILED` documents only. Removal deletes the source object and corresponding knowledge-base content before deleting the active document record; on provider failure, keep the record and surface an error for retry.

The default local provider stores accepted files under an ignored local-data directory and simulates sync/status without network access; tests inject a temporary directory and deterministic success/failure results. The AWS provider uses the AWS SDK for S3 and Bedrock Knowledge Bases, selected only by explicit configuration. It uses the standard AWS credential chain/attached IAM role, never static credentials from source or `.env.example`. Missing AWS configuration must produce a visible error, not silently fall back to the fake. AWS adapter tests use stubs/mocks and make no AWS requests.

### AWS infrastructure and cost

Put Terraform under `infra/knowledge-base/`. Define a private, encrypted source S3 bucket with public access blocked, an S3 Vectors bucket/index, the Bedrock knowledge base and S3 data source, and least-privilege service/application IAM permissions. Make region, account-specific resource names, and the embedding model ARN variables. Keep `.env.example` values as placeholders, default the application to the local fake, and ignore local document data and Terraform state/variable files. Terraform validation may run, but this change never runs `terraform apply` or `terraform destroy`.

The selected vector store is **S3 Vectors**. Approximate USD estimate, using published us-east-1 rates and assuming 10 MB of source files, a 0.1 GB vector index, 1,000 retrieval queries/month, and no full re-index each month:

- Vector storage: 0.1 GB × $0.06/GB-month = about **$0.006/month**.
- Query request fee: 1,000 × $2.50/million = about **$0.0025/month**, plus small usage-based scan/returned-data charges.
- Source S3 storage: about **$0.001/month or less** at this size.
- A full 0.1 GB vector write is about **$0.02 per full ingestion**; recurring writes depend on changed content.

The estimated baseline is therefore about **$0.01/month before variable Bedrock embedding/parser/model charges**; it is not a complete bill estimate. See [Amazon S3 pricing](https://aws.amazon.com/s3/pricing/). The estimate is illustrative, not a price guarantee. S3 Vectors is chosen for low idle cost; the trade-off is semantic search rather than hybrid search. Aurora pgvector was considered for relational integration but has variable database compute/storage, while OpenSearch Serverless Classic can have a much higher always-on minimum.

### Migration and rollback

Add an Alembic migration for knowledge-document metadata and structured audit details. Deploy with the local provider as the default, then configure the AWS provider only after the infrastructure is separately reviewed and provisioned. Revert application code with a reversible schema migration; do not drop document rows or source objects as an automatic rollback. Infrastructure creation and removal remain explicit operator actions outside this change.

## Risks / Trade-offs

- **[Publicness cannot be proven from a file extension]** → Require an administrator attestation, verify supported file structure, and limit access to administrators.
- **[Malformed or resource-intensive files can fail parsing]** → Enforce the byte ceiling before parsing, use bounded parsers, return a safe failure detail, and retain the option to retry or remove.
- **[PostgreSQL and object storage cannot share a transaction]** → Use idempotent provider operations, audit the attempt/outcome, and compensate for orphaned objects.
- **[AWS costs can exceed the baseline estimate]** → Keep processing deliberate, use the local fake by default, state assumptions, and do not apply Terraform in this change.
- **[S3 Vectors does not provide hybrid search]** → Record the selected semantic-search trade-off; revisit only if downstream retrieval requirements change.
