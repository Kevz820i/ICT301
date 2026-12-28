import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import AdminQuizPage from "./AdminQuizPage.jsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

function response(result, ok = true) { return { ok, json: async () => result }; }

describe("admin quiz editor", () => {
  it("hides editor from standard users", () => {
    render(<AdminQuizPage user={{ email: "user@example.com", role: "user" }} onBack={vi.fn()} onSignOut={vi.fn()} onOpenEditor={vi.fn()} />);
    expect(screen.getByRole("alert")).toHaveTextContent("Administrator access is required.");
    expect(screen.queryByLabelText("Quiz title")).not.toBeInTheDocument();
  });

  it("lists drafts and publishes from the editor", async () => {
    document.cookie = "ict301_csrf=admin-quiz-csrf;path=/";
    const fetchMock = vi.fn((url, options = {}) => {
      if (url.endsWith("/admin/quizzes") && (!options.method || options.method === "GET")) {
        return Promise.resolve(response({ items: [{ id: 1, title: "Email safety", status: "DRAFT", category: { id: 1 } }] }));
      }
      if (url.endsWith("/admin/quizzes/1") && (!options.method || options.method === "GET")) {
        return Promise.resolve(response({
          id: 1,
          slug: "email-safety",
          title: "Email safety",
          status: "DRAFT",
          category: { id: 1, name: "Email scams", slug: "email-scams" },
          questions: [{ id: 10, question_text: "What is safest?", options: [{ id: 100, text: "Verify" }] }],
        }));
      }
      if (url.endsWith("/admin/quizzes/1/publish")) {
        return Promise.resolve(response({ status: "PUBLISHED" }));
      }
      throw new Error(`Unexpected request: ${url}`);
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<AdminQuizPage user={{ email: "admin@example.com", role: "admin" }} quizId={1} onBack={vi.fn()} onSignOut={vi.fn()} onOpenEditor={vi.fn()} />);
    expect(await screen.findByDisplayValue("Email safety")).toBeInTheDocument();
    expect(screen.getByText("What is safest?")).toBeInTheDocument();
    await userEvent.setup().click(screen.getByRole("button", { name: "Publish" }));
    expect(await screen.findByRole("status")).toHaveTextContent("Quiz published.");
  });
});
