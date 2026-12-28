import { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || `http://${window.location.hostname}:8000`;

function csrfToken() {
  const cookie = document.cookie.split("; ").find((item) => item.startsWith("ict301_csrf="));
  return cookie ? decodeURIComponent(cookie.slice("ict301_csrf=".length)) : "";
}

function adviceFor(riskLevel) {
  if (riskLevel === "High risk") {
    return "Do not click links or reply. Contact the organization using a trusted phone number or website.";
  }
  if (riskLevel === "Medium risk") {
    return "Pause before acting. Verify the request through a separate, trusted channel.";
  }
  return "No configured warning signs were found. Verify unexpected requests independently.";
}

function riskTone(riskLevel) {
  if (riskLevel === "High risk") return "high";
  if (riskLevel === "Medium risk") return "medium";
  return "low";
}

export default function EmailCheckPage({ user, onBack, onSignOut, onSessionExpired }) {
  const [emailText, setEmailText] = useState("");
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    fetch(`${API_BASE}/detection/email-checks`, {
      credentials: "include",
      cache: "no-store",
    })
      .then(async (response) => {
        const data = await response.json();
        if (!response.ok) {
          if (response.status === 401) onSessionExpired();
          throw new Error("Unable to load recent checks.");
        }
        return data;
      })
      .then((data) => {
        if (active) setHistory(data.items);
      })
      .catch(() => {
        if (active) setHistoryError("Unable to load recent checks. Try again later.");
      })
      .finally(() => {
        if (active) setHistoryLoading(false);
      });
    return () => { active = false; };
  }, []);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setResult(null);
    setBusy(true);
    try {
      const response = await fetch(`${API_BASE}/detection/email-check`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrfToken() },
        body: JSON.stringify({ email_text: emailText }),
      });
      const data = await response.json();
      if (response.status === 401) {
        onSessionExpired();
        return;
      }
      if (!response.ok) {
        setError(response.status === 422 ? "Enter between 20 and 20,000 characters." : "Unable to check this email. Try again.");
        return;
      }
      setResult(data);
      setEmailText("");
      setHistory((current) => [
        {
          id: data.id,
          created_at: data.created_at,
          score: data.score,
          risk_level: data.risk_level,
          warning_signs: data.findings.map((finding) => finding.warning_sign),
          result_source: data.result_source,
        },
        ...current.filter((item) => item.id !== data.id),
      ]);
    } catch {
      setError("The email-check service is unavailable. Try again shortly.");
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

      <section className="workspace-content" aria-labelledby="email-check-title">
        <button className="text-button" type="button" onClick={onBack}>← Dashboard</button>
        <p className="form-kicker">EMAIL SAFETY</p>
        <h1 id="email-check-title">Check an email</h1>
        <p className="workspace-lede">Paste a suspicious message for a quick, explainable first check.</p>

        <p className="email-privacy-note">
          Your message is processed for this check and then discarded. Only scan time, risk, warning-sign names,
          and result source are retained.
        </p>

        <form className="email-check-form" onSubmit={submit}>
          <label htmlFor="email-text">Email message</label>
          <textarea
            id="email-text"
            name="email_text"
            required
            minLength={20}
            maxLength={20000}
            rows={10}
            value={emailText}
            onChange={(event) => setEmailText(event.target.value)}
            placeholder="Paste the email text here"
          />
          <div className="email-input-meta">
            <span>20–20,000 characters</span>
            <span>{emailText.length.toLocaleString()} / 20,000</span>
          </div>
          {error && <p className="form-error" role="alert">{error}</p>}
          <button className="submit-button" type="submit" disabled={busy}>
            <span>{busy ? "Checking…" : "Check email"}</span>
            <span className="button-arrow" aria-hidden="true">↗</span>
          </button>
        </form>

        {result && (
          <section className={`email-result risk-${riskTone(result.risk_level)}`} aria-labelledby="analysis-result-title" aria-live="polite">
            <p className="form-kicker">RULE-BASED RESULT</p>
            <h2 id="analysis-result-title">Analysis result</h2>
            <div className="email-result-score">
              <strong>{result.score}<span>/100</span></strong>
              <span className="risk-badge">{result.risk_level}</span>
            </div>
            <h3>Warning signs</h3>
            {result.findings.length > 0 ? (
              <ul className="email-findings">
                {result.findings.map((finding) => (
                  <li key={finding.warning_sign}>
                    <span>{finding.explanation}</span>
                    <code>{finding.warning_sign}</code>
                  </li>
                ))}
              </ul>
            ) : (
              <p>No configured warning signs were found.</p>
            )}
            <p className="email-advice">{adviceFor(result.risk_level)}</p>
            {result.lesson_links?.length > 0 && (
              <div className="email-learn-more">
                <h3>Learn more</h3>
                <ul>
                  {result.lesson_links.map((lesson) => (
                    <li key={lesson.id}>
                      <a href={lesson.link}>{lesson.title}</a>
                      {lesson.read ? " (read)" : ""}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            <p className="email-disclaimer">Automated checks can be wrong. Treat this result as guidance, not a guarantee.</p>
            <p className="email-source">Result source: {result.result_source}</p>
          </section>
        )}

        <section className="email-history" aria-labelledby="email-history-title">
          <div className="workspace-section-heading">
            <h2 id="email-history-title">Recent checks</h2>
            <span>{history.length.toString().padStart(2, "0")}</span>
          </div>
          {historyLoading && <p role="status">Loading recent checks…</p>}
          {historyError && <p role="alert">{historyError}</p>}
          {!historyLoading && !historyError && history.length === 0 && <p>No checks yet.</p>}
          {history.length > 0 && (
            <ul className="email-history-list">
              {history.map((item) => (
                <li key={item.id}>
                  <div className={`email-history-risk risk-${riskTone(item.risk_level)}`}>
                    <strong>{item.risk_level}</strong>
                    <span>{item.score}/100</span>
                  </div>
                  <time dateTime={item.created_at}>{new Date(item.created_at).toLocaleString()}</time>
                  <p>
                    Warning signs: {item.warning_signs.length > 0 ? item.warning_signs.join(", ") : "None detected"}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </section>
      </section>

      <footer className="workspace-footer">PRIVATE BY DESIGN <span /> ICT301 · 2026</footer>
    </main>
  );
}
