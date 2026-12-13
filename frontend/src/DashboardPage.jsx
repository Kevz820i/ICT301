export default function DashboardPage({ user, onOpenSecurity, onSignOut, error }) {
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

      <section className="workspace-content" aria-labelledby="dashboard-title">
        <p className="form-kicker">YOUR SPACE</p>
        <h1 id="dashboard-title">Dashboard</h1>
        <p className="workspace-lede">You’re signed in and ready to continue.</p>
        {error && <p className="form-error" role="alert">{error}</p>}

        <div className="workspace-section-heading"><h2>Account</h2><span>01</span></div>
        <button className="workspace-row" type="button" onClick={onOpenSecurity}>
          <span>
            <strong>Security settings</strong>
            <small>{user.totp_enabled ? "Two-step verification is on" : "Protect your account with an authenticator app"}</small>
          </span>
          <span className="row-arrow" aria-hidden="true">↗</span>
        </button>
      </section>

      <footer className="workspace-footer">PRIVATE BY DESIGN <span /> ICT301 · 2026</footer>
    </main>
  );
}