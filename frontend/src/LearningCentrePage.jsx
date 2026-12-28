import { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || `http://${window.location.hostname}:8000`;

function csrfToken() {
  const cookie = document.cookie.split("; ").find((item) => item.startsWith("ict301_csrf="));
  return cookie ? decodeURIComponent(cookie.slice("ict301_csrf=".length)) : "";
}

function browserSanitize(html) {
  const template = document.createElement("template");
  template.innerHTML = html || "";
  template.content.querySelectorAll("script,style,iframe,object,svg").forEach((node) => node.remove());
  template.content.querySelectorAll("*").forEach((node) => {
    [...node.attributes].forEach((attribute) => {
      if (/^on/i.test(attribute.name) || attribute.name === "style") node.removeAttribute(attribute.name);
    });
  });
  template.content.querySelectorAll("a").forEach((node) => {
    const href = node.getAttribute("href") || "";
    if (!/^https?:\/\//i.test(href) && !href.startsWith("/")) node.removeAttribute("href");
  });
  template.content.querySelectorAll("img").forEach((node) => {
    if (!node.getAttribute("alt")?.trim()) node.remove();
  });
  return template.innerHTML;
}

export default function LearningCentrePage({ user, lessonId, onBack, onOpenLesson, onSignOut }) {
  const [category, setCategory] = useState("");
  const [categories, setCategories] = useState([]);
  const [lessons, setLessons] = useState([]);
  const [lesson, setLesson] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    const url = lessonId
      ? `${API_BASE}/lessons/${lessonId}`
      : `${API_BASE}/lessons${category ? `?category=${encodeURIComponent(category)}` : ""}`;
    fetch(url, { credentials: "include", cache: "no-store" })
      .then(async (response) => ({ response, result: await response.json() }))
      .then(({ response, result }) => {
        if (!active) return;
        if (!response.ok) throw new Error(result.detail || "Unable to load lessons.");
        if (lessonId) setLesson(result);
        else {
          setLessons(result.items || []);
          const unique = new Map();
          (result.items || []).forEach((item) => {
            if (item.category?.slug) unique.set(item.category.slug, item.category);
          });
          setCategories([...unique.values()]);
        }
      })
      .catch((failure) => { if (active) setError(failure.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [category, lessonId]);

  useEffect(() => {
    if (!lessonId || !lesson) return undefined;
    fetch(`${API_BASE}/lessons/${lessonId}/read`, {
      method: "POST",
      credentials: "include",
      headers: { "X-CSRF-Token": csrfToken() },
    }).catch(() => {});
  }, [lessonId, lesson]);

  return (
    <main className="workspace-shell">
      <header className="workspace-header">
        <button className="workspace-brand workspace-brand-button" type="button" onClick={onBack} aria-label="Return to dashboard">
          <span className="brand-mark" aria-hidden="true">I</span>
          <span>ICT301 <span className="brand-divider">/</span> LEARNING</span>
        </button>
        <div className="workspace-user">
          <span className="workspace-email">{user.email}</span>
          <button className="outline-button" type="button" onClick={onSignOut}>Sign out</button>
        </div>
      </header>
      <section className="workspace-content learning-centre" aria-labelledby="learning-title">
        {lessonId ? (
          <>
            <button className="back-button" type="button" onClick={() => onOpenLesson(null)}>Back to lessons</button>
            {loading && <p role="status">Loading lesson…</p>}
            {error && <p role="alert" className="form-error">{error}</p>}
            {lesson && (
              <article>
                <p className="form-kicker">{lesson.category.name}</p>
                <h1 id="learning-title">{lesson.title}</h1>
                <p>{lesson.summary}</p>
                <p className="lesson-meta">{lesson.reading_time_mins} min read · Updated {new Date(lesson.updated_at).toLocaleDateString()}</p>
                <div className="lesson-body" dangerouslySetInnerHTML={{ __html: browserSanitize(lesson.body) }} />
              </article>
            )}
          </>
        ) : (
          <>
            <p className="form-kicker">YOUR SECURITY GUIDE</p>
            <h1 id="learning-title">Learning Centre</h1>
            <div className="category-filter" aria-label="Filter lessons by category">
              <button className={category === "" ? "filter-active" : ""} type="button" onClick={() => setCategory("")}>All</button>
              {categories.map((item) => (
                <button key={item.slug} className={category === item.slug ? "filter-active" : ""} type="button" onClick={() => setCategory(item.slug)}>
                  {item.name}
                </button>
              ))}
            </div>
            {loading && <p role="status">Loading lessons…</p>}
            {error && <p role="alert" className="form-error">{error}</p>}
            <div className="lesson-list">
              {lessons.map((item) => (
                <button key={item.id} className="lesson-card" type="button" onClick={() => onOpenLesson(item.id)}>
                  <span>
                    <strong>{item.title}</strong>
                    <small>{item.category.name} · {item.reading_time_mins} min read</small>
                    <small>{item.summary}</small>
                  </span>
                  {item.read && <span className="lesson-read-tick" aria-label="Read">✓</span>}
                </button>
              ))}
            </div>
          </>
        )}
      </section>
      <footer className="workspace-footer">PRIVATE BY DESIGN <span /> ICT301 · 2026</footer>
    </main>
  );
}
