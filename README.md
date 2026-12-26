# ICT301

## Local Authentication Prototype

Prerequisites: Docker Compose, Python 3.13+, and Node.js 20+.

1. Copy `.env.example` to `.env`. In `backend/`, install dependencies with `python -m pip install -r requirements.txt`.
2. Generate a local key with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` and put it in `TOTP_ENCRYPTION_KEY` in the root `.env`. Keep this file private and do not commit it.
3. Start PostgreSQL with `docker compose up -d db`. In `backend/`, apply migrations with `alembic upgrade head`, then run `uvicorn app.main:app --reload`.
4. In `frontend/`, run `npm install` and `npm run dev`.

To establish the first administrator, run `python -m app.bootstrap_admin` from `backend/` in a trusted local shell after applying migrations. Enter the password at the hidden prompts; do not pass it on the command line. The command refuses to create another initial administrator.
The TOTP key is also required for sign-in throttling; keep it stable across restarts and application instances.

The API is available at `http://localhost:8000`; the Vite app is at `http://localhost:5173`. Registration is `POST /auth/register`. Sign-in is `POST /auth/login`; TOTP enrollment uses `POST /auth/totp/setup` and `/auth/totp/confirm`, and second-factor sign-in uses `POST /auth/totp/verify`.

### Deployment and recovery

- The verified prototype uses the two localhost origins above: they are different origins but the same site. The API uses `FRONTEND_ORIGIN` for browser access; `VITE_API_BASE_URL` can override the frontend API address at build time.
- Authentication endpoints share a database-backed limit of 60 requests per client IP in a rolling minute, in addition to account lockouts. Inactive IP entries are removed after a day when another authentication request arrives. The prototype uses the request's peer address; configure and verify trusted proxy handling before placing the API behind a proxy, or shared users may be limited together or client addresses may be spoofed.
- Production deployment is not yet validated. `ENVIRONMENT=production` requires a valid `TOTP_ENCRYPTION_KEY` and `COOKIE_SECURE=true`; HTTPS and a real database credential are also necessary. The current CORS and CSRF configuration still permits local development origins, so review and change that configuration and validate the chosen production topology before deployment. Strict cookies and the browser-readable CSRF cookie also require a compatible same-site arrangement.
- Keep the TOTP key stable and backed up securely outside the repository. It protects enrolled authenticator secrets and is also used for sign-in throttling. Losing or changing it makes existing authenticator secrets unreadable and changes throttle identifiers; do not generate a replacement as a routine restart or rollback step.
- After migrations, establish the first administrator using the command above and complete authenticator enrollment. Keep the one-time backup codes securely. An enrolled administrator can reset another account from Security settings after verifying the person's identity; the affected user must enroll again. If every administrator loses access, there is no built-in recovery procedure: arrange an approved operational recovery process before relying on the system.
- Before deployment, back up the database and preserve the matching key. Apply migrations before starting the new backend, then deploy the compatible frontend. For rollback, stop writes and restore a tested, consistent database backup and its matching key along with the compatible application version. Schema downgrades can discard authentication or audit data; do not run them against live data without a reviewed recovery plan.

Run backend tests from `backend/` with `python -m pytest`. Run frontend tests and a production build from `frontend/` with `npm test` and `npm run build`.