import { useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || `http://${window.location.hostname}:8000`;

function csrfToken() {
  const cookie = document.cookie.split("; ").find((item) => item.startsWith("ict301_csrf="));
  return cookie ? decodeURIComponent(cookie.slice("ict301_csrf=".length)) : "";
}

function adviceFor(riskLevel) {
  if (riskLevel === "High risk") {
    return "Do not open the address or reply. Verify the sender through a separate, trusted channel.";
  }
  if (riskLevel === "Medium risk") {
    return "Pause before acting. Verify the address or request through a separate, trusted channel.";
  }
  return "No configured warning signs were found. Verify unexpected requests independently.";
}

function riskTone(riskLevel) {
  if (riskLevel === "High risk") return "high";
  if (riskLevel === "Medium risk") return "medium";
  return "low";
}

function highlightedHost(value, highlighted) {
  if (!highlighted) return value;
  try {
    const candidate = value.includes("://") ? value : `https://${value}`;
    const host = new URL(candidate).host;
    const hostIndex = value.toLowerCase().indexOf(host.toLowerCase());
    if (hostIndex < 0) return <mark>{value}</mark>;
    const atIndex = value.indexOf("@");
    const apparentHostStart = value.lastIndexOf("://", atIndex) + 3;
    const ranges = [[hostIndex, hostIndex + host.length]];
    if (atIndex >= 0 && atIndex > apparentHostStart) ranges.push([apparentHostStart, atIndex]);
    ranges.sort((left, right) => left[0] - right[0]);
    const mergedRanges = ranges.reduce((merged, range) => {
      const last = merged[merged.length - 1];
      if (last && range[0] <= last[1]) last[1] = Math.max(last[1], range[1]);
      else merged.push([...range]);
      return merged;
    }, []);
    let cursor = 0;
    const parts = [];
    mergedRanges.forEach(([start, end], index) => {
      if (start > cursor) parts.push(value.slice(cursor, start));
      parts.push(<mark key={`${start}-${index}`}>{value.slice(start, end)}</mark>);
      cursor = end;
    });
    if (cursor < value.length) parts.push(value.slice(cursor));
    return parts;
  } catch {
    return <mark>{value}</mark>;
  }
}

export default function URLDomainSenderCheckPage({ user, onBack, onSignOut, onSessionExpired }) {
  const [inputType, setInputType] = useState("url");
  const [value, setValue] = useState("");
  const [senderAddress, setSenderAddress] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [replyTo, setReplyTo] = useState("");
  const [result, setResult] = useState(null);
  const [inspected, setInspected] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const totalCharacters = inputType === "sender"
    ? senderAddress.length + displayName.length + replyTo.length
    : value.length;

  function changeInputType(event) {
    setInputType(event.target.value);
    setValue("");
    setSenderAddress("");
    setDisplayName("");
    setReplyTo("");
    setResult(null);
    setInspected(null);
    setError("");
  }

  function clearResult() {
    setResult(null);
    setInspected(null);
    setError("");
  }

  async function submit(event) {
    event.preventDefault();
    setError("");
    setResult(null);
    setInspected(null);
    setBusy(true);
    const request = inputType === "sender"
      ? {
          input_type: "sender",
          sender_address: senderAddress,
          display_name: displayName,
          reply_to: replyTo,
        }
      : { input_type: inputType, value };
    const inspectedValues = inputType === "sender"
      ? { inputType, senderAddress, displayName, replyTo }
      : { inputType, value };

    try {
      const response = await fetch(`${API_BASE}/detection/url-domain-sender-check`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrfToken() },
        body: JSON.stringify(request),
      });
      const data = await response.json();
      if (response.status === 401) {
        onSessionExpired();
        return;
      }
      if (!response.ok) {
        setError(response.status === 422
          ? "Check the submitted details and keep the total at or below 2,000 characters."
          : "Unable to check these details. Try again.");
        return;
      }
      setInspected(inspectedValues);
      setResult(data);
      setValue("");
      setSenderAddress("");
      setDisplayName("");
      setReplyTo("");
    } catch {
      setError("The link and sender-check service is unavailable. Try again shortly.");
    } finally {
      setBusy(false);
    }
  }

  const findingNames = new Set(result?.findings.map((finding) => finding.warning_sign) || []);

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

      <section className="workspace-content" aria-labelledby="url-domain-sender-title">
        <button className="text-button" type="button" onClick={onBack}>← Dashboard</button>
        <p className="form-kicker">LINK &amp; SENDER SAFETY</p>
        <h1 id="url-domain-sender-title">Check a link, domain, or sender</h1>
        <p className="workspace-lede">Inspect suspicious details without opening a destination.</p>

        <p className="email-privacy-note">
          Submitted values are checked locally and are never saved. They remain visible only in this result until
          you clear it or leave this page; only scan metadata is retained.
        </p>

        <form className="email-check-form url-domain-sender-form" onSubmit={submit}>
          <label htmlFor="check-type">What would you like to check?</label>
          <select id="check-type" value={inputType} onChange={changeInputType}>
            <option value="url">URL</option>
            <option value="domain">Domain</option>
            <option value="sender">Sender</option>
          </select>

          {inputType === "sender" ? (
            <>
              <label htmlFor="sender-address">Sender email address</label>
              <input
                id="sender-address"
                name="sender_address"
                type="email"
                autoComplete="off"
                required
                maxLength={2000}
                value={senderAddress}
                onChange={(event) => setSenderAddress(event.target.value)}
                placeholder="sender@example.com"
              />
              <label htmlFor="display-name">Display name (optional)</label>
              <input
                id="display-name"
                name="display_name"
                type="text"
                autoComplete="off"
                maxLength={2000}
                value={displayName}
                onChange={(event) => setDisplayName(event.target.value)}
                placeholder="Example Support"
              />
              <label htmlFor="reply-to">Reply-to address (optional)</label>
              <input
                id="reply-to"
                name="reply_to"
                type="email"
                autoComplete="off"
                maxLength={2000}
                value={replyTo}
                onChange={(event) => setReplyTo(event.target.value)}
                placeholder="reply@example.com"
              />
            </>
          ) : (
            <>
              <label htmlFor="check-value">{inputType === "url" ? "URL" : "Domain"}</label>
              <input
                id="check-value"
                name="value"
                type={inputType === "url" ? "url" : "text"}
                autoComplete="off"
                required
                maxLength={2000}
                value={value}
                onChange={(event) => setValue(event.target.value)}
                placeholder={inputType === "url" ? "https://example.com/path" : "example.com"}
              />
            </>
          )}

          <div className="email-input-meta">
            <span>Maximum 2,000 characters per check</span>
            <span>{totalCharacters.toLocaleString()} / 2,000</span>
          </div>
          {error && <p className="form-error" role="alert">{error}</p>}
          <button className="submit-button" type="submit" disabled={busy || totalCharacters > 2000}>
            <span>{busy ? "Checking…" : `Check ${inputType === "sender" ? "sender" : inputType}`}</span>
            <span className="button-arrow" aria-hidden="true">↗</span>
          </button>
        </form>

        {result && inspected && (
          <section className={`email-result risk-${riskTone(result.risk_level)}`} aria-labelledby="url-scan-result-title" aria-live="polite">
            <p className="form-kicker">RULE-BASED RESULT</p>
            <h2 id="url-scan-result-title">Analysis result</h2>
            <div className="email-result-score">
              <strong>{result.score}<span>/100</span></strong>
              <span className="risk-badge">{result.risk_level}</span>
            </div>

            <h3>Inspected values</h3>
            <div className="inspected-values" role="group" aria-label="Inspected values">
              {inspected.inputType === "sender" ? (
                <dl>
                  {inspected.displayName && (
                    <div>
                      <dt>Display name</dt>
                      <dd aria-label="Display name value">
                        {findingNames.has("DISPLAY_NAME_DOMAIN_MISMATCH") || findingNames.has("BRAND_IMPERSONATION")
                          ? <mark>{inspected.displayName}</mark>
                          : inspected.displayName}
                      </dd>
                    </div>
                  )}
                  <div>
                    <dt>Sender address</dt>
                    <dd aria-label="Sender address value">
                      {findingNames.has("SENDER_ADDRESS_MISMATCH") || findingNames.has("LOOKALIKE_DOMAIN")
                        ? <mark>{inspected.senderAddress}</mark>
                        : inspected.senderAddress}
                    </dd>
                  </div>
                  {inspected.replyTo && (
                    <div>
                      <dt>Reply-to address</dt>
                      <dd aria-label="Reply-to address value">
                        {findingNames.has("REPLY_TO_MISMATCH") ? <mark>{inspected.replyTo}</mark> : inspected.replyTo}
                      </dd>
                    </div>
                  )}
                </dl>
              ) : (
                <p aria-label={`${inspected.inputType === "url" ? "URL" : "Domain"} value`}>
                  {highlightedHost(inspected.value, result.findings.length > 0)}
                </p>
              )}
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
            <button className="outline-button clear-scan-result" type="button" onClick={clearResult}>
              Clear result and inspected values
            </button>
          </section>
        )}
      </section>

      <footer className="workspace-footer">PRIVATE BY DESIGN <span /> ICT301 · 2026</footer>
    </main>
  );
}
