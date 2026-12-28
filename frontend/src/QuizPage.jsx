import { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || `http://${window.location.hostname}:8000`;

function csrfToken() {
  const cookie = document.cookie.split("; ").find((item) => item.startsWith("ict301_csrf="));
  return cookie ? decodeURIComponent(cookie.slice("ict301_csrf=".length)) : "";
}

export default function QuizPage({ user, quizId, attemptId, onBack, onOpenQuiz, onOpenResults, onSignOut }) {
  const [items, setItems] = useState([]);
  const [quiz, setQuiz] = useState(null);
  const [result, setResult] = useState(null);
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState({});
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    const url = attemptId
      ? `${API_BASE}/quizzes/attempts/${attemptId}`
      : quizId
        ? `${API_BASE}/quizzes/${quizId}`
        : `${API_BASE}/quizzes`;
    fetch(url, { credentials: "include", cache: "no-store" })
      .then(async (response) => ({ response, result: await response.json() }))
      .then(({ response, result: payload }) => {
        if (!active) return;
        if (!response.ok) throw new Error(payload.detail || "Unable to load quizzes.");
        if (attemptId) setResult(payload);
        else if (quizId) setQuiz(payload);
        else setItems(payload.items || []);
      })
      .catch((failure) => { if (active) setError(failure.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [quizId, attemptId]);

  async function submit() {
    setError("");
    const questions = quiz?.questions || [];
    if (Object.keys(answers).length !== questions.length) {
      setError("Answer every question before submitting.");
      return;
    }
    const response = await fetch(`${API_BASE}/quizzes/${quizId}/attempts`, {
      method: "POST",
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": csrfToken(),
      },
      body: JSON.stringify({
        answers: questions.map((question) => ({
          question_id: question.id,
          option_id: answers[question.id],
        })),
      }),
    });
    const payload = await response.json();
    if (!response.ok) {
      setError(payload.detail || "Unable to submit the quiz.");
      return;
    }
    onOpenResults(payload.id);
  }

  const questions = quiz?.questions || [];
  const current = questions[index];

  return (
    <main className="workspace-shell">
      <header className="workspace-header">
        <button className="workspace-brand workspace-brand-button" type="button" onClick={onBack} aria-label="Return to dashboard">
          <span className="brand-mark" aria-hidden="true">I</span>
          <span>ICT301 <span className="brand-divider">/</span> QUIZZES</span>
        </button>
        <div className="workspace-user">
          <span className="workspace-email">{user.email}</span>
          <button className="outline-button" type="button" onClick={onSignOut}>Sign out</button>
        </div>
      </header>
      <section className="workspace-content quiz-page" aria-labelledby="quiz-title">
        {loading && <p role="status">Loading…</p>}
        {error && <p role="alert" className="form-error">{error}</p>}

        {attemptId && result && (
          <article>
            <p className="form-kicker">QUIZ RESULTS</p>
            <h1 id="quiz-title">You completed the quiz</h1>
            <p className="quiz-score">{result.score_label}</p>
            <p>Good work reviewing the topics. Use the explanations below to strengthen your next try.</p>
            <div className="quiz-review">
              {result.review.map((item, position) => (
                <section key={position} className={item.was_correct ? "review-correct" : "review-wrong"}>
                  <h2>{item.was_correct ? "Right" : "Worth reviewing"} · {item.question_text}</h2>
                  <p><strong>Your answer:</strong> {item.chosen_option_text}</p>
                  <p><strong>Correct answer:</strong> {item.correct_option_text}</p>
                  <p>{item.explanation}</p>
                  {item.lesson_slug && <a className="back-button" href={`/learning-centre/lessons/${item.lesson_id}`}>Review the lesson</a>}
                </section>
              ))}
            </div>
            <button className="primary-button" type="button" onClick={() => onOpenQuiz(result.quiz_id)}>Retake quiz</button>
          </article>
        )}

        {!attemptId && quizId && quiz && current && (
          <article>
            <p className="form-kicker">{quiz.category.name}</p>
            <h1 id="quiz-title">{quiz.title}</h1>
            <p role="progressbar" aria-valuemin="1" aria-valuemax={questions.length} aria-valuenow={index + 1}>
              {index + 1} of {questions.length}
            </p>
            <fieldset>
              <legend>{current.question_text}</legend>
              {current.options.map((option) => (
                <label className="quiz-option" key={option.id}>
                  <input
                    type="radio"
                    name={`question-${current.id}`}
                    checked={answers[current.id] === option.id}
                    onChange={() => setAnswers((values) => ({ ...values, [current.id]: option.id }))}
                  />
                  <span>{option.text}</span>
                </label>
              ))}
            </fieldset>
            <div className="quiz-controls">
              <button className="outline-button" type="button" disabled={index === 0} onClick={() => setIndex((value) => value - 1)}>Previous</button>
              {index < questions.length - 1
                ? <button className="primary-button" type="button" onClick={() => setIndex((value) => value + 1)}>Next</button>
                : <button className="primary-button" type="button" onClick={submit}>Submit quiz</button>}
            </div>
          </article>
        )}

        {!quizId && !attemptId && (
          <>
            <p className="form-kicker">ACTIVE RECALL</p>
            <h1 id="quiz-title">Cybersecurity quizzes</h1>
            <div className="quiz-list">
              {items.map((item) => (
                <button className="lesson-card" type="button" key={item.id} onClick={() => onOpenQuiz(item.id)}>
                  <span>
                    <strong>{item.title}</strong>
                    <small>{item.category.name} · {item.question_count} questions</small>
                    <small>Latest: {item.latest_score || "Not attempted"} · Best: {item.best_score || "Not attempted"}</small>
                  </span>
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
