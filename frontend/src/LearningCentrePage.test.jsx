import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import LearningCentrePage from "./LearningCentrePage.jsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

const user = { email: "reader@example.com", role: "user" };

function jsonResponse(result, ok = true) {
  return { ok, json: async () => result };
}

describe("Learning Centre", () => {
  it("filters published lessons and shows read ticks", async () => {
    const fetchMock = vi.fn((url) => {
      if (url.includes("category=Email%20scams")) {
        return Promise.resolve(jsonResponse({ items: [] }));
      }
      return Promise.resolve(jsonResponse({
        items: [{
          id: 1,
          title: "Spot fake invoices",
          category: { id: 1, name: "Email scams", slug: "email-scams" },
          summary: "Check an invoice before paying.",
          reading_time_mins: 3,
          read: true,
        }],
      }));
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<LearningCentrePage user={user} onBack={vi.fn()} onOpenLesson={vi.fn()} onSignOut={vi.fn()} />);

    expect(await screen.findByText("Spot fake invoices")).toBeInTheDocument();
    expect(screen.getByLabelText("Read")).toBeInTheDocument();
  });

  it("opens a safe lesson and marks it read", async () => {
    document.cookie = "ict301_csrf=learning-csrf;path=/";
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(jsonResponse({
        id: 1,
        title: "Spot fake invoices",
        category: { id: 1, name: "Email scams", slug: "email-scams" },
        summary: "Check invoice requests.",
        reading_time_mins: 3,
        updated_at: "2026-12-28T00:00:00Z",
        body: "<h2>Pause</h2><p>Call the supplier.</p><script>alert(1)</script>",
      }))
      .mockResolvedValueOnce(jsonResponse({ read: true }));
    vi.stubGlobal("fetch", fetchMock);

    render(<LearningCentrePage user={user} lessonId={1} onBack={vi.fn()} onOpenLesson={vi.fn()} onSignOut={vi.fn()} />);

    expect(await screen.findByRole("heading", { name: "Spot fake invoices" })).toBeInTheDocument();
    expect(screen.getByText("Pause")).toBeInTheDocument();
    expect(screen.queryByText("alert(1)")).not.toBeInTheDocument();
    expect(fetchMock.mock.calls[1][1].headers["X-CSRF-Token"]).toBe("learning-csrf");
  });
});
