import { useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || `http://${window.location.hostname}:8000`;

function csrfToken() {
  const cookie = document.cookie.split("; ").find((item) => item.startsWith("ict301_csrf="));
  return cookie ? decodeURIComponent(cookie.slice("ict301_csrf=".length)) : "";
}

async function postAuth(path, body) {
  const response = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json", "X-CSRF-Token": csrfToken() },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(typeof result.detail === "string" ? result.detail : "Unable to update security settings.");
  return result;
}

export default function SecuritySettingsPage({ user, onBack, onSignOut, onRefreshUser }) {
  const [setup, setSetup] = useState(null);
  const [code, setCode] = useState("");
  const [backupCodes, setBackupCodes] = useState(null);
  const [showRegenerate, setShowRegenerate] = useState(false);
  const [showDisable, setShowDisable] = useState(false);
  const [password, setPassword] = useState("");
  const [disableCode, setDisableCode] = useState("");
  const [resetEmail, setResetEmail] = useState("");
  const [confirmReset, setConfirmReset] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  async function startSetup() {
    setError("");
    setBusy(true);
    try {
      setSetup(await postAuth("/auth/totp/setup"));
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  async function confirmSetup(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const result = await postAuth("/auth/totp/confirm", { code });
      setSetup(null);
      setCode("");
      setBackupCodes(result.backup_codes);
      setNotice("Two-step verification is enabled. Save these backup codes now; they will not be shown again.");
      await onRefreshUser();
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  async function regenerateCodes() {
    setError("");
    setBusy(true);
    try {
      const result = await postAuth("/auth/totp/backup-codes/regenerate");
      setBackupCodes(result.backup_codes);
      setShowRegenerate(false);
      setNotice("New backup codes created. The previous set is no longer valid.");
      await onRefreshUser();
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  async function disableTwoStep(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      await postAuth("/auth/totp/disable", { password, code: disableCode });
      setShowDisable(false);
      setPassword("");
      setDisableCode("");
      setBackupCodes(null);
      setNotice("Two-step verification is off.");
      await onRefreshUser();
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  async function resetUserVerification(event) {
    event.preventDefault();
    if (!confirmReset) {
      setConfirmReset(true);
      return;
    }
    setError("");
    setNotice("");
    setBusy(true);
    try {
      await postAuth("/auth/totp/admin-reset", { email: resetEmail.trim() });
      setResetEmail("");
      setConfirmReset(false);
      setNotice("The account must set up two-step verification again at its next sign-in.");
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="workspace-shell">
      <header className="workspace-header">
        <a className="workspace-brand" href="/dashboard" aria-label="ICT301 dashboard">
          <span className="brand-mark" aria-hidden="true">I</span>
          <span>ICT301 <span className="brand-divider">/</span> SECURITY</span>
        </a>
        <div className="workspace-user">
          <span className="workspace-email">{user.email}</span>
          <button className="outline-button" type="button" onClick={onSignOut}>Sign out</button>
        </div>
      </header>

      <section className="workspace-content" aria-labelledby="security-title">
        {!user.totp_reenrollment_required && !(user.role === "admin" && !user.totp_enabled) &&
          <button className="text-button" type="button" onClick={onBack}>← Dashboard</button>}
        <p className="form-kicker">ACCOUNT</p>
        <h1 id="security-title">Security settings</h1>
        <p className="workspace-lede">Manage your authenticator app and account recovery codes.</p>

        {error && <p className="form-error" role="alert">{error}</p>}
        {notice && <p className="form-success" role="status">{notice}</p>}

        <div className="workspace-section-heading"><h2>Two-step verification</h2><span>{user.totp_enabled ? "ON" : "OFF"}</span></div>

        {!user.totp_enabled && !setup && (
          <div className="security-panel">
            {user.totp_reenrollment_required && <p>Two-step verification was reset. Set it up again to continue.</p>}
            <p>Add a six-digit code from an authenticator app whenever you sign in.</p>
            <button className="submit-button compact-button" type="button" disabled={busy} onClick={startSetup}>
              <span>{busy ? "Preparing setup…" : "Set up authenticator"}</span><span className="button-arrow" aria-hidden="true">↗</span>
            </button>
          </div>
        )}

        {setup && (
          <div className="security-panel setup-panel">
            <h2>1. Scan this QR code</h2>
            <img className="totp-qr" src={setup.qr_code_data_url} alt="Authenticator setup QR code" />
            <p className="setup-key-label">Or enter this key in your authenticator app</p>
            <code className="setup-key">{setup.secret}</code>
            <h2>2. Enter the six-digit code</h2>
            <form onSubmit={confirmSetup}>
              <label htmlFor="setup-code">Authenticator code</label>
              <input id="setup-code" value={code} onChange={(event) => setCode(event.target.value.replace(/\s/g, ""))} inputMode="numeric" autoComplete="one-time-code" maxLength={6} pattern="[0-9]{6}" required placeholder="000 000" />
              <button className="submit-button compact-button" type="submit" disabled={busy || code.length !== 6}>
                <span>{busy ? "Verifying…" : "Confirm and enable"}</span><span className="button-arrow" aria-hidden="true">↗</span>
              </button>
            </form>
          </div>
        )}

        {user.totp_enabled && (
          <div className="security-panel">
            <div className="security-status-row">
              <span className="status-indicator"><i /> Authenticator app is active</span>
              <span>{user.backup_codes_remaining} backup codes left</span>
            </div>
            {user.backup_codes_remaining <= 2 && <p className="form-error">Two or fewer backup codes remain. Generate a new set.</p>}
            {!backupCodes && !showRegenerate && <button className="outline-button" type="button" onClick={() => setShowRegenerate(true)}>Generate new backup codes</button>}
            {showRegenerate && (
              <div className="confirm-row" role="group" aria-label="Confirm backup-code regeneration">
                <span>This invalidates every code in the current set.</span>
                <button className="outline-button" type="button" disabled={busy} onClick={() => setShowRegenerate(false)}>Cancel</button>
                <button className="danger-button" type="button" disabled={busy} onClick={regenerateCodes}>Replace codes</button>
              </div>
            )}
            {user.role === "admin" ? (
              <p className="field-note">Administrator accounts must keep two-step verification enabled.</p>
            ) : (
              <div className="danger-zone">
                {!showDisable ? (
                  <button className="text-button danger-text" type="button" onClick={() => setShowDisable(true)}>Turn off two-step verification</button>
                ) : (
                  <form onSubmit={disableTwoStep}>
                    <h3>Confirm it’s you to turn this off</h3>
                    <label htmlFor="disable-password">Password</label>
                    <input id="disable-password" type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} />
                    <label htmlFor="disable-code">Current authenticator code</label>
                    <input id="disable-code" type="text" inputMode="numeric" autoComplete="one-time-code" maxLength={6} pattern="[0-9]{6}" required value={disableCode} onChange={(event) => setDisableCode(event.target.value.replace(/\s/g, ""))} />
                    <div className="confirm-row">
                      <button className="outline-button" type="button" onClick={() => setShowDisable(false)}>Cancel</button>
                      <button className="danger-button" type="submit" disabled={busy || disableCode.length !== 6}>{busy ? "Checking…" : "Confirm and turn off"}</button>
                    </div>
                  </form>
                )}
              </div>
            )}
          </div>
        )}

        {backupCodes && (
          <div className="backup-codes-panel" aria-labelledby="backup-codes-title">
            <div className="backup-codes-heading">
              <div><p className="form-kicker">SAVE THESE NOW</p><h2 id="backup-codes-title">Your backup codes</h2></div>
              <button className="text-button" type="button" onClick={() => setBackupCodes(null)}>Hide codes</button>
            </div>
            <ol className="backup-code-grid">{backupCodes.map((backupCode) => <li key={backupCode}><code>{backupCode}</code></li>)}</ol>
          </div>
        )}

        {user.role === "admin" && user.totp_enabled && (
          <div className="security-panel">
            <h2>Reset another account’s verification</h2>
            <p>Confirm the person’s identity before resetting their verification. They will be signed out and must set it up again.</p>
            <form onSubmit={resetUserVerification}>
              <label htmlFor="reset-account-email">Account email</label>
              <input id="reset-account-email" type="email" required value={resetEmail}
                onChange={(event) => { setResetEmail(event.target.value); setConfirmReset(false); }} />
              {confirmReset && <p>Confirm the reset for {resetEmail}.</p>}
              <button className="danger-button" type="submit" disabled={busy}>
                {busy ? "Resetting…" : confirmReset ? "Confirm reset" : "Reset verification"}
              </button>
            </form>
          </div>
        )}
      </section>

      <footer className="workspace-footer">PRIVATE BY DESIGN <span /> ICT301 · 2026</footer>
    </main>
  );
}