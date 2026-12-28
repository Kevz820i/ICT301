# Tasks

## 1. Data model and audit foundation

- [x] 1.1 Add knowledge-document persistence and structured safe audit details with an Alembic migration; verify model, migration, and audit metadata behavior with `cd backend && PYTHONPATH=. pytest tests/test_knowledge_document_model.py tests/test_knowledge_audit.py`.

## 2. Validation and local provider

- [x] 2.1 Implement pre-storage validation for the public-guidance attestation, title/publisher, PDF/DOCX/TXT/HTML structure, empty files, the 10,000,000-byte limit, and content duplicates; add the provider interface and local filesystem fake; verify boundary, rejection-before-storage, extraction, and fake lifecycle cases with `cd backend && PYTHONPATH=. pytest tests/test_knowledge_document_validation.py tests/test_knowledge_base_local_provider.py`.

## 3. AWS provider

- [x] 3.1 Implement the explicitly configured S3 and Bedrock Knowledge Bases adapter using the standard AWS credential chain; verify upload, sync/status, retrieval, and removal behavior with mocked AWS clients and `cd backend && PYTHONPATH=. pytest tests/test_knowledge_base_aws_provider.py tests/test_knowledge_base_local_provider.py` (no AWS calls or credentials).

## 4. Upload and library API

- [x] 4.1 Add administrator-only upload and list APIs using the existing auth/CSRF patterns, `WAITING` initial status, safe audit events for accepted and rejected submissions, and metadata-only responses; verify role refusals, validation-before-storage, duplicates, audit contents, and listed fields with `cd backend && PYTHONPATH=. pytest tests/test_knowledge_base_upload_api.py` (no AWS calls or credentials).

## 5. Processing, retry, and removal API

- [x] 5.1 Add explicit sync, status refresh, failed-document retry, confirmed removal, and trusted-passage retrieval operations; verify `WAITING` → `PROCESSING` → `READY`/`FAILED`, clear failures, removal, and audit outcomes using the local fake with `cd backend && PYTHONPATH=. pytest tests/test_knowledge_base_lifecycle_api.py tests/test_knowledge_base_local_provider.py` (no AWS calls or credentials).

## 6. Administrator library UI

- [x] 6.1 Add an administrator-only knowledge-library route and dashboard entry with upload, metadata/status listing, deliberate sync, retry, and removal confirmation; verify loading, validation/provider errors, and action flows with `cd frontend && npm test`.

## 7. Terraform and configuration

- [x] 7.1 Add Terraform for the private source S3 bucket, S3 Vectors bucket/index, Bedrock knowledge base/data source, and least-privilege IAM roles; add placeholder-only environment settings and ignore local data/state files; verify with `terraform fmt -check` and `terraform validate` only—do not run `terraform apply` or `terraform destroy`.
