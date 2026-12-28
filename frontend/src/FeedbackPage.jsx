import { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || `http://${window.location.hostname}:8000`;

export default function FeedbackPage({ user, feedbackId, onBack, onOpenFeedback, onSignOut }) {
  const [items, setItems] = useState([]);
  const [detail, setDetail] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    const url = feedbackId ? `${API_BASE}/feedback/${feedbackId}` : `${API_BASE}/feedback`;
    fetch(url, { credentials: "include", cache: "no-store" })
      .then(async (response) => ({ response, result: await response.json() }))
      .then(({ response, result }) => {
        if (!active) return;
        if (!response.ok) throw new Error(result.detail || "Unable to load feedback.");
        if (feedbackId) setDetail(result);
        else setItems(result.items || []);
      })
      .catch((failure) => { if (active) setError(failure.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [feedbackId]);

  function statusLabel(status) {
    if (status === "SUBMITTED") return "Submitted";
    if (status === "IN_REVIEW") return "In review";
    return "Resolved";
  }

  return (
    <main className="workspace-shell">
      <header className="workspace-header">
        <button className="workspace-brand workspace-brand-button" type="button" onClick={onBack} aria-label="Return to dashboard">
          <span className="brand-mark" aria-hidden="true">I</span>
          <span>ICT301 <span className="brand-divider">/</span> FEEDBACK</span>
        </button>
        <div className="workspace-user">
          <span className="workspace-email">{user.email}</span>
          <button className="outline-button" type="button" onClick={onSignOut}>Sign out</button>
        </div>
      </header>
      <section className="workspace-content feedback-page" aria-labelledby="feedback-title">
        {loading && <p role="status">Loading feedback…</p>}
        {error && <p role="alert" className="form-error">{error}</p>}
        {feedbackId ? (
          detail && (
            <>
              <button className="back-button" type="button" onClick={() => onOpenFeedback(null)}>← My feedback</button>
              <p className="form-kicker">REPORT DETAILS</p>
              <h1 id="feedback-title">{detail.preview}</h1>
              <p>Status: <strong>{statusLabel(detail.status)}</strong></p>
              {detail.status === "RESOLVED" && (
                <>
                  <p>Outcome: {detail.outcome || "No outcome recorded"}</p>
                  {detail.admin_note && <p>Admin note: {detail.admin_note}</p>}
                </>
              )}
              <h2>Comments</h2>
              {detail.comments?.length ? (
                <ul>{detail.comments.map((comment) => <li key={comment.id}>{comment.text}</li>)}</ul>
              ) : <p>No comments have been added.</p>}
            </>
          )
        ) : (
          <>
            <p className="form-kicker">YOUR REPORTS</p>
            <h1 id="feedback-title">My feedback</h1>
            {!loading && items.length === 0 && <p>No feedback reports yet.</p>}
            <ul className="feedback-list">
              {items.map((item) => (
                <li key={item.id}>
                  <button type="button" onClick={() => onOpenFeedback(item.id)}>
                    <strong>{item.preview}</strong>
                    <span>{item.reason.replaceAll("_", " ").toLowerCase()}</span>
                    <span className={`feedback-status status-${item.status.toLowerCase().replace("_", "-")}`}>{statusLabel(item.status)}</span>
                    {item.status === "RESOLVED" && <small>Outcome: {item.outcome || "Not recorded"} · {item.admin_note || "No admin note"}</small>}
                  </button>
                </li>
              ))}
            </ul>
          </>
        )}
      </section>
      <footer className="workspace-footer">PRIVATE BY DESIGN <span /> ICT301 · 2026</footer>
    </main>
  );
}
