import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import DashboardPage from "./DashboardPage.jsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

function response(result, ok = true) {
  return { ok, json: async () => result };
}

const props = {
  user: { email: "dashboard@example.com", role: "user", totp_enabled: true },
  onOpenSecurity: vi.fn(),
  onOpenEmailCheck: vi.fn(),
  onOpenURLDomainSenderCheck: vi.fn(),
  onOpenKnowledgeLibrary: vi.fn(),
  onOpenLearningCentre: vi.fn(),
  onOpenLearningEditor: vi.fn(),
  onOpenQuizzes: vi.fn(),
  onOpenQuizEditor: vi.fn(),
  onOpenHistory: vi.fn(),
  onOpenLesson: vi.fn(),
  onOpenQuiz: vi.fn(),
  onSignOut: vi.fn(),
};

describe("personal dashboard", () => {
  it("shows KPI tiles, chart text alternative, recent checks and suggestion", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response({
      totals: { total_checks: 12, high_risk_checks: 3, checks_this_month: 5 },
      risk_by_month: [
        { month: "2026-10", "Low risk": 1, "Medium risk": 2, "High risk": 1 },
        { month: "2026-11", "Low risk": 0, "Medium risk": 1, "High risk": 2 },
        { month: "2026-12", "Low risk": 3, "Medium risk": 1, "High risk": 0 },
      ],
      recent_checks: [
        { id: 8, created_at: "2026-12-28T00:00:00Z", input_type: "url", preview: "evil.example/login", risk_level: "High risk" },
      ],
      training: { lessons_read: 2, average_quiz_score: 75 },
      suggested_next_step: {
        type: "lesson",
        title: "How to spot fake web addresses",
        reason: "It matches a recent warning.",
        link: "/learning-centre/lessons/1",
      },
      is_new_user: false,
    })));

    render(<DashboardPage {...props} />);
    expect(await screen.findByText("12")).toBeInTheDocument();
    const highRiskLabel = screen.getAllByText("High risk").find((element) => element.tagName === "SPAN");
    expect(highRiskLabel?.previousElementSibling?.textContent).toBe("3");
    expect(screen.getByText("Risk counts by month")).toBeInTheDocument();
    expect(screen.getAllByText("2026-10").find((element) => element.tagName === "SMALL")).toBeTruthy();
    expect(screen.getByRole("link", { name: "evil.example/login" })).toHaveAttribute("href", "/history/8");
    expect(screen.getByText("How to spot fake web addresses")).toBeInTheDocument();
  });

  it("shows new-user welcome with three actions", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response({
      totals: { total_checks: 0, high_risk_checks: 0, checks_this_month: 0 },
      risk_by_month: [],
      recent_checks: [],
      training: { lessons_read: null, average_quiz_score: null },
      suggested_next_step: { type: "two_factor", title: "Turn on two-step verification", reason: "Protect your account.", link: "/settings/security" },
      is_new_user: true,
    })));

    render(<DashboardPage {...props} />);
    expect(await screen.findByText("Welcome to your cybersecurity dashboard")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Check an email" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Read a lesson" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Turn on two-step verification" })).toBeInTheDocument();
  });

  it("hides training tiles when activity fields are null", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response({
      totals: { total_checks: 0, high_risk_checks: 0, checks_this_month: 0 },
      risk_by_month: [],
      recent_checks: [],
      training: { lessons_read: null, average_quiz_score: null },
      suggested_next_step: { type: "email_check", title: "Check an email", reason: "Start here.", link: "/email-check" },
      is_new_user: true,
    })));

    render(<DashboardPage {...props} />);
    expect(await screen.findByText("Welcome to your cybersecurity dashboard")).toBeInTheDocument();
    expect(screen.queryByText("Lessons read")).not.toBeInTheDocument();
    expect(screen.queryByText("Average quiz score")).not.toBeInTheDocument();
  });
});
