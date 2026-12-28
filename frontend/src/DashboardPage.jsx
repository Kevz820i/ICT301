export default function DashboardPage({ user, onOpenSecurity, onOpenEmailCheck, onOpenURLDomainSenderCheck, onOpenKnowledgeLibrary, onOpenLearningCentre, onOpenLearningEditor, onOpenQuizzes, onOpenQuizEditor, onOpenHistory, onSignOut, error }) {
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

        <div className="workspace-section-heading"><h2>Email security</h2><span>02</span></div>
        <button className="workspace-row" type="button" onClick={onOpenEmailCheck}>
          <span>
            <strong>Check an email</strong>
            <small>Get a private, rule-based phishing assessment</small>
          </span>
          <span className="row-arrow" aria-hidden="true">↗</span>
        </button>

        <button className="workspace-row" type="button" onClick={onOpenURLDomainSenderCheck}>
          <span>
            <strong>Check a link, domain, or sender</strong>
            <small>Inspect suspicious addresses without opening them</small>
          </span>
          <span className="row-arrow" aria-hidden="true">↗</span>
        </button>
        <button className="workspace-row" type="button" onClick={onOpenHistory}>
          <span>
            <strong>My history</strong>
            <small>Review your private phishing check history</small>
          </span>
          <span className="row-arrow" aria-hidden="true">↗</span>
        </button>

        <div className="workspace-section-heading"><h2>Learning</h2><span>03</span></div>
        <button className="workspace-row" type="button" onClick={onOpenLearningCentre}>
          <span>
            <strong>Cybersecurity Learning Centre</strong>
            <small>Read short plain-English lessons</small>
          </span>
          <span className="row-arrow" aria-hidden="true">↗</span>
        </button>
        <button className="workspace-row" type="button" onClick={onOpenQuizzes}>
          <span>
            <strong>Cybersecurity quizzes</strong>
            <small>Practise with short topic quizzes</small>
          </span>
          <span className="row-arrow" aria-hidden="true">↗</span>
        </button>

        {user.role === "admin" && (
          <>
            <div className="workspace-section-heading"><h2>Administration</h2><span>03</span></div>
            <button className="workspace-row" type="button" onClick={onOpenKnowledgeLibrary}>
              <span>
                <strong>Manage knowledge library</strong>
                <small>Curate public cybersecurity guidance</small>
              </span>
              <span className="row-arrow" aria-hidden="true">↗</span>
            </button>
            <button className="workspace-row" type="button" onClick={onOpenLearningEditor}>
              <span>
                <strong>Manage learning lessons</strong>
                <small>Create, preview, publish, and update lessons</small>
              </span>
              <span className="row-arrow" aria-hidden="true">↗</span>
            </button>
            <button className="workspace-row" type="button" onClick={onOpenQuizEditor}>
              <span>
                <strong>Manage quizzes</strong>
                <small>Create, preview, publish, and update quizzes</small>
              </span>
              <span className="row-arrow" aria-hidden="true">↗</span>
            </button>
          </>
        )}
      </section>

      <footer className="workspace-footer">PRIVATE BY DESIGN <span /> ICT301 · 2026</footer>
    </main>
  );
}