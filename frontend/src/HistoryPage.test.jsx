import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import HistoryPage from "./HistoryPage.jsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  window.history.replaceState({}, "", "/");
});

function response(result, ok = true) { return { ok, json: async () => result }; }
const user = { email: "history@example.com", role: "user" };
const props = {
  user,
  onBack: vi.fn(),
  onOpenDetail: vi.fn(),
  onOpenEmailCheck: vi.fn(),
  onOpenURLCheck: vi.fn(),
  onSignOut: vi.fn(),
};

describe("history page", () => {
  it("shows brand-new empty state and check actions", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response({
      items: [],
      total: 0,
      total_pages: 0,
      page: 1,
      page_size: 20,
    })));
    render(<HistoryPage {...props} />);
    expect(await screen.findByText("You haven't checked anything yet")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Check an email" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Check a link" })).toBeInTheDocument();
  });

  it("shows no-match state and clears URL filters", async () => {
    window.history.replaceState({}, "", "/history?q=missing&type=email&risk=High%20risk&page=1");
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response({
      items: [],
      total: 0,
      total_pages: 0,
      page: 1,
      page_size: 20,
    })));
    render(<HistoryPage {...props} />);
    expect(await screen.findByText("No checks match these filters")).toBeInTheDocument();
    await userEvent.setup().click(screen.getByRole("button", { name: "Clear filters" }));
    expect(window.location.pathname).toBe("/history");
  });

  it("renders addresses as plain text and keeps detail navigation inert", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response({
      id: 1,
      created_at: "2026-12-28T00:00:00Z",
      input_type: "url",
      risk_level: "High risk",
      result_source: "rules",
      preview: "evil.example/login",
      address_preview: "evil.example/login",
      sender_preview: null,
      warning_signs: ["LOOKALIKE_DOMAIN"],
      findings: [{ warning_sign: "LOOKALIKE_DOMAIN", explanation: "The address resembles a brand." }],
      advice: "Verify separately.",
      sources: ["Rule-based check"],
      ai_completed: false,
    })));
    render(<HistoryPage {...props} historyId={1} />);
    expect(await screen.findByRole("heading", { name: "evil.example/login" })).toBeInTheDocument();
    expect(screen.getByText("Address: evil.example/login")).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "evil.example/login" })).not.toBeInTheDocument();
  });
});
