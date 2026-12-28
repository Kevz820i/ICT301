import { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || `http://${window.location.hostname}:8000`;

function csrfToken() {
  const cookie = document.cookie.split("; ").find((item) => item.startsWith("ict301_csrf="));
  return cookie ? decodeURIComponent(cookie.slice("ict301_csrf=".length)) : "";
}

export default function AdminLearningCentrePage({ user, lessonId, onBack, onSignOut, onOpenEditor }) {
  const [categories, setCategories] = useState([]);
  const [lessons, setLessons] = useState([]);
  const [title, setTitle] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [summary, setSummary] = useState("");
  const [body, setBody] = useState("");
  const [tags, setTags] = useState("");
  const [categoryName, setCategoryName] = useState("");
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
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Unable to complete the lesson action.");
    return result;
  }

  useEffect(() => {
    if (user.role !== "admin") return;
    Promise.all([
      request("/admin/lessons/categories"),
      request("/admin/lessons"),
    ]).then(([categoryResult, lessonResult]) => {
      setCategories(categoryResult.items || []);
      setLessons(lessonResult.items || []);
      if (lessonId) {
        const selected = (lessonResult.items || []).find((item) => item.id === lessonId);
        if (selected) {
          setTitle(selected.title);
          setCategoryId(String(selected.category.id));
          setSummary(selected.summary);
          setBody(selected.body || "");
          setTags((selected.tags || []).join(", "));
        }
      }
    }).catch((failure) => setError(failure.message));
  }, [lessonId, user.role]);

  async function save() {
    setError("");
    setStatus("");
    try {
      const payload = {
        title,
        category_id: Number(categoryId),
        summary,
        body,
        tags: tags.split(",").map((tag) => tag.trim()).filter(Boolean),
      };
      const result = lessonId
        ? await request(`/admin/lessons/${lessonId}`, { method: "PATCH", body: JSON.stringify(payload) })
        : await request("/admin/lessons", { method: "POST", body: JSON.stringify(payload) });
      setStatus(lessonId ? "Lesson updated." : "Draft created.");
      if (!lessonId) onOpenEditor(result.id);
    } catch (failure) {
      setError(failure.message);
    }
  }

  async function addCategory() {
    setError("");
    try {
      const result = await request("/admin/lessons/categories", {
        method: "POST",
        body: JSON.stringify({ name: categoryName }),
      });
      setCategories((items) => [...items, result].sort((a, b) => a.name.localeCompare(b.name)));
      setCategoryName("");
      setStatus("Category created.");
    } catch (failure) {
      setError(failure.message);
    }
  }

  async function changePublication(id, publish) {
    setError("");
    try {
      await request(`/admin/lessons/${id}/${publish ? "publish" : "unpublish"}`, { method: "POST" });
      setStatus(publish ? "Lesson published." : "Lesson unpublished.");
      const result = await request("/admin/lessons");
      setLessons(result.items || []);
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
          <span>ICT301 <span className="brand-divider">/</span> ADMIN</span>
        </button>
        <div className="workspace-user">
          <span className="workspace-email">{user.email}</span>
          <button className="outline-button" type="button" onClick={onSignOut}>Sign out</button>
        </div>
      </header>
      <section className="workspace-content learning-admin" aria-labelledby="editor-title">
        <p className="form-kicker">CONTENT MANAGEMENT</p>
        <h1 id="editor-title">{lessonId ? "Edit lesson" : "New lesson"}</h1>
        {error && <p role="alert" className="form-error">{error}</p>}
        {status && <p role="status" className="form-status">{status}</p>}
        <label>Lesson title<input value={title} onChange={(event) => setTitle(event.target.value)} /></label>
        <label>Category<select value={categoryId} onChange={(event) => setCategoryId(event.target.value)}>
          <option value="">Select category</option>
          {categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
        </select></label>
        <label>Summary<input value={summary} onChange={(event) => setSummary(event.target.value)} /></label>
        <label>Lesson body<textarea rows="12" value={body} onChange={(event) => setBody(event.target.value)} /></label>
        <p className="editor-guidance">Use plain paragraphs and headings. Images must include alternative text.</p>
        <label>Stable tags<input value={tags} onChange={(event) => setTags(event.target.value)} placeholder="look-alike-domain, fake-invoice" /></label>
        <button className="primary-button" type="button" onClick={save}>Save draft / update</button>

        <div className="workspace-section-heading"><h2>Categories</h2><span>{categories.length}</span></div>
        <label>New category<input value={categoryName} onChange={(event) => setCategoryName(event.target.value)} /></label>
        <button className="outline-button" type="button" onClick={addCategory}>Add category</button>

        <div className="workspace-section-heading"><h2>Lessons</h2><span>{lessons.length}</span></div>
        {lessons.map((lesson) => (
          <div className="admin-lesson-row" key={lesson.id}>
            <button type="button" onClick={() => onOpenEditor(lesson.id)}>{lesson.title}</button>
            <span>{lesson.status}</span>
            {lesson.status === "PUBLISHED"
              ? <button type="button" onClick={() => changePublication(lesson.id, false)}>Unpublish</button>
              : <button type="button" onClick={() => changePublication(lesson.id, true)}>Publish</button>}
          </div>
        ))}
      </section>
      <footer className="workspace-footer">PRIVATE BY DESIGN <span /> ICT301 · 2026</footer>
    </main>
  );
}
