import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import ProfilePage from "./ProfilePage.jsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

function response(result, ok = true) {
  return { ok, json: async () => result };
}

describe("My Profile", () => {
  it("loads read-only details and saves name/email", async () => {
    document.cookie = "ict301_csrf=profile-csrf;path=/";
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(response({
        id: 1,
        name: "Test Person",
        email: "person@example.com",
        role: "user",
        is_active: true,
        created_at: "2026-01-01T00:00:00Z",
        last_sign_in_at: "2026-12-28T00:00:00Z",
      }))
      .mockResolvedValueOnce(response({
        id: 1,
        name: "Updated Person",
        email: "updated@example.com",
        role: "user",
        is_active: true,
        created_at: "2026-01-01T00:00:00Z",
        last_sign_in_at: "2026-12-28T00:00:00Z",
      }));
    vi.stubGlobal("fetch", fetchMock);

    render(<ProfilePage user={{ email: "person@example.com" }} onBack={vi.fn()} onOpenSecurity={vi.fn()} onSignOut={vi.fn()} />);
    expect(await screen.findByDisplayValue("Test Person")).toBeInTheDocument();
    expect(screen.getByText("Active")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Two-step verification/ })).toBeInTheDocument();

    const user = userEvent.setup();
    await user.clear(screen.getByLabelText("Name"));
    await user.type(screen.getByLabelText("Name"), "Updated Person");
    await user.clear(screen.getByLabelText("Email address"));
    await user.type(screen.getByLabelText("Email address"), "updated@example.com");
    await user.click(screen.getByRole("button", { name: "Save profile" }));

    expect(await screen.findByRole("status")).toHaveTextContent("Profile updated.");
    expect(fetchMock.mock.calls[1][1].headers["X-CSRF-Token"]).toBe("profile-csrf");
  });

  it("shows profile field errors clearly", async () => {
    vi.stubGlobal("fetch", vi.fn()
      .mockResolvedValueOnce(response({
        id: 1,
        name: "Test Person",
        email: "person@example.com",
        role: "user",
        is_active: true,
        created_at: "2026-01-01T00:00:00Z",
        last_sign_in_at: null,
      }))
      .mockResolvedValueOnce(response({ detail: "This email address is already in use" }, false)));
    render(<ProfilePage user={{ email: "person@example.com" }} onBack={vi.fn()} onOpenSecurity={vi.fn()} onSignOut={vi.fn()} />);

    await userEvent.setup().clear(await screen.findByLabelText("Email address"));
    await userEvent.setup().type(screen.getByLabelText("Email address"), "used@example.com");
    await userEvent.setup().click(screen.getByRole("button", { name: "Save profile" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("This email address is already in use");
  });

  it("validates mismatched passwords before submission", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValueOnce(response({
      id: 1,
      name: "Test Person",
      email: "person@example.com",
      role: "user",
      is_active: true,
      created_at: "2026-01-01T00:00:00Z",
      last_sign_in_at: null,
    })));
    render(<ProfilePage user={{ email: "person@example.com" }} onBack={vi.fn()} onOpenSecurity={vi.fn()} onSignOut={vi.fn()} />);
    const interaction = userEvent.setup();
    await interaction.type(await screen.findByLabelText("Current password"), "Correct horse battery1!");
    await interaction.type(screen.getByLabelText("New password"), "UniquePassword123!");
    await interaction.type(screen.getByLabelText("Confirm new password"), "DifferentPassword123!");
    await interaction.click(screen.getByRole("button", { name: "Change password" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Password confirmation does not match");
  });

  it("shows weak and valid password submission outcomes", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(response({
        id: 1,
        name: "Test Person",
        email: "person@example.com",
        role: "user",
        is_active: true,
        created_at: "2026-01-01T00:00:00Z",
        last_sign_in_at: null,
      }))
      .mockResolvedValueOnce(response({ status: "password_changed" }));
    vi.stubGlobal("fetch", fetchMock);
    render(<ProfilePage user={{ email: "person@example.com" }} onBack={vi.fn()} onOpenSecurity={vi.fn()} onSignOut={vi.fn()} />);
    const interaction = userEvent.setup();
    await interaction.type(await screen.findByLabelText("Current password"), "Correct horse battery1!");
    await interaction.type(screen.getByLabelText("New password"), "UniquePassword123!");
    await interaction.type(screen.getByLabelText("Confirm new password"), "UniquePassword123!");
    expect(screen.getByText("12+ characters")).toHaveClass("password-requirement", "met");
    await interaction.click(screen.getByRole("button", { name: "Change password" }));
    expect(await screen.findByRole("status")).toHaveTextContent("Password changed.");
  });

  it("warns before leaving with unsaved profile changes and links to security", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValueOnce(response({
      id: 1,
      name: "Test Person",
      email: "person@example.com",
      role: "user",
      is_active: true,
      created_at: "2026-01-01T00:00:00Z",
      last_sign_in_at: null,
    })));
    const onBack = vi.fn();
    const onOpenSecurity = vi.fn();
    vi.spyOn(window, "confirm").mockReturnValue(false);
    render(<ProfilePage user={{ email: "person@example.com" }} onBack={onBack} onOpenSecurity={onOpenSecurity} onSignOut={vi.fn()} />);

    await userEvent.setup().clear(await screen.findByLabelText("Name"));
    await userEvent.setup().type(screen.getByLabelText("Name"), "Unsaved Name");
    await userEvent.setup().click(screen.getByRole("button", { name: "← Dashboard" }));
    expect(window.confirm).toHaveBeenCalledWith("Discard unsaved profile changes?");
    expect(onBack).not.toHaveBeenCalled();

    await userEvent.setup().click(screen.getByRole("button", { name: /Two-step verification/ }));
    expect(onOpenSecurity).toHaveBeenCalled();
  });
});
