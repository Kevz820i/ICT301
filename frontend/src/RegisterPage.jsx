import { useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || `http://${window.location.hostname}:8000`;
const secureConnection = window.location.protocol === "https:";

export default function RegisterPage({ onRegistered }) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const passwordRules = [
    { label: "At least one lowercase letter", valid: /[a-z]/.test(password) },
    { label: "At least one uppercase letter", valid: /[A-Z]/.test(password) },
    { label: "At least one number", valid: /[0-9]/.test(password) },
    { label: "At least one special character", valid: /[^A-Za-z0-9\s]/.test(password) },
    { label: "At least 12 characters", valid: password.length >= 12 },
  ];
  const passwordIsValid = passwordRules.every((rule) => rule.valid);
  const passwordsMatch = password.length > 0 && password === confirmPassword;

  async function submit(event) {
    event.preventDefault();
    setError("");
    if (!passwordIsValid) {
      setError("Your password does not meet all the requirements.");
      return;
    }
    if (!passwordsMatch) {
      setError("Passwords do not match.");
      return;
    }
    setBusy(true);

    try {
      const response = await fetch(`${API_BASE}/auth/register`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: name.trim(), email, password }),
      });
      const result = await response.json();

      if (!response.ok) {
        const detail = Array.isArray(result.detail)
          ? result.detail.map((item) => item.msg?.replace(/^Value error, /, "")).filter(Boolean).join(" ")
          : result.detail;
        setError(detail || "Unable to create your account. Please try again.");
        return;
      }

      if (onRegistered) onRegistered();
      else window.location.assign("/?registered=1");
    } catch {
      setError("The registration service is unavailable. Try again shortly.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-layout">
      <aside className="identity-panel" aria-label="ICT301 account registration">
        <div className="brand-lockup">
          <span className="brand-mark" aria-hidden="true">I</span>
          <span>ICT301 <span className="brand-divider">/</span> SECURITY</span>
        </div>

        <div className="identity-content register-identity-content">
          <p className="eyebrow">ACCOUNT ACCESS <span>•</span> 001</p>
          <h1>Start with<br />a safer sign-in.</h1>
          <p className="register-aside-copy">Create your account with an email address and a password you do not use elsewhere.</p>
        </div>

        <div className="panel-footer">
          <span>PRIVATE BY DESIGN</span>
          <span className="footer-rule" />
          <span>ICT301 · 2026</span>
        </div>
        <div className="panel-grid" aria-hidden="true" />
      </aside>

      <section className="form-panel" aria-labelledby="form-title">
        <div className="form-topline">
          <span>CREATE ACCOUNT</span>
          <span className="status-indicator"><i /> {secureConnection ? "CONNECTION ENCRYPTED" : "LOCAL DEV CONNECTION"}</span>
        </div>

        <div className="form-content">
          <p className="form-kicker">GET STARTED</p>
          <h2 id="form-title">Register</h2>
          <p className="form-intro">Create an account to continue to the platform.</p>

          <form onSubmit={submit}>
            <label htmlFor="register-name">Full name</label>
            <input
              id="register-name"
              name="name"
              autoComplete="name"
              maxLength={100}
              required
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
            <label htmlFor="register-email">Email address</label>
            <input
              id="register-email"
              name="email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="you@example.com"
            />
            <label htmlFor="register-password">Password</label>
            <input
              id="register-password"
              name="password"
              type="password"
              autoComplete="new-password"
              minLength={12}
              maxLength={72}
              required
              value={password}
              onChange={(event) => { setPassword(event.target.value); setError(""); }}
              placeholder="At least 12 characters"
            />
            <ul className="password-rules" aria-label="Password requirements">
              {passwordRules.map((rule) => (
                <li key={rule.label} className={rule.valid ? "rule-met" : "rule-unmet"}>
                  <span className="rule-icon" aria-hidden="true">{rule.valid ? "✓" : "×"}</span>
                  <span>{rule.label}</span>
                </li>
              ))}
            </ul>
            <label htmlFor="confirm-password">Verify password</label>
            <input
              id="confirm-password"
              name="confirmPassword"
              type="password"
              autoComplete="new-password"
              required
              value={confirmPassword}
              onChange={(event) => { setConfirmPassword(event.target.value); setError(""); }}
              placeholder="Enter your password again"
              aria-invalid={confirmPassword.length > 0 && !passwordsMatch}
              aria-describedby="password-match-status"
            />
            {confirmPassword && (
              <p id="password-match-status" className={`password-match ${passwordsMatch ? "rule-met" : "rule-unmet"}`} aria-live="polite">
                {passwordsMatch ? "Passwords match" : "Passwords do not match"}
              </p>
            )}

            {error && <p className="form-error" role="alert">{error}</p>}

            <button className="submit-button" type="submit" disabled={busy}>
              <span>{busy ? "Creating account…" : "Create account"}</span>
              <span className="button-arrow" aria-hidden="true">↗</span>
            </button>
          </form>

          <p className="auth-switch">Already registered? <a href="/">Sign in</a></p>
        </div>

        <div className="form-footer">
          <span>Your password is never shown to other users.</span>
          <span>Need help? Contact your administrator.</span>
        </div>
      </section>
    </main>
  );
}