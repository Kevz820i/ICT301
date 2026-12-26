# ICT301

## Local Authentication Prototype

Prerequisites: Docker Compose, Python 3.13+, and Node.js 20+.

1. Copy `.env.example` to `.env`. Generate a local TOTP encryption key with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` and put it in `TOTP_ENCRYPTION_KEY`.
2. Start PostgreSQL with `docker compose up -d db`.
3. In `backend/`, install dependencies with `python -m pip install -r requirements.txt`, apply migrations with `alembic upgrade head`, then run `uvicorn app.main:app --reload`.
4. In `frontend/`, run `npm install` and `npm run dev`.

To establish the first administrator, run `python -m app.bootstrap_admin` from `backend/` in a trusted local shell after applying migrations. Enter the password at the hidden prompts; do not pass it on the command line. The command refuses to create another initial administrator.

The API is available at `http://localhost:8000`; the Vite app is at `http://localhost:5173`. Registration is `POST /auth/register`. Sign-in is `POST /auth/login`; TOTP enrollment uses `POST /auth/totp/setup` and `/auth/totp/confirm`, and second-factor sign-in uses `POST /auth/totp/verify`.

Run backend tests from `backend/` with `python -m pytest`. Run frontend tests and a production build from `frontend/` with `npm test` and `npm run build`.