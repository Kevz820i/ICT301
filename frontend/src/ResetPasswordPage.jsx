import { useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || `http://${window.location.hostname}:8000`;
const secureConnection = window.location.protocol === "https:";

export default function ResetPasswordPage({ onReset }) {
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [busy, setBusy] = useState(false);

  const passwordRules = [
    { label: "At least 12 characters", valid: newPassword.length >= 12 },
    { label: "Includes a lowercase letter", valid: /[a-z]/.test(newPassword) },
    { label: "Includes an uppercase letter", valid: /[A-Z]/.test(newPassword) },
    { label: "Includes a number", valid: /[0-9]/.test(newPassword) },
    { label: "Includes a special character", valid: /[^A-Za-z0-9\s]/.test(newPassword) },
  ];
  const passwordIsValid = passwordRules.every((rule) => rule.valid);
  const passwordsMatch = newPassword.length > 0 && newPassword === confirmPassword;

  async function submit(event) {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!passwordIsValid) {
      setError("Your new password does not meet all the requirements.");
      return;
    }
    if (!passwordsMatch) {
      setError("Passwords do not match.");
      return;
    }

    setBusy(true);
    try {
      const response = await fetch(`${API_BASE}/auth/reset-password`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email,
          code,
          new_password: newPassword,
          confirm_password: confirmPassword,
        }),
      });
      const result = await response.json();

      if (!response.ok) {
        const detail = Array.isArray(result.detail)
          ? result.detail.map((item) => item.msg?.replace(/^Value error, /, "")).filter(Boolean).join(" ")
          : result.detail;
        setError(detail || "Unable to reset your password.");
        return;
      }

      setSuccess(result.status || "Password reset. Sign in with your new password.");
      setNewPassword("");
      setConfirmPassword("");
      setCode("");
      if (onReset) onReset();
    } catch {
      setError("The password reset service is unavailable. Try again shortly.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-layout">
      <aside className="identity-panel" aria-label="Password recovery">
        <div className="brand-lockup">
          <span className="brand-mark" aria-hidden="true">I</span>
          <span>ICT301 <span className="brand-divider">/</span> SECURITY</span>
        </div>

        <div className="identity-content register-identity-content">
          <p className="eyebrow">ACCOUNT ACCESS <span>•</span> RESET</p>
          <h1>Recover<br />your account.</h1>
          <p className="register-aside-copy">Use a current authenticator-app code to set a new password.</p>
        </div>

        <div className="panel-footer">
          <span>PRIVATE BY DESIGN</span>
          <span className="footer-rule" />
          <span>ICT301 · 2026</span>
        </div>
        <div className="panel-grid" aria-hidden="true" />
      </aside>

      <section className="form-panel" aria-labelledby="reset-title">
        <div className="form-topline">
          <span>RESET PASSWORD</span>
          <span className="status-indicator"><i /> {secureConnection ? "CONNECTION ENCRYPTED" : "LOCAL DEV CONNECTION"}</span>
        </div>

        <div className="form-content">
          <p className="form-kicker">FORGOT PASSWORD</p>
          <h2 id="reset-title">Reset password</h2>
          <p className="form-intro">Enter your email, your six-digit authenticator code, and a new password.</p>

          <form onSubmit={submit}>
            <label htmlFor="reset-email">Email address</label>
            <input id="reset-email" type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} placeholder="you@example.com" />

            <label htmlFor="reset-code">Authenticator code</label>
            <input id="reset-code" type="text" inputMode="numeric" autoComplete="one-time-code" maxLength={12} required value={code} onChange={(event) => setCode(event.target.value.replace(/\s/g, ""))} placeholder="000 000" />

            <label htmlFor="reset-new-password">New password</label>
            <input id="reset-new-password" type="password" autoComplete="new-password" minLength={12} maxLength={72} required value={newPassword} onChange={(event) => { setNewPassword(event.target.value); setError(""); }} placeholder="At least 12 characters" />

            <ul className="password-rules" aria-label="Password requirements">
              {passwordRules.map((rule) => (
                <li key={rule.label} className={rule.valid ? "rule-met" : "rule-unmet"}>
                  <span className="rule-icon" aria-hidden="true">{rule.valid ? "✓" : "×"}</span>
                  <span>{rule.label}</span>
                </li>
              ))}
            </ul>

            <label htmlFor="reset-confirm-password">Confirm new password</label>
            <input id="reset-confirm-password" type="password" autoComplete="new-password" minLength={12} maxLength={72} required value={confirmPassword} onChange={(event) => { setConfirmPassword(event.target.value); setError(""); }} placeholder="Enter the new password again" />

            {confirmPassword && (
              <p className={`password-match ${passwordsMatch ? "rule-met" : "rule-unmet"}`} aria-live="polite">
                {passwordsMatch ? "Passwords match" : "Passwords do not match"}
              </p>
            )}
            {error && <p className="form-error" role="alert">{error}</p>}
            {success && <p className="form-success" role="status">{success}</p>}

            <button className="submit-button" type="submit" disabled={busy}>
              <span>{busy ? "Resetting…" : "Reset password"}</span>
              <span className="button-arrow" aria-hidden="true">↗</span>
            </button>
          </form>

          <p className="auth-switch"><a href="/">Back to sign in</a></p>
        </div>

        <div className="form-footer">
          <span>Use a code from your authenticator app.</span>
          <span>Never share your recovery code.</span>
        </div>
      </section>
    </main>
  );
}
