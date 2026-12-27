import { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || `http://${window.location.hostname}:8000`;
const MAX_FILE_SIZE = 10_000_000;

function csrfToken() {
  const cookie = document.cookie.split("; ").find((item) => item.startsWith("ict301_csrf="));
  return cookie ? decodeURIComponent(cookie.slice("ict301_csrf=".length)) : "";
}

function errorMessage(result, fallback) {
  if (typeof result?.detail === "string") return result.detail;
  if (Array.isArray(result?.detail)) {
    return result.detail.map((issue) => issue.msg).filter(Boolean).join(" ") || fallback;
  }
  return fallback;
}

async function request(path, { method = "GET", body, multipart = false } = {}) {
  const headers = {};
  if (method !== "GET") {
    headers["X-CSRF-Token"] = csrfToken();
    if (body && !multipart) headers["Content-Type"] = "application/json";
  }
  const response = await fetch(`${API_BASE}${path}`, {
    method,
    credentials: "include",
    headers,
    ...(body ? { body: multipart ? body : JSON.stringify(body) } : {}),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(errorMessage(result, "The knowledge library request failed."));
  return result;
}

export default function KnowledgeLibraryPage({ user, onBack, onSignOut }) {
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [busyDocumentId, setBusyDocumentId] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function loadDocuments() {
    setLoading(true);
    try {
      const result = await request("/admin/knowledge-base/documents");
      setDocuments(result.items);
      setError("");
    } catch (failure) {
      setError(failure.message || "Unable to load the knowledge library.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDocuments();
  }, []);

  async function uploadDocument(event) {
    event.preventDefault();
    setError("");
    setNotice("");
    const form = event.currentTarget;
    const fileInput = form.elements.namedItem("file");
    const file = fileInput?.files?.[0];
    if (!file || file.size === 0) {
      setError("Choose a non-empty document to upload.");
      return;
    }
    if (file.size > MAX_FILE_SIZE) {
      setError("The document must be no larger than 10 MB.");
      return;
    }
    const formData = new window.FormData();
    formData.append("title", form.elements.namedItem("title").value);
    formData.append("publisher", form.elements.namedItem("publisher").value);
    formData.append(
      "public_cybersecurity",
      form.elements.namedItem("public_cybersecurity").checked ? "true" : "false",
    );
    formData.append("file", file);

    setBusy(true);
    try {
      await request("/admin/knowledge-base/documents", {
        method: "POST",
        body: formData,
        multipart: true,
      });
      form.reset();
      setNotice("Document uploaded. It is waiting for administrator-requested processing.");
      await loadDocuments();
    } catch (failure) {
      setError(failure.message || "Unable to upload the document.");
    } finally {
      setBusy(false);
    }
  }

  async function runDocumentAction(document, action) {
    if (action === "remove" && !window.confirm(`Remove “${document.title}” from the knowledge library?`)) {
      return;
    }

    setBusyDocumentId(document.doc_id);
    setError("");
    setNotice("");
    try {
      const result = await request(
        `/admin/knowledge-base/documents/${encodeURIComponent(document.doc_id)}/${action}`,
        {
          method: "POST",
          body: action === "remove" ? { confirmed: true } : undefined,
        },
      );
      setNotice(
        action === "sync" ? "Synchronization started."
          : action === "retry" ? "Processing retry started."
            : action === "refresh" ? "Document status refreshed."
              : result.status === "removed" ? "Document removed."
                : "Document removal cancelled.",
      );
      await loadDocuments();
    } catch (failure) {
      setError(failure.message || "The document action failed.");
    } finally {
      setBusyDocumentId(null);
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

      <section className="workspace-content knowledge-library-content" aria-labelledby="knowledge-library-title">
        <button className="text-button" type="button" onClick={onBack}>← Dashboard</button>
        <p className="form-kicker">ADMINISTRATION</p>
        <h1 id="knowledge-library-title">Knowledge library</h1>
        <p className="workspace-lede">
          Manage public cybersecurity guidance. Documents stay local until an administrator requests processing.
        </p>
        {error && <p className="form-error" role="alert">{error}</p>}
        {notice && <p className="form-success" role="status">{notice}</p>}

        <section className="knowledge-upload-panel" aria-labelledby="knowledge-upload-title">
          <div className="workspace-section-heading">
            <h2 id="knowledge-upload-title">Add public guidance</h2>
            <span>01</span>
          </div>
          <form className="knowledge-upload-form" onSubmit={uploadDocument}>
            <label htmlFor="knowledge-title">Document title</label>
            <input id="knowledge-title" name="title" required maxLength={255} />
            <label htmlFor="knowledge-publisher">Publisher</label>
            <input id="knowledge-publisher" name="publisher" required maxLength={255} />
            <label htmlFor="knowledge-file">Document (PDF, DOCX, TXT, or HTML; up to 10 MB)</label>
            <input
              id="knowledge-file"
              name="file"
              type="file"
              accept=".pdf,.docx,.txt,.htm,.html"
            />
            <label className="knowledge-attestation">
              <input name="public_cybersecurity" type="checkbox" value="true" required />
              I confirm this is public cybersecurity guidance.
            </label>
            <button className="submit-button" type="submit" disabled={busy}>
              <span>{busy ? "Uploading…" : "Upload document"}</span><span aria-hidden="true">↗</span>
            </button>
          </form>
        </section>

        <section className="knowledge-documents" aria-labelledby="knowledge-documents-title">
          <div className="workspace-section-heading">
            <h2 id="knowledge-documents-title">Documents</h2>
            <span>02</span>
          </div>
          {loading ? (
            <p role="status">Loading knowledge documents…</p>
          ) : documents.length === 0 ? (
            <p>No public guidance documents have been added.</p>
          ) : (
            <div className="knowledge-table-scroll">
              <table className="knowledge-table">
                <thead>
                  <tr>
                    <th scope="col">Document</th>
                    <th scope="col">Publisher</th>
                    <th scope="col">Uploader</th>
                    <th scope="col">Size</th>
                    <th scope="col">Status</th>
                    <th scope="col">Uploaded</th>
                    <th scope="col">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {documents.map((document) => (
                    <tr key={document.doc_id}>
                      <td>{document.title}</td>
                      <td>{document.publisher}</td>
                      <td>{document.uploaded_by || "Unknown"}</td>
                      <td>{document.file_size_bytes.toLocaleString()} bytes</td>
                      <td>
                        <strong>{document.sync_status}</strong>
                        {document.failure_detail && (
                          <p className="knowledge-failure">{document.failure_detail}</p>
                        )}
                      </td>
                      <td>{new Date(document.uploaded_at).toLocaleString()}</td>
                      <td>
                        <div className="knowledge-actions">
                          {document.sync_status === "WAITING" && (
                            <button
                              className="text-button"
                              type="button"
                              disabled={busyDocumentId === document.doc_id}
                              onClick={() => runDocumentAction(document, "sync")}
                            >
                              Sync
                            </button>
                          )}
                          {document.sync_status === "PROCESSING" && (
                            <button
                              className="text-button"
                              type="button"
                              disabled={busyDocumentId === document.doc_id}
                              onClick={() => runDocumentAction(document, "refresh")}
                            >
                              Refresh status
                            </button>
                          )}
                          {document.sync_status === "FAILED" && (
                            <button
                              className="text-button"
                              type="button"
                              disabled={busyDocumentId === document.doc_id}
                              onClick={() => runDocumentAction(document, "retry")}
                            >
                              Retry
                            </button>
                          )}
                          <button
                            className="text-button danger-text"
                            type="button"
                            disabled={busyDocumentId === document.doc_id}
                            onClick={() => runDocumentAction(document, "remove")}
                          >
                            Remove
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </section>

      <footer className="workspace-footer">PRIVATE BY DESIGN <span /> ICT301 · 2026</footer>
    </main>
  );
}
