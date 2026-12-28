import { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || `http://${window.location.hostname}:8000`;

function csrfToken() {
  const cookie = document.cookie.split("; ").find((item) => item.startsWith("ict301_csrf="));
  return cookie ? decodeURIComponent(cookie.slice("ict301_csrf=".length)) : "";
}

export default function ProfilePage({ user, onBack, onOpenSecurity, onSignOut }) {
  const [profile, setProfile] = useState(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [passwordError, setPasswordError] = useState("");
  const [passwordNotice, setPasswordNotice] = useState("");
  const [initialName, setInitialName] = useState("");
  const [initialEmail, setInitialEmail] = useState("");

  const dirty = name !== initialName || email !== initialEmail;

  useEffect(() => {
    if (!dirty) return undefined;
    function beforeUnload(event) {
      event.preventDefault();
      event.returnValue = "";
    }
    window.addEventListener("beforeunload", beforeUnload);
    return () => window.removeEventListener("beforeunload", beforeUnload);
  }, [dirty]);

  useEffect(() => {
    let active = true;
    fetch(`${API_BASE}/users/me/profile`, { credentials: "include", cache: "no-store" })
      .then(async (response) => ({ response, result: await response.json() }))
      .then(({ response, result }) => {
        if (!active) return;
        if (!response.ok) throw new Error(result.detail || "Unable to load profile.");
        setProfile(result);
        setName(result.name || "");
        setEmail(result.email || "");
        setInitialName(result.name || "");
        setInitialEmail(result.email || "");
      })
      .catch((failure) => { if (active) setError(failure.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  async function saveProfile(event) {
    event.preventDefault();
    setError("");
    setNotice("");
    try {
      const response = await fetch(`${API_BASE}/users/me/profile`, {
        method: "PATCH",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": csrfToken(),
        },
        body: JSON.stringify({ name: name.trim(), email: email.trim() }),
      });
      const result = await response.json();
      if (!response.ok) {
        throw new Error(typeof result.detail === "string" ? result.detail : "Unable to save profile.");
      }
      setProfile(result);
      setName(result.name || "");
      setEmail(result.email || "");
      setInitialName(result.name || "");
      setInitialEmail(result.email || "");
      setNotice("Profile updated.");
    } catch (failure) {
      setError(failure.message);
    }
  }

  function passwordRequirements(value) {
    return [
      ["12+ characters", value.length >= 12],
      ["Uppercase", /[A-Z]/.test(value)],
      ["Lowercase", /[a-z]/.test(value)],
      ["Number", /\d/.test(value)],
      ["Symbol", /[^A-Za-z0-9]/.test(value)],
    ];
  }

  async function changePassword(event) {
    event.preventDefault();
    setPasswordError("");
    setPasswordNotice("");
    if (newPassword !== confirmPassword) {
      setPasswordError("Password confirmation does not match");
      return;
    }
    if (newPassword.length < 12) {
      setPasswordError("Password must be at least 12 characters");
      return;
    }
    try {
      const response = await fetch(`${API_BASE}/users/me/password`, {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": csrfToken(),
        },
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
          confirm_password: confirmPassword,
        }),
      });
      const result = await response.json();
      if (!response.ok) {
        throw new Error(typeof result.detail === "string" ? result.detail : "Unable to change password.");
      }
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setPasswordNotice(result.status === "password_changed" ? "Password changed." : "Password changed.");
    } catch (failure) {
      setPasswordError(failure.message);
    }
  }

  function leaveProfile() {
    if (dirty && !window.confirm("Discard unsaved profile changes?")) return;
    onBack();
  }

  return (
    <main className="workspace-shell">
      <header className="workspace-header">
        <button className="workspace-brand workspace-brand-button" type="button" onClick={leaveProfile} aria-label="Return to dashboard">
          <span className="brand-mark" aria-hidden="true">I</span>
          <span>ICT301 <span className="brand-divider">/</span> PROFILE</span>
        </button>
        <div className="workspace-user">
          <span className="workspace-email">{profile?.email || user.email}</span>
          <button className="outline-button" type="button" onClick={onSignOut}>Sign out</button>
        </div>
      </header>

      <section className="workspace-content profile-page" aria-labelledby="profile-title">
        <button className="back-button" type="button" onClick={leaveProfile}>← Dashboard</button>
        <p className="form-kicker">ACCOUNT</p>
        <h1 id="profile-title">My Profile</h1>
        {loading && <p role="status">Loading profile…</p>}
        {error && <p role="alert" className="form-error">{error}</p>}
        {notice && <p role="status" className="form-status">{notice}</p>}

        {profile && (
          <>
            <div className="workspace-section-heading"><h2>Account details</h2><span>READ ONLY</span></div>
            <dl className="profile-details">
              <div><dt>Role</dt><dd>{profile.role}</dd></div>
              <div><dt>Status</dt><dd>{profile.is_active ? "Active" : "Inactive"}</dd></div>
              <div><dt>Member since</dt><dd>{new Date(profile.created_at).toLocaleDateString()}</dd></div>
              <div><dt>Last sign-in</dt><dd>{profile.last_sign_in_at ? new Date(profile.last_sign_in_at).toLocaleString() : "No sign-in recorded"}</dd></div>
            </dl>

            <form className="profile-form" onSubmit={saveProfile}>
              <div className="workspace-section-heading"><h2>Edit profile</h2><span>01</span></div>
              <label htmlFor="profile-name">Name
                <input id="profile-name" value={name} minLength={2} maxLength={100} onChange={(event) => setName(event.target.value)} />
              </label>
              <label htmlFor="profile-email">Email address
                <input id="profile-email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} />
              </label>
              <button className="primary-button" type="submit">Save profile</button>
            </form>

            <form className="profile-form password-form" onSubmit={changePassword}>
              <div className="workspace-section-heading"><h2>Change password</h2><span>02</span></div>
              {passwordError && <p role="alert" className="form-error">{passwordError}</p>}
              {passwordNotice && <p role="status" className="form-success">{passwordNotice}</p>}
              <label htmlFor="current-password">Current password
                <input id="current-password" type="password" autoComplete="current-password" value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} />
              </label>
              <label htmlFor="new-password">New password
                <input id="new-password" type="password" autoComplete="new-password" value={newPassword} onChange={(event) => setNewPassword(event.target.value)} />
              </label>
              <ul className="password-strength" aria-label="Password requirements">
                {passwordRequirements(newPassword).map(([label, met]) => (
                  <li key={label} className={met ? "password-requirement met" : "password-requirement"}>{label}</li>
                ))}
              </ul>
              <label htmlFor="confirm-password">Confirm new password
                <input id="confirm-password" type="password" autoComplete="new-password" value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} />
              </label>
              <button className="primary-button" type="submit">Change password</button>
            </form>

            <div className="workspace-section-heading"><h2>Security</h2><span>02</span></div>
            <button className="workspace-row" type="button" onClick={onOpenSecurity}>
              <span><strong>Two-step verification</strong><small>Manage setup and backup codes</small></span>
              <span className="row-arrow" aria-hidden="true">↗</span>
            </button>
          </>
        )}
      </section>
      <footer className="workspace-footer">PRIVATE BY DESIGN <span /> ICT301 · 2026</footer>
    </main>
  );
}
