import { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || `http://${window.location.hostname}:8000`;

function csrfToken() {
  const cookie = document.cookie.split("; ").find((item) => item.startsWith("ict301_csrf="));
  return cookie ? decodeURIComponent(cookie.slice("ict301_csrf=".length)) : "";
}

export default function HistoryPage({ user, historyId, onBack, onOpenDetail, onOpenEmailCheck, onOpenURLCheck, onSignOut }) {
  const [items, setItems] = useState([]);
  const [detail, setDetail] = useState(null);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reportReason, setReportReason] = useState("");
  const [reportComment, setReportComment] = useState("");
  const [reportError, setReportError] = useState("");
  const [reportStatus, setReportStatus] = useState("");

  function currentParams() {
    return new URLSearchParams(window.location.search);
  }

  const [q, setQ] = useState(() => currentParams().get("q") || "");
  const [type, setType] = useState(() => currentParams().get("type") || "");
  const [risk, setRisk] = useState(() => currentParams().get("risk") || "");
  const [from, setFrom] = useState(() => currentParams().get("from") || "");
  const [to, setTo] = useState(() => currentParams().get("to") || "");
  const [page, setPage] = useState(() => Math.max(1, Number(currentParams().get("page") || 1)));

  function updateUrl(next = {}) {
    const params = new URLSearchParams();
    const values = { q, type, risk, from, to, page, ...next };
    Object.entries(values).forEach(([key, value]) => {
      if (value !== "" && value !== null && !(key === "page" && Number(value) === 1)) {
        params.set(key, String(value));
      }
    });
    const query = params.toString();
    window.history.replaceState({}, "", `/history${query ? `?${query}` : ""}`);
  }

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    if (historyId) {
      fetch(`${API_BASE}/history/${historyId}`, { credentials: "include", cache: "no-store" })
        .then(async (response) => ({ response, result: await response.json() }))
        .then(({ response, result }) => {
          if (!active) return;
          if (!response.ok) throw new Error(result.detail || "History result not found.");
          setDetail(result);
        })
        .catch((failure) => { if (active) setError(failure.message); })
        .finally(() => { if (active) setLoading(false); });
      return () => { active = false; };
    }

    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (type) params.set("type", type);
    if (risk) params.set("risk", risk);
    if (from) params.set("from", from);
    if (to) params.set("to", to);
    if (page > 1) params.set("page", String(page));
    const query = params.toString();
    window.history.replaceState({}, "", `/history${query ? `?${query}` : ""}`);
    fetch(`${API_BASE}/history${query ? `?${query}` : ""}`, { credentials: "include", cache: "no-store" })
      .then(async (response) => ({ response, result: await response.json() }))
      .then(({ response, result }) => {
        if (!active) return;
        if (!response.ok) throw new Error(result.detail || "Unable to load history.");
        setItems(result.items || []);
        setTotal(result.total || 0);
        setTotalPages(result.total_pages || 0);
      })
      .catch((failure) => { if (active) setError(failure.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [historyId, q, type, risk, from, to, page]);

  function clearFilters() {
    setQ("");
    setType("");
    setRisk("");
    setFrom("");
    setTo("");
    setPage(1);
    window.history.replaceState({}, "", "/history");
  }

  async function submitReport(event) {
    event.preventDefault();
    setReportError("");
    setReportStatus("");
    if (!reportReason) {
      setReportError("Choose a reason.");
      return;
    }
    try {
      const response = await fetch(`${API_BASE}/history/${historyId}/feedback`, {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": csrfToken(),
        },
        body: JSON.stringify({
          reason: reportReason,
          comment: reportComment.trim() || null,
        }),
      });
      const result = await response.json();
      if (response.status === 409) {
        setDetail((current) => ({
          ...current,
          open_feedback: true,
          open_feedback_id: result.detail?.feedback_id,
        }));
        setReportStatus("You already reported this.");
        return;
      }
      if (!response.ok) throw new Error(result.detail || "Unable to submit report.");
      setDetail((current) => ({
        ...current,
        open_feedback: true,
        open_feedback_id: result.id,
      }));
      setReportStatus("Feedback submitted.");
      setReportReason("");
      setReportComment("");
    } catch (failure) {
      setReportError(failure.message);
    }
  }

  async function addReportComment(event) {
    event.preventDefault();
    setReportError("");
    setReportStatus("");
    if (!reportComment.trim()) {
      setReportError("Enter a comment.");
      return;
    }
    if (reportComment.length > 500) {
      setReportError("Comments must be 500 characters or fewer.");
      return;
    }
    try {
      const response = await fetch(`${API_BASE}/feedback/${detail.open_feedback_id}/comments`, {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": csrfToken(),
        },
        body: JSON.stringify({ text: reportComment }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Unable to add comment.");
      setReportStatus("Comment added.");
      setReportComment("");
    } catch (failure) {
      setReportError(failure.message);
    }
  }

  function changePage(nextPage) {
    setPage(nextPage);
    updateUrl({ page: nextPage });
  }

  return (
    <main className="workspace-shell">
      <header className="workspace-header">
        <button className="workspace-brand workspace-brand-button" type="button" onClick={onBack} aria-label="Return to dashboard">
          <span className="brand-mark" aria-hidden="true">I</span>
          <span>ICT301 <span className="brand-divider">/</span> HISTORY</span>
        </button>
        <div className="workspace-user">
          <span className="workspace-email">{user.email}</span>
          <button className="outline-button" type="button" onClick={onSignOut}>Sign out</button>
        </div>
      </header>
      <section className="workspace-content history-page" aria-labelledby="history-title">
        {historyId ? (
          <>
            <button className="back-button" type="button" onClick={() => onOpenDetail(null)}>Back to history</button>
            {loading && <p role="status">Loading result…</p>}
            {error && <p role="alert" className="form-error">{error}</p>}
            {detail && (
              <article>
                <p className="form-kicker">SAVED CHECK</p>
                <h1 id="history-title">{detail.preview}</h1>
                <p>{detail.risk_level} · {detail.input_type} · {new Date(detail.created_at).toLocaleString()}</p>
                <p>Result source: {detail.result_source}</p>
                <p>AI analysis completed: {detail.ai_completed ? "Yes" : "No"}</p>
                <h2>Warning signs</h2>
                {detail.findings ? (
                  <ul>
                    {detail.findings.map((finding, index) => (
                      <li key={index}><strong>{finding.warning_sign}</strong>: {finding.explanation}</li>
                    ))}
                  </ul>
                ) : <p>{detail.findings_message || "No findings are available"}</p>}
                {detail.advice && <><h2>Next steps</h2><p>{detail.advice}</p></>}
                {detail.sources?.length > 0 && <p>Sources: {detail.sources.join(", ")}</p>}
                {detail.address_preview && <p>Address: {detail.address_preview}</p>}
                {detail.sender_preview && <p>Sender: {detail.sender_preview}</p>}
                <section className="feedback-report" aria-labelledby="feedback-report-title">
                  <h2 id="feedback-report-title">Report a problem</h2>
                  {reportError && <p role="alert" className="form-error">{reportError}</p>}
                  {reportStatus && <p role="status" className="form-status">{reportStatus}</p>}
                  {detail.open_feedback ? (
                    <>
                      <p><strong>You already reported this</strong></p>
                      <a href={`/feedback/${detail.open_feedback_id}`}>View report</a>
                      <form onSubmit={addReportComment}>
                        <label htmlFor="report-add-comment">Add a comment
                          <textarea
                            id="report-add-comment"
                            maxLength={500}
                            value={reportComment}
                            onChange={(event) => setReportComment(event.target.value)}
                          />
                        </label>
                        <small>{500 - reportComment.length} characters remaining</small>
                        <button className="primary-button" type="submit">Add comment</button>
                      </form>
                    </>
                  ) : (
                    <form onSubmit={submitReport}>
                      <fieldset>
                        <legend>Reason</legend>
                        {[
                          ["SHOULD_BE_HIGHER", "Should be higher risk"],
                          ["SHOULD_BE_LOWER", "Should be lower risk"],
                          ["EXPLANATION_WRONG", "Explanation is wrong"],
                          ["OTHER", "Other"],
                        ].map(([value, label]) => (
                          <label key={value}>
                            <input
                              type="radio"
                              name="feedback-reason"
                              value={value}
                              checked={reportReason === value}
                              onChange={(event) => setReportReason(event.target.value)}
                            />
                            {label}
                          </label>
                        ))}
                      </fieldset>
                      <label htmlFor="feedback-comment">Optional comment
                        <textarea
                          id="feedback-comment"
                          maxLength={500}
                          value={reportComment}
                          onChange={(event) => setReportComment(event.target.value)}
                        />
                      </label>
                      <small>{500 - reportComment.length} characters remaining</small>
                      <p>Do not paste raw personal email content or URLs into this comment.</p>
                      <button className="primary-button" type="submit">Submit report</button>
                    </form>
                  )}
                </section>
              </article>
            )}
          </>
        ) : (
          <>
            <p className="form-kicker">PRIVATE CHECKS</p>
            <h1 id="history-title">My history</h1>
            <p className="history-notice">Raw emails and URLs are not stored. This page shows bounded metadata only.</p>
            <div className="history-filters" aria-label="History filters">
              <label>Search<input value={q} onChange={(event) => { setQ(event.target.value); setPage(1); }} placeholder="Subject, sender or address" /></label>
              <label>Type<select value={type} onChange={(event) => { setType(event.target.value); setPage(1); }}>
                <option value="">All types</option><option value="email">Email</option><option value="url">Link</option><option value="domain">Domain</option><option value="sender">Sender</option>
              </select></label>
              <label>Risk<select value={risk} onChange={(event) => { setRisk(event.target.value); setPage(1); }}>
                <option value="">All risk levels</option><option value="Low risk">Low risk</option><option value="Medium risk">Medium risk</option><option value="High risk">High risk</option>
              </select></label>
              <label>From<input type="date" value={from} onChange={(event) => { setFrom(event.target.value); setPage(1); }} /></label>
              <label>To<input type="date" value={to} onChange={(event) => { setTo(event.target.value); setPage(1); }} /></label>
              <button className="outline-button" type="button" onClick={clearFilters}>Clear filters</button>
            </div>
            {loading && <p role="status">Loading history…</p>}
            {error && <p role="alert" className="form-error">{error}</p>}
            {!loading && !error && total === 0 && (q || type || risk || from || to)
              ? <div className="history-empty"><h2>No checks match these filters</h2></div>
              : !loading && !error && total === 0
                ? <div className="history-empty"><h2>You haven&apos;t checked anything yet</h2><button className="primary-button" type="button" onClick={onOpenEmailCheck}>Check an email</button><button className="outline-button" type="button" onClick={onOpenURLCheck}>Check a link</button></div>
                : <ul className="history-list">{items.map((item) => (
                  <li key={item.id}>
                    <button type="button" onClick={() => onOpenDetail(item.id)}>
                      <strong>{item.preview}</strong>
                      <span>{item.input_type} · {item.risk_level} · {new Date(item.created_at).toLocaleString()}</span>
                      <small>{item.warning_signs?.length ? item.warning_signs.join(", ") : "No warning signs"}</small>
                    </button>
                  </li>
                ))}</ul>}
            {totalPages > 1 && (
              <nav className="history-pagination" aria-label="History pages">
                <button type="button" disabled={page <= 1} onClick={() => changePage(page - 1)}>Previous</button>
                <span>Page {page} of {totalPages}</span>
                <button type="button" disabled={page >= totalPages} onClick={() => changePage(page + 1)}>Next</button>
              </nav>
            )}
          </>
        )}
      </section>
      <footer className="workspace-footer">PRIVATE BY DESIGN <span /> ICT301 · 2026</footer>
    </main>
  );
}
