import { useEffect, useState } from "react";
import DashboardPage from "./DashboardPage.jsx";
import RegisterPage from "./RegisterPage.jsx";
import SecuritySettingsPage from "./SecuritySettingsPage.jsx";
import ResetPasswordPage from "./ResetPasswordPage.jsx";
import EmailCheckPage from "./EmailCheckPage.jsx";
import URLDomainSenderCheckPage from "./URLDomainSenderCheckPage.jsx";
import KnowledgeLibraryPage from "./KnowledgeLibraryPage.jsx";

const API_BASE = import.meta.env.VITE_API_BASE_URL || `http://${window.location.hostname}:8000`;
const secureConnection = window.location.protocol === "https:";

function pageForPath(pathname) {
  if (pathname === "/register") return "register";
  if (pathname === "/dashboard") return "dashboard";
  if (pathname === "/settings/security") return "security";
  if (pathname === "/email-check") return "email-check";
  if (pathname === "/url-domain-sender-check") return "url-domain-sender-check";
  if (pathname === "/admin/knowledge-base") return "knowledge-library";
  if (pathname === "/reset-password") return "reset";
  return "signin";
}

function requestedPath() {
  const requested = new URLSearchParams(window.location.search).get("next");
  return requested?.startsWith("/") && !requested.startsWith("//") ? requested : "/";
}

function csrfToken() {
  const cookie = document.cookie.split("; ").find((item) => item.startsWith("ict301_csrf="));
  return cookie ? decodeURIComponent(cookie.slice("ict301_csrf=".length)) : "";
}

