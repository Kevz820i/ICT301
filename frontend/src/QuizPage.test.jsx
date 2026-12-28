import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import QuizPage from "./QuizPage.jsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

const user = { email: "quiz@example.com", role: "user" };
function response(result, ok = true) { return { ok, json: async () => result }; }

describe("quiz page", () => {
  it("shows quiz directory scores and opens a runner", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response({
      items: [{
        id: 1,
        title: "Email safety",
        category: { name: "Email scams", slug: "email-scams" },
        question_count: 5,
        latest_score: "4 / 5 (80%)",
        best_score: "5 / 5 (100%)",
      }],
    })));
    const openQuiz = vi.fn();
    render(<QuizPage user={user} onBack={vi.fn()} onOpenQuiz={openQuiz} onOpenResults={vi.fn()} onSignOut={vi.fn()} />);
    expect(await screen.findByText("Email safety")).toBeInTheDocument();
    expect(screen.getByText(/Latest: 4 \/ 5 \(80%\)/)).toBeInTheDocument();
    await userEvent.setup().click(screen.getByRole("button", { name: /Email safety/ }));
    expect(openQuiz).toHaveBeenCalledWith(1);
  });

  it("runs one question at a time and submits with CSRF", async () => {
    document.cookie = "ict301_csrf=quiz-csrf;path=/";
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(response({
        id: 1,
        title: "Email safety",
        category: { name: "Email scams" },
        questions: [
          { id: 10, display_order: 1, question_type: "TRUE_FALSE", question_text: "Urgency can be a warning?", options: [{ id: 100, text: "True" }, { id: 101, text: "False" }] },
          { id: 11, display_order: 2, question_type: "MULTIPLE_CHOICE", question_text: "What is safest?", options: [{ id: 102, text: "Verify" }, { id: 103, text: "Act quickly" }] },
        ],
      }))
      .mockResolvedValueOnce(response({ id: 20 }));
    vi.stubGlobal("fetch", fetchMock);
    const openResults = vi.fn();
    render(<QuizPage user={user} quizId={1} onBack={vi.fn()} onOpenQuiz={vi.fn()} onOpenResults={openResults} onSignOut={vi.fn()} />);
    expect(await screen.findByText("1 of 2")).toBeInTheDocument();
    await userEvent.setup().click(screen.getByLabelText("True"));
    await userEvent.setup().click(screen.getByRole("button", { name: "Next" }));
    expect(screen.getByText("2 of 2")).toBeInTheDocument();
    await userEvent.setup().click(screen.getByLabelText("Verify"));
    await userEvent.setup().click(screen.getByRole("button", { name: "Submit quiz" }));
    expect(openResults).toHaveBeenCalledWith(20);
    expect(fetchMock.mock.calls[1][1].headers["X-CSRF-Token"]).toBe("quiz-csrf");
  });

  it("shows encouraging snapshot results", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response({
      id: 20,
      quiz_id: 1,
      score_label: "1 / 2 (50%)",
      review: [{
        was_correct: false,
        question_text: "What is safest?",
        chosen_option_text: "Act quickly",
        correct_option_text: "Verify",
        explanation: "Pause and verify through a known channel.",
        lesson_slug: null,
      }],
    })));
    render(<QuizPage user={user} attemptId={20} onBack={vi.fn()} onOpenQuiz={vi.fn()} onOpenResults={vi.fn()} onSignOut={vi.fn()} />);
    expect(await screen.findByRole("heading", { name: "You completed the quiz" })).toBeInTheDocument();
    expect(screen.getByText("1 / 2 (50%)")).toBeInTheDocument();
    expect(screen.getByText(/Good work reviewing/)).toBeInTheDocument();
    expect(screen.getByText(/Worth reviewing/)).toBeInTheDocument();
  });
});
