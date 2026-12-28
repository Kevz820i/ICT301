import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App.jsx";
import SecuritySettingsPage from "./SecuritySettingsPage.jsx";

function dashboardPayload(overrides = {}) {
  return {
    totals: { total_checks: 0, high_risk_checks: 0, checks_this_month: 0 },
    risk_by_month: [],
    recent_checks: [],
    training: { lessons_read: null, average_quiz_score: null },
    suggested_next_step: {
      type: "email_check",
      title: "Check an email",
      reason: "Start with a private rule-based email check.",
      link: "/email-check",
    },
    is_new_user: true,
    ...overrides,
  };
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState({}, "", "/");
});

describe("administrator verification reset", () => {
  const admin = { email: "admin@example.com", role: "admin", totp_enabled: true, backup_codes_remaining: 10 };
  const props = { onBack: vi.fn(), onSignOut: vi.fn(), onRefreshUser: vi.fn() };

  it("confirms and submits a reset with the CSRF token", async () => {
    const user = userEvent.setup();
    document.cookie = "ict301_csrf=reset-csrf;path=/";
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ status: "reset" }) });
    vi.stubGlobal("fetch", fetchMock);
    render(<SecuritySettingsPage user={admin} {...props} />);
    await user.type(screen.getByLabelText("Account email"), "person@example.com");
    await user.click(screen.getByRole("button", { name: "Reset verification" }));
    expect(fetchMock).not.toHaveBeenCalled();
    await user.click(screen.getByRole("button", { name: "Confirm reset" }));
    expect(fetchMock).toHaveBeenCalledWith(
      "http://localhost:8000/auth/totp/admin-reset",
      expect.objectContaining({ body: JSON.stringify({ email: "person@example.com" }),
        headers: expect.objectContaining({ "X-CSRF-Token": "reset-csrf" }) }),
    );
    expect(await screen.findByRole("status")).toHaveTextContent("must set up two-step verification again");
  });

  it("shows reset errors and hides the action from standard users", async () => {
    const user = userEvent.setup();
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, json: async () => ({ detail: "Account not found" }) }));
    const { rerender } = render(<SecuritySettingsPage user={admin} {...props} />);
    await user.type(screen.getByLabelText("Account email"), "missing@example.com");
    await user.click(screen.getByRole("button", { name: "Reset verification" }));
    await user.click(screen.getByRole("button", { name: "Confirm reset" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Account not found");
    rerender(<SecuritySettingsPage user={{ ...admin, role: "user" }} {...props} />);
    expect(screen.queryByLabelText("Account email")).not.toBeInTheDocument();
  });

  it("routes an account needing re-enrollment to security setup", async () => {
    window.history.replaceState({}, "", "/dashboard");
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ email: "person@example.com", role: "user", totp_enabled: false, totp_reenrollment_required: true }),
    }));
    render(<App />);
    expect(await screen.findByText("Two-step verification was reset. Set it up again to continue.")).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Dashboard" })).not.toBeInTheDocument();
  });
});

