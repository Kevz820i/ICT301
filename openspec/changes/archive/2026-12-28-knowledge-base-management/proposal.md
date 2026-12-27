# Proposal

## Why

AI phishing explanations need current, authoritative cybersecurity guidance rather than unsupported model memory. Administrators need a controlled way to curate public documents, track their readiness for AI retrieval, and remove them when they are no longer appropriate.

## What Changes

- Add an administrator-only knowledge library for public cybersecurity guidance, with clear refusal for non-administrators.
- Accept only PDF, DOCX, TXT, and HTML files up to 10 MB, with required title and publisher; reject empty files and duplicates before storage.
- Track documents through `WAITING`, `PROCESSING`, `READY`, and `FAILED`, with deliberate sync, retry, and removal actions.
- Audit every upload, sync/retry, and removal without recording document content.
- Isolate S3 storage and Bedrock knowledge-base synchronization behind an adapter, with a local fake for development and tests.
- Add Terraform definitions for the document bucket, S3 Vectors-backed Bedrock knowledge base, and least-privilege IAM roles. Do not apply infrastructure as part of this change.

## Capabilities

### New Capabilities

- `knowledge-base-management`: Administrator curation, validation, processing lifecycle, auditability, and availability of trusted public guidance.

### Modified Capabilities

None.

## Impact

Adds backend document-management APIs, persistence and migrations, an administrator library UI, local/AWS knowledge-base adapters, focused tests, and Terraform files. Reuses the existing administrator authentication and security-audit patterns. The selected vector store is S3 Vectors; planning assumes low-volume use and records an approximate cost in the design. Development and tests use the local fake and require neither AWS credentials nor paid services. No real secrets are added to the repository.
