import { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || `http://${window.location.hostname}:8000`;

export default function DashboardPage({ user, onOpenProfile, onOpenSecurity, onOpenEmailCheck, onOpenURLDomainSenderCheck, onOpenKnowledgeLibrary, onOpenLearningCentre, onOpenLearningEditor, onOpenQuizzes, onOpenQuizEditor, onOpenHistory, onOpenFeedback, onOpenLesson, onOpenQuiz, onSignOut, error }) {
  const [dashboard, setDashboard] = useState(null);
  const [dashboardLoading, setDashboardLoading] = useState(true);
  const [dashboardError, setDashboardError] = useState("");

  useEffect(() => {
    let active = true;
    fetch(`${API_BASE}/dashboard`, { credentials: "include", cache: "no-store" })
      .then(async (response) => ({ response, result: await response.json() }))
      .then(({ response, result }) => {
        if (!active) return;
        if (!response.ok) throw new Error(result.detail || "Unable to load dashboard.");
        setDashboard(result);
      })
      .catch((failure) => { if (active) setDashboardError(failure.message); })
      .finally(() => { if (active) setDashboardLoading(false); });
    return () => { active = false; };
  }, []);

  const totals = dashboard?.totals;
  const training = dashboard?.training;
  const riskByMonth = dashboard?.risk_by_month || [];
  const recentChecks = dashboard?.recent_checks || [];
  const suggestion = dashboard?.suggested_next_step;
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
        {dashboardLoading && <p role="status">Loading dashboard…</p>}
        {dashboardError && <p role="alert" className="form-error">{dashboardError}</p>}

        {dashboard && dashboard.is_new_user && (
          <section className="dashboard-welcome" aria-labelledby="welcome-title">
            <h2 id="welcome-title">Welcome to your cybersecurity dashboard</h2>
            <p>Start with one small step. You can check a message, learn a topic, or protect your sign-in.</p>
            <div className="dashboard-actions">
              <button className="primary-button" type="button" onClick={onOpenEmailCheck}>Check an email</button>
              <button className="outline-button" type="button" onClick={onOpenLearningCentre}>Read a lesson</button>
              <button className="outline-button" type="button" onClick={onOpenSecurity}>Turn on two-step verification</button>
            </div>
          </section>
        )}

        {dashboard && (
          <>
            <div className="dashboard-totals" aria-label="Personal check totals">
              <article><strong>{totals?.total_checks ?? 0}</strong><span>Total checks</span></article>
              <article><strong>{totals?.high_risk_checks ?? 0}</strong><span>High risk</span></article>
              <article><strong>{totals?.checks_this_month ?? 0}</strong><span>This month</span></article>
              {training?.lessons_read != null && <article><strong>{training.lessons_read}</strong><span>Lessons read</span></article>}
              {training?.average_quiz_score != null && <article><strong>{training.average_quiz_score}%</strong><span>Average quiz score</span></article>}
            </div>

            {suggestion && (
              <section className="dashboard-suggestion" aria-labelledby="suggestion-title">
                <p className="form-kicker">SUGGESTED NEXT STEP</p>
                <h2 id="suggestion-title">{suggestion.title}</h2>
                <p>{suggestion.reason}</p>
                <button
                  className="primary-button"
                  type="button"
                  onClick={() => {
                    if (suggestion.link === "/settings/security") onOpenSecurity();
                    else if (suggestion.link === "/email-check") onOpenEmailCheck();
                    else if (suggestion.link.startsWith("/learning-centre/lessons/")) {
                      onOpenLesson?.(suggestion.link);
                    } else if (suggestion.link.startsWith("/quizzes/")) {
                      onOpenQuiz?.(suggestion.link);
                    }
                  }}
                >
                  Open suggestion
                </button>
              </section>
            )}

            <section className="dashboard-trend" aria-labelledby="trend-title">
              <div className="workspace-section-heading"><h2 id="trend-title">Risk over 3 months</h2><span>CHART</span></div>
              <div className="risk-chart" role="img" aria-label="Risk counts for the last three months">
                {riskByMonth.map((month) => {
                  const max = Math.max(1, month["Low risk"] || 0, month["Medium risk"] || 0, month["High risk"] || 0);
                  return (
                    <div className="risk-chart-month" key={month.month}>
                      <div className="risk-chart-bars">
                        {["Low risk", "Medium risk", "High risk"].map((level) => (
                          <span
                            key={level}
                            className={`risk-chart-bar risk-${level.toLowerCase().replace(" ", "-")}`}
                            style={{ height: `${((month[level] || 0) / max) * 100}%` }}
                            aria-label={`${month.month} ${level}: ${month[level] || 0}`}
                          />
                        ))}
                      </div>
                      <small>{month.month}</small>
                    </div>
                  );
                })}
              </div>
              <table className="risk-table">
                <caption>Risk counts by month</caption>
                <thead><tr><th>Month</th><th>Low risk</th><th>Medium risk</th><th>High risk</th></tr></thead>
                <tbody>{riskByMonth.map((month) => (
                  <tr key={month.month}><th>{month.month}</th><td>{month["Low risk"] || 0}</td><td>{month["Medium risk"] || 0}</td><td>{month["High risk"] || 0}</td></tr>
                ))}</tbody>
              </table>
            </section>

            <section aria-labelledby="recent-title">
              <div className="workspace-section-heading"><h2 id="recent-title">Recent checks</h2><span>{recentChecks.length}</span></div>
              {recentChecks.length === 0 ? <p>No checks yet.</p> : (
                <ul className="dashboard-recent">
                  {recentChecks.map((check) => (
                    <li key={check.id}>
                      <a href={`/history/${check.id}`}>{check.preview}</a>
                      <span>{check.input_type} · {check.risk_level} · {new Date(check.created_at).toLocaleString()}</span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </>
        )}

        <div className="workspace-section-heading"><h2>Account</h2><span>01</span></div>
        <button className="workspace-row" type="button" onClick={onOpenProfile}>
          <span>
            <strong>My profile</strong>
            <small>View and update your name and email</small>
          </span>
          <span className="row-arrow" aria-hidden="true">↗</span>
        </button>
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
        <button className="workspace-row" type="button" onClick={onOpenFeedback}>
          <span>
            <strong>My feedback</strong>
            <small>Review your detection reports and outcomes</small>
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