describe("sign-in flow", () => {
  it("submits credentials and returns to the requested local page", async () => {
    const user = userEvent.setup();
    const onAuthenticated = vi.fn();
    window.history.replaceState({}, "", "/?next=%2Ftraining%3Ftab%3Dsaved");
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ status: "authenticated", return_to: "/training?tab=saved" }),
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App onAuthenticated={onAuthenticated} />);

    expect(screen.getByText("LOCAL DEV CONNECTION")).toBeInTheDocument();
    await user.type(screen.getByLabelText("Email address"), "person@example.com");
    await user.type(screen.getByLabelText("Password"), "Correct horse battery1!");
    await user.click(screen.getByRole("button", { name: /continue/i }));

    await waitFor(() => expect(onAuthenticated).toHaveBeenCalledWith("/training?tab=saved"));
    expect(fetchMock.mock.calls[0][0]).toBe("http://localhost:8000/auth/login");
    expect(JSON.parse(fetchMock.mock.calls[0][1].body).return_to).toBe("/training?tab=saved");
  });

  it("moves to second factor and submits a selected backup-code method", async () => {
    const user = userEvent.setup();
    const onAuthenticated = vi.fn();
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ status: "requires_totp" }) })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ status: "authenticated", return_to: "/" }) });
    vi.stubGlobal("fetch", fetchMock);
    render(<App onAuthenticated={onAuthenticated} />);

    await user.type(screen.getByLabelText("Email address"), "person@example.com");
    await user.type(screen.getByLabelText("Password"), "correct horse battery");
    await user.click(screen.getByRole("button", { name: /continue/i }));
    expect(await screen.findByRole("heading", { name: "Verify it’s you" })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Backup code" }));
    await user.type(screen.getByLabelText("Backup code"), "ABCD-EFGH");
    await user.click(screen.getByRole("button", { name: /verify and sign in/i }));

    await waitFor(() => expect(onAuthenticated).toHaveBeenCalledWith("/dashboard"));
    expect(JSON.parse(fetchMock.mock.calls[1][1].body)).toEqual({ code: "ABCD-EFGH", method: "backup" });
  });

  it("clears the verification code after sign-out", async () => {
    const user = userEvent.setup();
    const authState = { id: 1, email: "person@example.com", role: "user", is_active: true, totp_enabled: true };
    vi.stubGlobal("fetch", vi.fn((url) => {
      if (url.endsWith("/auth/login")) {
        return Promise.resolve({ ok: true, json: async () => ({ status: "requires_totp" }) });
      }
      if (url.endsWith("/auth/totp/verify")) {
        return Promise.resolve({ ok: true, json: async () => ({ status: "authenticated", return_to: "/" }) });
      }
      if (url.endsWith("/auth/me")) {
        return Promise.resolve({ ok: true, json: async () => authState });
      }
      if (url.endsWith("/dashboard")) {
        return Promise.resolve({ ok: true, json: async () => dashboardPayload() });
      }
      if (url.endsWith("/auth/logout")) {
        return Promise.resolve({ ok: true, json: async () => ({ status: "signed_out" }) });
      }
      throw new Error(`Unexpected request: ${url}`);
    }));
    render(<App />);
    await user.type(screen.getByLabelText("Email address"), "person@example.com");
    await user.type(screen.getByLabelText("Password"), "correct horse battery");
    await user.click(screen.getByRole("button", { name: /continue/i }));
    await user.click(await screen.findByRole("button", { name: "Backup code" }));
    await user.type(screen.getByLabelText("Backup code"), "ABCD-EFGH");
    await user.click(screen.getByRole("button", { name: /verify and sign in/i }));
    await user.click(await screen.findByRole("button", { name: "Sign out" }));
    await user.type(await screen.findByLabelText("Password"), "correct horse battery");
    await user.click(screen.getByRole("button", { name: /continue/i }));
    expect(await screen.findByLabelText("6-digit code")).toHaveValue("");
    await user.click(screen.getByRole("button", { name: "Backup code" }));
    expect(screen.getByLabelText("Backup code")).toHaveValue("");
  });

  it("normalizes spaces from a pasted authenticator code", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ status: "requires_totp" }) })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ status: "authenticated", return_to: "/" }) });
    vi.stubGlobal("fetch", fetchMock);
    render(<App onAuthenticated={vi.fn()} />);

    await user.type(screen.getByLabelText("Email address"), "person@example.com");
    await user.type(screen.getByLabelText("Password"), "correct horse battery");
    await user.click(screen.getByRole("button", { name: /continue/i }));
    await user.type(await screen.findByLabelText("6-digit code"), "123 456");
    await user.click(screen.getByRole("button", { name: /verify and sign in/i }));

    expect(JSON.parse(fetchMock.mock.calls[1][1].body)).toEqual({ code: "123456", method: "authenticator" });
  });

  it("shows server errors without losing the sign-in form", async () => {
    const user = userEvent.setup();
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: false,
      json: async () => ({ detail: "Email or password is incorrect" }),
    }));
    render(<App />);

    await user.type(screen.getByLabelText("Email address"), "person@example.com");
    await user.type(screen.getByLabelText("Password"), "wrong-password");
    await user.click(screen.getByRole("button", { name: /continue/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Email or password is incorrect");
    expect(screen.getByLabelText("Email address")).toBeInTheDocument();
  });

  it("links to registration and submits email/password before returning to sign-in", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn().mockResolvedValueOnce({
      ok: false, status: 401, json: async () => ({ detail: "Sign-in required" }),
    }).mockResolvedValue({
      ok: true,
      json: async () => ({ id: 7, email: "person@example.com", role: "user", is_active: true }),
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    expect(screen.getByRole("link", { name: "Create an account" })).toHaveAttribute("href", "/register");
    window.history.replaceState({}, "", "/register");
    cleanup();
    render(<App />);

    await user.type(await screen.findByLabelText("Full name"), "Test Person");
    await user.type(screen.getByLabelText("Email address"), "person@example.com");
    await user.type(screen.getByLabelText("Password"), "Correct horse battery1!");
    await user.type(screen.getByLabelText("Verify password"), "Correct horse battery1!");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    await waitFor(() => expect(fetchMock).toHaveBeenCalledWith(
      "http://localhost:8000/auth/register",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ name: "Test Person", email: "person@example.com", password: "Correct horse battery1!" }),
      }),
    ));
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("Account created. Sign in to continue.");
    expect(await screen.findByRole("link", { name: "Create an account" })).toHaveAttribute("href", "/register");
  });

  it("shows registration API errors", async () => {
    const user = userEvent.setup();
    window.history.replaceState({}, "", "/register");
    vi.stubGlobal("fetch", vi.fn().mockResolvedValueOnce({
      ok: false, status: 401, json: async () => ({ detail: "Sign-in required" }),
    }).mockResolvedValue({
      ok: false,
      json: async () => ({ detail: "An account with this email already exists" }),
    }));
    render(<App />);

    await user.type(await screen.findByLabelText("Full name"), "Test Person");
    await user.type(screen.getByLabelText("Email address"), "person@example.com");
    await user.type(screen.getByLabelText("Password"), "Correct horse battery1!");
    await user.type(screen.getByLabelText("Verify password"), "Correct horse battery1!");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent("An account with this email already exists");
  });

  it("renders FastAPI field-validation errors clearly", async () => {
    const user = userEvent.setup();
    window.history.replaceState({}, "", "/register");
    vi.stubGlobal("fetch", vi.fn().mockResolvedValueOnce({
      ok: false, status: 401, json: async () => ({ detail: "Sign-in required" }),
    }).mockResolvedValue({
      ok: false,
      json: async () => ({ detail: [{ msg: "Value error, Password must be at most 72 UTF-8 bytes" }] }),
    }));
    render(<App />);

    await user.type(await screen.findByLabelText("Full name"), "Test Person");
    await user.type(screen.getByLabelText("Email address"), "person@example.com");
    await user.type(screen.getByLabelText("Password"), "Correct horse battery1!");
    await user.type(screen.getByLabelText("Verify password"), "Correct horse battery1!");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Password must be at most 72 UTF-8 bytes");
  });

  it("updates all five password requirement indicators as the password is typed", async () => {
    const user = userEvent.setup();
    window.history.replaceState({}, "", "/register");
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: false, status: 401, json: async () => ({ detail: "Sign-in required" }),
    }));
    render(<App />);

    const password = await screen.findByLabelText("Password");
    const requirements = within(screen.getByRole("list", { name: "Password requirements" }));
    expect(requirements.getAllByRole("listitem")).toHaveLength(5);
    await user.type(password, "Abcdefg1!");
    expect(requirements.getByText("At least 12 characters").closest("li")).toHaveClass("rule-unmet");
    await user.type(password, "abcd");
    expect(requirements.getAllByRole("listitem").every((item) => item.classList.contains("rule-met"))).toBe(true);
  });

  it("blocks registration when verify password does not match", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false, status: 401, json: async () => ({ detail: "Sign-in required" }),
    });
    window.history.replaceState({}, "", "/register");
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    await user.type(await screen.findByLabelText("Full name"), "Test Person");
    await user.type(screen.getByLabelText("Email address"), "person@example.com");
    await user.type(screen.getByLabelText("Password"), "Correct horse battery1!");
    await user.type(screen.getByLabelText("Verify password"), "Correct horse battery2!");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Passwords do not match.");
    expect(fetchMock).not.toHaveBeenCalledWith(
      "http://localhost:8000/auth/register",
      expect.anything(),
    );
  });

  it("redirects signed-in visitors away from registration", async () => {
    window.history.replaceState({}, "", "/register");
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ id: 1, email: "person@example.com", role: "user", is_active: true, totp_enabled: false }),
    }));
    render(<App />);
    expect(await screen.findByRole("heading", { name: "Dashboard" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Register" })).not.toBeInTheDocument();
  });

  it("opens the dashboard after sign-in, navigates to security settings, and signs out", async () => {
    const user = userEvent.setup();
    document.cookie = "ict301_csrf=test-csrf;path=/";
    const authState = { id: 1, email: "person@example.com", role: "user", is_active: true, totp_enabled: false, backup_codes_remaining: 0 };
    let signedOut = false;
    const fetchMock = vi.fn((url) => {
      if (url.endsWith("/auth/login")) {
        return Promise.resolve({ ok: true, json: async () => ({ status: "authenticated", return_to: "/" }) });
      }
      if (url.endsWith("/auth/me")) {
        if (signedOut) {
          return Promise.resolve({ ok: false, status: 401, json: async () => ({ detail: "Sign-in required" }) });
        }
        return Promise.resolve({ ok: true, json: async () => authState });
      }
      if (url.endsWith("/dashboard")) {
        return Promise.resolve({ ok: true, json: async () => dashboardPayload() });
      }
      if (url.endsWith("/auth/logout")) {
        signedOut = true;
        return Promise.resolve({ ok: true, json: async () => ({ status: "signed_out" }) });
      }
      throw new Error(`Unexpected request: ${url}`);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    await user.type(screen.getByLabelText("Email address"), "person@example.com");
    await user.type(screen.getByLabelText("Password"), "Correct horse battery1!");
    await user.click(screen.getByRole("button", { name: /continue/i }));
    expect(await screen.findByRole("heading", { name: "Dashboard" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /security settings/i }));
    expect(await screen.findByRole("heading", { name: "Security settings" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Sign out" }));

    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    const logoutCall = fetchMock.mock.calls.find(([url]) => url.endsWith("/auth/logout"));
    expect(logoutCall[0]).toBe("http://localhost:8000/auth/logout");
    expect(logoutCall[1].headers["X-CSRF-Token"]).toBe("test-csrf");
    expect(window.location.pathname).toBe("/");

    window.history.pushState({}, "", "/dashboard");
    window.dispatchEvent(new PopStateEvent("popstate"));
    expect(await screen.findByText("Sign in to continue.")).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Dashboard" })).not.toBeInTheDocument();
  });

  it("redirects expired protected routes to sign-in with an expiry message", async () => {
    window.history.replaceState({}, "", "/dashboard");
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: false,
      status: 401,
      json: async () => ({ detail: { code: "session_expired", reason: "inactivity" } }),
    }));
    render(<App />);

    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("Your session ended after inactivity");
    expect(window.location.search).toContain("next=%2Fdashboard");
  });

  it("enrolls an authenticator from security settings and reveals backup codes once", async () => {
    const user = userEvent.setup();
    window.history.replaceState({}, "", "/settings/security");
    document.cookie = "ict301_csrf=security-csrf;path=/";
    const userWithoutTotp = { id: 1, email: "person@example.com", role: "user", is_active: true, totp_enabled: false, backup_codes_remaining: 0 };
    const userWithTotp = { ...userWithoutTotp, totp_enabled: true, backup_codes_remaining: 10 };
    const codes = Array.from({ length: 10 }, (_, index) => `CODE${index}-SAFE${index}`);
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => userWithoutTotp })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ secret: "JBSWY3DPEHPK3PXP", qr_code_data_url: "data:image/png;base64,abc" }) })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ status: "enabled", backup_codes: codes }) })
      .mockResolvedValueOnce({ ok: true, json: async () => userWithTotp })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ backup_codes: codes.map((code) => `${code}-NEW`) }) })
      .mockResolvedValueOnce({ ok: true, json: async () => userWithTotp });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    await user.click(await screen.findByRole("button", { name: "Set up authenticator" }));
    expect(await screen.findByRole("img", { name: "Authenticator setup QR code" })).toHaveAttribute("src", "data:image/png;base64,abc");
    expect(screen.getByText("JBSWY3DPEHPK3PXP")).toBeInTheDocument();
    await user.type(screen.getByLabelText("Authenticator code"), "123456");
    await user.click(screen.getByRole("button", { name: "Confirm and enable" }));
    expect(await screen.findByRole("heading", { name: "Your backup codes" })).toBeInTheDocument();
    expect(screen.getAllByRole("listitem")).toHaveLength(10);
    expect(fetchMock.mock.calls[2][1].headers["X-CSRF-Token"]).toBe("security-csrf");

    await user.click(screen.getByRole("button", { name: "Hide codes" }));
    await user.click(screen.getByRole("button", { name: "Generate new backup codes" }));
    await user.click(screen.getByRole("button", { name: "Replace codes" }));
    expect(await screen.findByText("CODE0-SAFE0-NEW")).toBeInTheDocument();
  });

  it("hides two-step disable controls for administrators", async () => {
    window.history.replaceState({}, "", "/settings/security");
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ id: 2, email: "admin@example.com", role: "admin", is_active: true, totp_enabled: true, backup_codes_remaining: 10 }),
    }));
    render(<App />);

    expect(await screen.findByText("Administrator accounts must keep two-step verification enabled.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Turn off two-step verification" })).not.toBeInTheDocument();
  });

  it("requires password and a current code before a user can disable two-step verification", async () => {
    const user = userEvent.setup();
    window.history.replaceState({}, "", "/settings/security");
    document.cookie = "ict301_csrf=disable-csrf;path=/";
    const enrolled = { id: 1, email: "person@example.com", role: "user", is_active: true, totp_enabled: true, backup_codes_remaining: 2 };
    const disabled = { ...enrolled, totp_enabled: false, backup_codes_remaining: 0 };
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => enrolled })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ status: "disabled" }) })
      .mockResolvedValueOnce({ ok: true, json: async () => disabled });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    expect(await screen.findByText("Two or fewer backup codes remain. Generate a new set.")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Turn off two-step verification" }));
    await user.type(screen.getByLabelText("Password"), "Correct horse battery1!");
    await user.type(screen.getByLabelText("Current authenticator code"), "123456");
    await user.click(screen.getByRole("button", { name: "Confirm and turn off" }));

    expect(fetchMock.mock.calls[1][0]).toBe("http://localhost:8000/auth/totp/disable");
    expect(JSON.parse(fetchMock.mock.calls[1][1].body)).toEqual({ password: "Correct horse battery1!", code: "123456" });
    expect(fetchMock.mock.calls[1][1].headers["X-CSRF-Token"]).toBe("disable-csrf");
    expect(await screen.findByText("Two-step verification is off.")).toBeInTheDocument();
  });

  it("submits an authenticator-based password reset and returns to sign-in", async () => {
    const user = userEvent.setup();
    window.history.replaceState({}, "", "/reset-password");
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ status: "Password reset. Sign in with your new password." }),
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    await user.type(screen.getByLabelText("Email address"), "person@example.com");
    await user.type(screen.getByLabelText("Authenticator code"), "123456");
    await user.type(screen.getByLabelText("New password"), "UniqueResetPassword123!");
    await user.type(screen.getByLabelText("Confirm new password"), "UniqueResetPassword123!");
    await user.click(screen.getByRole("button", { name: /reset password/i }));

    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("Password reset successful");
    expect(fetchMock.mock.calls[0][1].body).toContain('UniqueResetPassword123!');
  });

  it("blocks reset submission when the confirmation password differs", async () => {
    const user = userEvent.setup();
    window.history.replaceState({}, "", "/reset-password");
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    await user.type(screen.getByLabelText("Email address"), "person@example.com");
    await user.type(screen.getByLabelText("Authenticator code"), "123456");
    await user.type(screen.getByLabelText("New password"), "UniqueResetPassword123!");
    await user.type(screen.getByLabelText("Confirm new password"), "DifferentPassword123!");
    await user.click(screen.getByRole("button", { name: /reset password/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Passwords do not match");
    expect(fetchMock).not.toHaveBeenCalled();
  });
});

describe("email phishing check", () => {
  it("opens from the dashboard, submits an email, and renders the result and metadata-only history", async () => {
    const user = userEvent.setup();
    window.history.replaceState({}, "", "/dashboard");
    document.cookie = "ict301_csrf=email-csrf;path=/";
    const authState = {
      id: 1,
      email: "person@example.com",
      role: "user",
      is_active: true,
      totp_enabled: false,
      backup_codes_remaining: 0,
    };
    const emailText = "Please enter your password to review account access safely.";
    const fetchMock = vi.fn((url) => {
      if (url.endsWith("/auth/me")) {
        return Promise.resolve({ ok: true, json: async () => authState });
      }
      if (url.endsWith("/dashboard")) {
        return Promise.resolve({ ok: true, json: async () => dashboardPayload() });
      }
      if (url.endsWith("/detection/email-checks")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            items: [{
              id: 5,
              created_at: "2026-12-26T09:00:00Z",
              score: 15,
              risk_level: "Low risk",
              warning_signs: ["URGENCY_LANGUAGE"],
              result_source: "rules",
            }],
          }),
        });
      }
      if (url.endsWith("/detection/email-check")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            id: 6,
            created_at: "2026-12-26T09:05:00Z",
            score: 70,
            risk_level: "High risk",
            findings: [{
              warning_sign: "CREDENTIAL_REQUEST",
              explanation: "The message asks for a password or authentication code.",
            }],
            result_source: "rules",
            lesson_links: [{
              id: 3,
              title: "A plain-English guide to password managers",
              slug: "use-a-password-manager",
              link: "/learning-centre/lessons/3",
              read: false,
            }],
          }),
        });
      }
      throw new Error(`Unexpected request: ${url}`);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    await user.click(await screen.findByRole("button", { name: /check an email/i }));
    expect(await screen.findByRole("heading", { name: "Check an email" })).toBeInTheDocument();
    expect(await screen.findByText(/Warning signs: URGENCY_LANGUAGE/)).toBeInTheDocument();
    expect(screen.getByText(/Your message is processed for this check and then discarded/)).toBeInTheDocument();

    await user.type(screen.getByLabelText("Email message"), emailText);
    await user.click(screen.getByRole("button", { name: /check email/i }));

    expect(await screen.findByRole("heading", { name: "Analysis result" })).toBeInTheDocument();
    expect(screen.getByText("The message asks for a password or authentication code.")).toBeInTheDocument();
    expect(screen.getByText("Do not click links or reply. Contact the organization using a trusted phone number or website.")).toBeInTheDocument();
    expect(screen.getByText("Automated checks can be wrong. Treat this result as guidance, not a guarantee.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "A plain-English guide to password managers" })).toHaveAttribute(
      "href",
      "/learning-centre/lessons/3",
    );
    expect(screen.getByLabelText("Email message")).toHaveValue("");
    expect(screen.queryByText(emailText)).not.toBeInTheDocument();
    expect(screen.getByText(/Warning signs: CREDENTIAL_REQUEST/)).toBeInTheDocument();

    const emailCall = fetchMock.mock.calls.find(([url]) => url.endsWith("/detection/email-check"));
    expect(emailCall[0]).toBe("http://localhost:8000/detection/email-check");
    expect(emailCall[1].headers["X-CSRF-Token"]).toBe("email-csrf");
    expect(JSON.parse(emailCall[1].body)).toEqual({ email_text: emailText });
  });
});