export default function App({ onAuthenticated }) {
  const [page, setPage] = useState(() => pageForPath(window.location.pathname));
  const [stage, setStage] = useState("password");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [method, setMethod] = useState("authenticator");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [registered, setRegistered] = useState(new URLSearchParams(window.location.search).get("registered") === "1");
  const [resetComplete, setResetComplete] = useState(new URLSearchParams(window.location.search).get("reset") === "1");
  const [currentUser, setCurrentUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(() => ["dashboard", "security", "email-check", "url-domain-sender-check", "knowledge-library", "register"].includes(pageForPath(window.location.pathname)));
  const [sessionNotice, setSessionNotice] = useState("");
  const [workspaceError, setWorkspaceError] = useState("");

  function navigate(path, replace = false) {
    const url = new URL(path, window.location.origin);
    const destination = `${url.pathname}${url.search}${url.hash}`;
    window.history[replace ? "replaceState" : "pushState"]({}, "", destination);
    const nextPage = pageForPath(url.pathname);
    setPage(nextPage);
    if (["dashboard", "security", "email-check", "url-domain-sender-check", "knowledge-library", "register"].includes(nextPage)) setAuthLoading(true);
    setRegistered(url.searchParams.get("registered") === "1");
    setResetComplete(url.searchParams.get("reset") === "1");
    setWorkspaceError("");
    if (url.pathname === "/" || url.pathname === "/register") setCurrentUser(null);
  }

  useEffect(() => {
    const handlePopState = () => {
      setPage(pageForPath(window.location.pathname));
      setRegistered(new URLSearchParams(window.location.search).get("registered") === "1");
      setResetComplete(new URLSearchParams(window.location.search).get("reset") === "1");
    };
    window.addEventListener("popstate", handlePopState);
    return () => window.removeEventListener("popstate", handlePopState);
  }, []);

  useEffect(() => {
    if (page !== "dashboard" && page !== "security" && page !== "email-check" && page !== "url-domain-sender-check" && page !== "knowledge-library" && page !== "register") {
      setAuthLoading(false);
      return undefined;
    }

    let active = true;
    setAuthLoading(true);
    setWorkspaceError("");
    fetch(`${API_BASE}/auth/me`, { credentials: "include", cache: "no-store" })
      .then(async (response) => {
        const result = await response.json();
        if (!response.ok) {
          const failure = new Error("Unable to verify your session");
          failure.status = response.status;
          failure.detail = result.detail;
          throw failure;
        }
        return result;
      })
      .then((user) => {
        if (!active) return;
        setCurrentUser(user);
        const setupRequired = user.totp_reenrollment_required || (user.role === "admin" && !user.totp_enabled);
        if (page === "register") {
          navigate(setupRequired ? "/settings/security" : "/dashboard", true);
          return;
        }
        if (setupRequired && page !== "security") {
          navigate("/settings/security", true);
        }
      })
      .catch((failure) => {
        if (!active) return;
        if (failure.status === 401) {
          if (page === "register") return;
          const reason = failure.detail?.reason;
          setSessionNotice(
            reason === "inactivity"
              ? "Your session ended after inactivity. Sign in again."
              : reason === "maximum_duration"
                ? "Your session reached its maximum duration. Sign in again."
                : "Sign in to continue.",
          );
          navigate(`/?next=${encodeURIComponent(window.location.pathname)}`, true);
        } else {
          setWorkspaceError("Unable to check your session. Refresh and try again.");
        }
      })
      .finally(() => {
        if (active) setAuthLoading(false);
      });

    return () => { active = false; };
  }, [page]);

  if (page === "register") {
    if (authLoading) return <main className="workspace-loading">Checking sign-in…</main>;
    if (workspaceError) return <main className="workspace-loading"><p role="alert">{workspaceError}</p><button type="button" onClick={() => window.location.reload()}>Retry</button></main>;
    return (
      <RegisterPage onRegistered={() => navigate("/?registered=1")} />
    );
  }

  if (page === "reset") {
    return (
      <ResetPasswordPage onReset={() => navigate("/?reset=1")} />
    );
  }

  async function submit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);

    try {
      const response = stage === "password"
        ? await fetch(`${API_BASE}/auth/login`, {
            method: "POST",
            credentials: "include",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email, password, return_to: requestedPath() }),
          })
        : await fetch(`${API_BASE}/auth/totp/verify`, {
            method: "POST",
            credentials: "include",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ code, method }),
          });
      const result = await response.json();

      if (!response.ok) {
        setError(result.detail || "Unable to sign in. Please try again.");
        return;
      }

      if (result.status === "requires_totp") {
        setStage("verification");
        setPassword("");
        return;
      }

      if (result.status === "requires_totp_setup") {
        navigate("/settings/security");
        return;
      }

      if (result.status === "authenticated") {
        setCode("");
        setMethod("authenticator");
        const requested = requestedPath();
        const destination = result.return_to && result.return_to !== "/"
          ? result.return_to
          : requested !== "/" ? requested : "/dashboard";
        if (onAuthenticated) onAuthenticated(destination);
        else navigate(destination);
      }
    } catch {
      setError("The sign-in service is unavailable. Try again shortly.");
    } finally {
      setBusy(false);
    }
  }

  function returnToPassword() {
    setStage("password");
    setCode("");
    setMethod("authenticator");
    setError("");
  }

  async function signOut() {
    setWorkspaceError("");
    try {
      const response = await fetch(`${API_BASE}/auth/logout`, {
        method: "POST",
        credentials: "include",
        headers: { "X-CSRF-Token": csrfToken() },
      });
      if (!response.ok) throw new Error("Sign out failed");
      setCurrentUser(null);
      setSessionNotice("");
      setStage("password");
      setPassword("");
      setCode("");
      setMethod("authenticator");
      navigate("/");
    } catch {
      setWorkspaceError("Unable to sign out. Please try again.");
    }
  }

  async function refreshUser() {
    const response = await fetch(`${API_BASE}/auth/me`, { credentials: "include", cache: "no-store" });
    const result = await response.json();
    if (!response.ok) throw new Error("Your session has expired. Sign in again.");
    setCurrentUser(result);
    return result;
  }

  function handleEmailCheckSessionExpiry() {
    setSessionNotice("Your session expired. Sign in again.");
    navigate(`/?next=${encodeURIComponent("/email-check")}`);
  }

  function handleURLDomainSenderSessionExpiry() {
    setSessionNotice("Your session expired. Sign in again.");
    navigate(`/?next=${encodeURIComponent("/url-domain-sender-check")}`);
  }

  if (page === "dashboard" || page === "security" || page === "email-check" || page === "url-domain-sender-check" || page === "knowledge-library") {
    if (authLoading) return <main className="workspace-loading" role="status">Checking your session…</main>;
    if (workspaceError && !currentUser) {
      return <main className="workspace-loading"><p role="alert">{workspaceError}</p><button className="back-button" onClick={() => navigate("/")}>Sign in</button></main>;
    }
    if (!currentUser) return null;
    if (page === "knowledge-library" && currentUser.role !== "admin") {
      return (
        <main className="workspace-loading">
          <p role="alert">Administrator access is required to use the knowledge library.</p>
          <button className="back-button" type="button" onClick={() => navigate("/dashboard")}>Return to dashboard</button>
        </main>
      );
    }
    if (page === "dashboard") {
      return (
        <DashboardPage
          user={currentUser}
          onOpenSecurity={() => navigate("/settings/security")}
          onOpenEmailCheck={() => navigate("/email-check")}
          onOpenURLDomainSenderCheck={() => navigate("/url-domain-sender-check")}
          onOpenKnowledgeLibrary={() => navigate("/admin/knowledge-base")}
          onSignOut={signOut}
          error={workspaceError}
        />
      );
    }
    if (page === "email-check") {
      return (
        <EmailCheckPage
          user={currentUser}
          onBack={() => navigate("/dashboard")}
          onSignOut={signOut}
          onSessionExpired={handleEmailCheckSessionExpiry}
        />
      );
    }
    if (page === "url-domain-sender-check") {
      return (
        <URLDomainSenderCheckPage
          user={currentUser}
          onBack={() => navigate("/dashboard")}
          onSignOut={signOut}
          onSessionExpired={handleURLDomainSenderSessionExpiry}
        />
      );
    }
    if (page === "knowledge-library") {
      return (
        <KnowledgeLibraryPage
          user={currentUser}
          onBack={() => navigate("/dashboard")}
          onSignOut={signOut}
        />
      );
    }
    return <SecuritySettingsPage user={currentUser} onBack={() => navigate("/dashboard")} onSignOut={signOut} onRefreshUser={refreshUser} />;
  }

  return (
    <main className="auth-layout">
      <aside className="identity-panel" aria-label="ICT301 account access">
        <div className="brand-lockup">
          <span className="brand-mark" aria-hidden="true">I</span>
          <span>ICT301 <span className="brand-divider">/</span> SECURITY</span>
        </div>

        <div className="identity-content">
          <p className="eyebrow">ACCOUNT ACCESS <span>•</span> 00{stage === "password" ? "1" : "2"}</p>
          <h1>{stage === "password" ? <>Keep your<br />account close.</> : <>One more<br />check.</>}</h1>
          <div className="step-track" aria-label={stage === "password" ? "Step 1 of 2" : "Step 2 of 2"}>
            <div className={`step-line ${stage === "verification" ? "step-line-complete" : ""}`} />
            <div className="step-labels">
              <span className={stage === "password" ? "step-active" : "step-done"}>01 <b>IDENTITY</b></span>
              <span className={stage === "verification" ? "step-active" : ""}>02 <b>VERIFY</b></span>
            </div>
          </div>
        </div>

        <div className="panel-footer">
          <span>PRIVATE BY DESIGN</span>
          <span className="footer-rule" />
          <span>ICT301 · 2026</span>
        </div>
        <div className="panel-grid" aria-hidden="true" />
      </aside>

      <section className="form-panel" aria-labelledby="form-title">
        <div className="form-topline">
          <span>SECURE SIGN-IN</span>
          <span className="status-indicator"><i /> {secureConnection ? "CONNECTION ENCRYPTED" : "LOCAL DEV CONNECTION"}</span>
        </div>

        <div className="form-content">
          <p className="form-kicker">{stage === "password" ? "WELCOME BACK" : "TWO-STEP VERIFICATION"}</p>
          <h2 id="form-title">{stage === "password" ? "Sign in" : "Verify it’s you"}</h2>
          <p className="form-intro">
            {stage === "password"
              ? "Use your registered email and password to continue."
              : "Enter the current code from your authenticator app."}
          </p>

          {sessionNotice && <p className="form-error" role="status">{sessionNotice}</p>}

          {stage === "password" && registered && (
            <p className="form-success" role="status">Account created. Sign in to continue.</p>
          )}
          {stage === "password" && resetComplete && (
            <p className="form-success" role="status">Password reset successful. You can now sign in.</p>
          )}

          <form onSubmit={submit}>
            {stage === "password" ? (
              <>
                <label htmlFor="email">Email address</label>
                <input
                  id="email"
                  name="email"
                  type="email"
                  autoComplete="username"
                  required
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="you@example.com"
                />
                <label htmlFor="password">Password</label>
                <input
                  id="password"
                  name="password"
                  type="password"
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Enter your password"
                />
              </>
            ) : (
              <>
                <div className="method-switch" role="group" aria-label="Verification method">
                  <button
                    type="button"
                    className={method === "authenticator" ? "method-active" : ""}
                    aria-pressed={method === "authenticator"}
                    onClick={() => { setMethod("authenticator"); setCode(""); setError(""); }}
                  >Authenticator app</button>
                  <button
                    type="button"
                    className={method === "backup" ? "method-active" : ""}
                    aria-pressed={method === "backup"}
                    onClick={() => { setMethod("backup"); setCode(""); setError(""); }}
                  >Backup code</button>
                </div>
                <label htmlFor="code">{method === "authenticator" ? "6-digit code" : "Backup code"}</label>
                <input
                  id="code"
                  name="code"
                  type="text"
                  inputMode={method === "authenticator" ? "numeric" : "text"}
                  autoComplete="one-time-code"
                  required
                  maxLength={method === "authenticator" ? 12 : 64}
                  value={code}
                  onChange={(event) => setCode(method === "authenticator" ? event.target.value.replace(/\s/g, "") : event.target.value)}
                  placeholder={method === "authenticator" ? "000 000" : "Enter a saved backup code"}
                />
                <p className="field-note">
                  {method === "authenticator"
                    ? "Codes refresh every 30 seconds. Spaces are okay."
                    : "Each backup code can be used once."}
                </p>
              </>
            )}

            {error && <p className="form-error" role="alert">{error}</p>}

            <button className="submit-button" type="submit" disabled={busy}>
              <span>{busy ? "Checking…" : stage === "password" ? "Continue" : "Verify and sign in"}</span>
              <span className="button-arrow" aria-hidden="true">↗</span>
            </button>
          </form>

          {stage === "verification" && (
            <button className="back-button" type="button" onClick={returnToPassword}>
              Back to password
            </button>
          )}
          {stage === "password" && (
            <div className="auth-links">
              <p className="auth-switch"><a href="/reset-password">Forgot password?</a></p>
              <p className="auth-switch">New here? <a href="/register">Create an account</a></p>
            </div>
          )}
        </div>

        <div className="form-footer">
          <span>Never share your verification code.</span>
          <span>Need help? Contact your administrator.</span>
        </div>
      </section>
    </main>
  );
}