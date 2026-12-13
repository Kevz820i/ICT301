# Tasks

## 1. Persistence

- [ ] 1.1 Add the owned detection-result model with `email_text VARCHAR(20000)` and an additive Alembic migration; verify the migration applies, schema parity passes, and oversized text cannot be stored.

## 2. Rule engine

- [ ] 2.1 Implement deterministic rules, fixed weights, and risk bands for the six prototype signals; verify pytest covers each signal, score boundaries, repeatability, and that no URL is fetched.

## 3. API

- [ ] 3.1 Add authenticated check and owner-scoped history endpoints; verify pytest covers persistence, a maximum 200-character `email_preview`, cross-user isolation, validation, and absence of submitted text from logs.

## 4. React experience

- [ ] 4.1 Add the signed-in email-check page and dashboard entry with score, verdict, reasons, advice, and automated-check disclaimer; verify frontend tests cover submission, result rendering, and short history previews.