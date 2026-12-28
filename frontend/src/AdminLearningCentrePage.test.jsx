import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import AdminLearningCentrePage from "./AdminLearningCentrePage.jsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

function jsonResponse(result, ok = true) {
  return { ok, json: async () => result };
}

describe("administrator Learning Centre editor", () => {
  it("hides the editor from standard users", () => {
    render(<AdminLearningCentrePage user={{ email: "user@example.com", role: "user" }} onBack={vi.fn()} onSignOut={vi.fn()} onOpenEditor={vi.fn()} />);
    expect(screen.getByRole("alert")).toHaveTextContent("Administrator access is required.");
    expect(screen.queryByLabelText("Lesson title")).not.toBeInTheDocument();
  });

  it("loads categories and lessons and publishes a draft", async () => {
    document.cookie = "ict301_csrf=admin-csrf;path=/";
    const interaction = userEvent.setup();
    const fetchMock = vi.fn((url, options = {}) => {
      if (url.endsWith("/admin/lessons/categories")) {
        return Promise.resolve(jsonResponse({ items: [{ id: 1, name: "Email scams", slug: "email-scams" }] }));
      }
      if (url.endsWith("/admin/lessons") && (!options.method || options.method === "GET")) {
        return Promise.resolve(jsonResponse({ items: [{ id: 1, title: "Draft invoice", category: { id: 1, name: "Email scams" }, summary: "Test", status: "DRAFT", tags: ["fake-invoice"], body: "<p>Test</p>" }] }));
      }
      if (url.endsWith("/1/publish")) {
        return Promise.resolve(jsonResponse({ id: 1, status: "PUBLISHED" }));
      }
      throw new Error(`Unexpected request: ${url}`);
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<AdminLearningCentrePage user={{ email: "admin@example.com", role: "admin" }} lessonId={1} onBack={vi.fn()} onSignOut={vi.fn()} onOpenEditor={vi.fn()} />);

    expect(await screen.findByDisplayValue("Draft invoice")).toBeInTheDocument();
    await interaction.click(screen.getByRole("button", { name: "Publish" }));
    expect(await screen.findByRole("status")).toHaveTextContent("Lesson published.");
  });
});
