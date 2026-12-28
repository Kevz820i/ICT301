import { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || `http://${window.location.hostname}:8000`;

function csrfToken() {
  const cookie = document.cookie.split("; ").find((item) => item.startsWith("ict301_csrf="));
  return cookie ? decodeURIComponent(cookie.slice("ict301_csrf=".length)) : "";
}

export default function AdminQuizPage({ user, quizId, onBack, onSignOut, onOpenEditor }) {
  const [quizzes, setQuizzes] = useState([]);
  const [preview, setPreview] = useState(null);
  const [title, setTitle] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [slug, setSlug] = useState("");
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");

  async function request(path, options = {}) {
    const response = await fetch(`${API_BASE}${path}`, {
      credentials: "include",
      ...options,
      headers: {
        "X-CSRF-Token": csrfToken(),
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...options.headers,
      },
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.detail || "Unable to complete the quiz action.");
    return payload;
  }

  async function load() {
    setError("");
    try {
      const result = await request("/admin/quizzes");
      setQuizzes(result.items || []);
      if (quizId) {
        const selected = await request(`/admin/quizzes/${quizId}`);
        setPreview(selected);
        setTitle(selected.title);
        setSlug(selected.slug);
        setCategoryId(String(selected.category.id));
      }
    } catch (failure) {
      setError(failure.message);
    }
  }

  useEffect(() => {
    if (user.role === "admin") load();
  }, [quizId, user.role]);

  async function saveDraft() {
    setError("");
    setStatus("");
    try {
      const payload = {
        title,
        slug,
        category_id: Number(categoryId),
        questions: [],
      };
      const result = quizId
        ? await request(`/admin/quizzes/${quizId}`, { method: "PATCH", body: JSON.stringify(payload) })
        : await request("/admin/quizzes", { method: "POST", body: JSON.stringify(payload) });
      setStatus("Draft saved.");
      await load();
      if (!quizId) onOpenEditor(result.id);
    } catch (failure) {
      setError(failure.message);
    }
  }

  async function changePublication(id, publish) {
    setError("");
    try {
      await request(`/admin/quizzes/${id}/${publish ? "publish" : "unpublish"}`, { method: "POST" });
      setStatus(publish ? "Quiz published." : "Quiz unpublished.");
      await load();
    } catch (failure) {
      setError(failure.message);
    }
  }

  if (user.role !== "admin") {
    return (
      <main className="workspace-loading">
        <p role="alert">Administrator access is required.</p>
        <button className="back-button" type="button" onClick={onBack}>Return to dashboard</button>
      </main>
    );
  }

  return (
    <main className="workspace-shell">
      <header className="workspace-header">
        <button className="workspace-brand workspace-brand-button" type="button" onClick={onBack}>
          <span className="brand-mark" aria-hidden="true">I</span>
          <span>ICT301 <span className="brand-divider">/</span> QUIZ ADMIN</span>
        </button>
        <div className="workspace-user">
          <span className="workspace-email">{user.email}</span>
          <button className="outline-button" type="button" onClick={onSignOut}>Sign out</button>
        </div>
      </header>
      <section className="workspace-content quiz-admin" aria-labelledby="quiz-editor-title">
        <p className="form-kicker">QUIZ MANAGEMENT</p>
        <h1 id="quiz-editor-title">{quizId ? "Edit quiz" : "New quiz"}</h1>
        {error && <p role="alert" className="form-error">{error}</p>}
        {status && <p role="status" className="form-status">{status}</p>}
        <label>Quiz title<input value={title} onChange={(event) => setTitle(event.target.value)} /></label>
        <label>Slug<input value={slug} onChange={(event) => setSlug(event.target.value)} /></label>
        <label>Category ID<input value={categoryId} onChange={(event) => setCategoryId(event.target.value)} inputMode="numeric" /></label>
        <button className="primary-button" type="button" onClick={saveDraft}>Save draft</button>

        {preview && (
          <section className="quiz-preview">
            <h2>Preview</h2>
            <p>{preview.title} · {preview.status}</p>
            {preview.questions.map((question) => (
              <fieldset key={question.id}>
                <legend>{question.question_text}</legend>
                {question.options.map((option) => <label key={option.id}><input type="radio" name={`preview-${question.id}`} /> {option.text}</label>)}
              </fieldset>
            ))}
          </section>
        )}

        <div className="workspace-section-heading"><h2>Quizzes</h2><span>{quizzes.length}</span></div>
        {quizzes.map((quiz) => (
          <div className="admin-lesson-row" key={quiz.id}>
            <button type="button" onClick={() => onOpenEditor(quiz.id)}>{quiz.title}</button>
            <span>{quiz.status}</span>
            {quiz.status === "PUBLISHED"
              ? <button type="button" onClick={() => changePublication(quiz.id, false)}>Unpublish</button>
              : <button type="button" onClick={() => changePublication(quiz.id, true)}>Publish</button>}
          </div>
        ))}
      </section>
      <footer className="workspace-footer">PRIVATE BY DESIGN <span /> ICT301 · 2026</footer>
    </main>
  );
}
