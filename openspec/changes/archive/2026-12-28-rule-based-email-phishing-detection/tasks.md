# Tasks

## 1. Persistence

- [x] 1.1 Add the owned detection-result model with non-sensitive scan metadata only and an additive Alembic migration; verify the migration applies, schema parity passes, and no submitted email content can be stored.

## 2. Rule engine

- [x] 2.1 Implement deterministic rules, fixed weights, and risk bands for the six prototype signals; verify pytest covers each signal, score boundaries, repeatability, and that no URL is fetched.

## 3. API

- [x] 3.1 Add authenticated check and owner-scoped metadata-only history endpoints; verify pytest covers metadata persistence, cross-user isolation, validation, and absence of submitted content from logs.

## 4. React experience

- [x] 4.1 Add the signed-in email-check page and dashboard entry with score, verdict, reasons, advice, and automated-check disclaimer; verify frontend tests cover submission, result rendering, and metadata-only history.