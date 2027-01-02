# Quickstart: Validate the Fixes

## Automated

```powershell
cd backend
python -m pytest -q
cd ..\frontend
npm test
npm run build
```

New backend cases live in `backend/tests/test_stage1_qa_cases.py`.

## Manual

Restart the backend first so it is not serving old rules.

| Check | Input | Expected |
| :--- | :--- | :--- |
| Link | `http://mygov.gov.au@login.verify-account.mygov-portal.xyz/auth?id=<script>alert(1)</script>` | URL, 100, High, resolved locally, defanged |
| Link | `commonwealthbank-alerts.xyz` | DOMAIN, 55, Medium, AI review |
| Link | `ato-refunds@gov-au-portal.info` | SENDER, 55, Medium, AI review |
| Link | `https://my.gov.au/` | 0, Low, no warnings |
| Link | `http://89.23.113.52:81/invoice124.pdf.url` | URL, 90, High, resolved locally |
| Email | "Act now. Your account will be suspended." | 30, Medium, two warnings, Escalated to AI |
| Email | "Please act now; this offer expires today." | 15, Low, cautionary advice |
| Email | `TC-005-A` to `TC-005-C` fields from [test-payloads.md](./test-payloads.md) | 100, 100, 0; all resolved locally |

See [the contract](./contracts/detection-api.md) for response fields.
