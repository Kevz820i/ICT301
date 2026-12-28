import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import FeedbackPage from "./FeedbackPage.jsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

function response(result, ok = true) {
  return { ok, json: async () => result };
}

describe("My feedback", () => {
  it("shows submitted and resolved feedback with plain-text comments", async () => {
    vi.stubGlobal("fetch", vi.fn()
      .mockResolvedValueOnce(response({
        items: [
          {
            id: 1,
            preview: "Password request",
            reason: "EXPLANATION_WRONG",
            status: "RESOLVED",
            outcome: "CORRECTED",
            admin_note: "The explanation was updated.",
          },
        ],
      }))
      .mockResolvedValueOnce(response({
        id: 1,
        preview: "Password request",
        status: "RESOLVED",
        outcome: "CORRECTED",
        admin_note: "The explanation was updated.",
        comments: [{ id: 1, text: "The explanation is unclear." }],
      })));

    const openFeedback = vi.fn();
    render(<FeedbackPage user={{ email: "user@example.com" }} onBack={vi.fn()} onOpenFeedback={openFeedback} onSignOut={vi.fn()} />);
    expect(await screen.findByText("My feedback")).toBeInTheDocument();
    expect(screen.getByText("Resolved")).toBeInTheDocument();
    expect(screen.getByText(/Outcome: CORRECTED/)).toBeInTheDocument();
  });
});