describe("URL, domain, and sender check", () => {
  it("opens from the dashboard, displays values as inert text, and clears them", async () => {
    const user = userEvent.setup();
    window.history.replaceState({}, "", "/dashboard");
    document.cookie = "ict301_csrf=url-csrf;path=/";
    const authState = {
      id: 1,
      email: "person@example.com",
      role: "user",
      is_active: true,
      totp_enabled: false,
      backup_codes_remaining: 0,
    };
    const urlResult = {
      id: 20,
      score: 20,
      risk_level: "Low risk",
      findings: [{
        warning_sign: "SHORTENED_URL",
        explanation: "The address is shortened and hides its destination.",
      }],
      result_source: "rules",
    };
    const senderResult = {
      id: 21,
      score: 95,
      risk_level: "High risk",
      findings: [
        { warning_sign: "SENDER_ADDRESS_MISMATCH", explanation: "The sender address does not fit the claimed sender." },
        { warning_sign: "DISPLAY_NAME_DOMAIN_MISMATCH", explanation: "The display name and address domain do not match." },
        { warning_sign: "BRAND_IMPERSONATION", explanation: "The sender appears to imitate a known brand." },
        { warning_sign: "REPLY_TO_MISMATCH", explanation: "The reply-to address differs from the sender address." },
      ],
      result_source: "rules",
    };
    const fetchMock = vi.fn((url, options = {}) => {
      if (url.endsWith("/auth/me")) return Promise.resolve({ ok: true, json: async () => authState });
      if (url.endsWith("/dashboard")) {
        return Promise.resolve({ ok: true, json: async () => dashboardPayload() });
      }
      if (url.endsWith("/detection/url-domain-sender-check")) {
        const request = JSON.parse(options.body);
        return Promise.resolve({
          ok: true,
          json: async () => request.input_type === "sender" ? senderResult : urlResult,
        });
      }
      throw new Error(`Unexpected request: ${url}`);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    await user.click(await screen.findByRole("button", { name: /check a link, domain, or sender/i }));
    expect(await screen.findByRole("heading", { name: "Check a link, domain, or sender" })).toBeInTheDocument();
    expect(screen.getByText(/Submitted values are checked locally and are never saved/)).toBeInTheDocument();
    const url = "https://bit.ly/example";
    await user.type(screen.getByLabelText("URL"), url);
    await user.click(screen.getByRole("button", { name: "Check url" }));

    const urlValue = await screen.findByLabelText("URL value");
    expect(urlValue).toHaveTextContent(url);
    expect(urlValue.querySelector("a")).toBeNull();
    expect(urlValue.querySelector("mark")).toHaveTextContent("bit.ly");
    expect(screen.getByLabelText("URL")).toHaveValue("");
    expect(fetchMock.mock.calls.find(([, options]) => options?.body)?.[0])
      .toBe("http://localhost:8000/detection/url-domain-sender-check");
    const urlRequest = JSON.parse(fetchMock.mock.calls.find(([, options]) => options?.body)[1].body);
    expect(urlRequest).toEqual({ input_type: "url", value: url });
    expect(fetchMock.mock.calls.find(([, options]) => options?.body)[1].headers["X-CSRF-Token"]).toBe("url-csrf");

    await user.click(screen.getByRole("button", { name: "Clear result and inspected values" }));
    expect(screen.queryByLabelText("URL value")).not.toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Analysis result" })).not.toBeInTheDocument();

    await user.selectOptions(screen.getByLabelText("What would you like to check?"), "sender");
    const senderAddress = "billing@attacker.example";
    const displayName = "PayPal Support";
    const replyTo = "reply@other.example";
    await user.type(screen.getByLabelText("Sender email address"), senderAddress);
    await user.type(screen.getByLabelText("Display name (optional)"), displayName);
    await user.type(screen.getByLabelText("Reply-to address (optional)"), replyTo);
    await user.click(screen.getByRole("button", { name: "Check sender" }));

    const senderValue = await screen.findByLabelText("Sender address value");
    expect(senderValue).toHaveTextContent(senderAddress);
    expect(senderValue.querySelector("a")).toBeNull();
    expect(senderValue.querySelector("mark")).toHaveTextContent(senderAddress);
    expect(screen.getByLabelText("Display name value").querySelector("mark")).toHaveTextContent(displayName);
    expect(screen.getByLabelText("Reply-to address value").querySelector("mark")).toHaveTextContent(replyTo);
    expect(screen.getByText("Do not open the address or reply. Verify the sender through a separate, trusted channel.")).toBeInTheDocument();
    const senderRequest = JSON.parse(fetchMock.mock.calls.filter(([, options]) => options?.body)[1][1].body);
    expect(senderRequest).toEqual({
      input_type: "sender",
      sender_address: senderAddress,
      display_name: displayName,
      reply_to: replyTo,
    });

    await user.click(screen.getByRole("button", { name: "← Dashboard" }));
    expect(await screen.findByRole("heading", { name: "Dashboard" })).toBeInTheDocument();
    expect(screen.queryByText(senderAddress)).not.toBeInTheDocument();
  });
});

describe("administrator knowledge library route", () => {
  it("shows the library entry to administrators and opens the protected route", async () => {
    const user = userEvent.setup();
    window.history.replaceState({}, "", "/dashboard");
    const admin = {
      id: 2,
      email: "admin@example.com",
      role: "admin",
      is_active: true,
      totp_enabled: true,
    };
    const fetchMock = vi.fn((url) => {
      if (url.endsWith("/auth/me")) return Promise.resolve({ ok: true, json: async () => admin });
      if (url.endsWith("/dashboard")) {
        return Promise.resolve({ ok: true, json: async () => dashboardPayload() });
      }
      if (url.endsWith("/admin/knowledge-base/documents")) {
        return Promise.resolve({ ok: true, json: async () => ({ items: [] }) });
      }
      throw new Error(`Unexpected request: ${url}`);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    await user.click(await screen.findByRole("button", { name: /manage knowledge library/i }));
    expect(await screen.findByRole("heading", { name: "Knowledge library" })).toBeInTheDocument();
    expect(window.location.pathname).toBe("/admin/knowledge-base");
    expect(fetchMock.mock.calls.some(([url]) => url.endsWith("/admin/knowledge-base/documents"))).toBe(true);
  });

  it("refuses direct access for standard users without requesting library data", async () => {
    window.history.replaceState({}, "", "/admin/knowledge-base");
    const standardUser = {
      id: 1,
      email: "person@example.com",
      role: "user",
      is_active: true,
      totp_enabled: false,
    };
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => standardUser,
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Administrator access is required");
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });
});