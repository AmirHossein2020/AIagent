import { useEffect, useState } from "react";

import { ApiError, getSession, login, logout, type SessionState } from "./api/client";
import { CustomerPage } from "./pages/CustomerPage";
import { OrderPage } from "./pages/OrderPage";

const PROJECT_NAME = 'Order Desk';

const PAGES = [
  { key: "customer", label: "Customer", render: () => <CustomerPage /> },
  { key: "order", label: "Order", render: () => <OrderPage /> },
];

export function App() {
  const [session, setSession] = useState<SessionState | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [active, setActive] = useState(PAGES.length ? PAGES[0].key : "");

  useEffect(() => {
    getSession()
      .then(setSession)
      .catch((problem) =>
        setError(problem instanceof ApiError ? problem.message : "The session could not be loaded."),
      );
  }, []);

  async function signOut() {
    try {
      await logout();
      setSession({ authenticated: false, user: null, csrf_token: "" });
    } catch (problem) {
      setError(problem instanceof ApiError ? problem.message : "Sign out failed.");
    }
  }

  if (error && !session) {
    return (
      <main className="shell">
        <p role="alert" className="error">{error}</p>
      </main>
    );
  }
  if (!session) {
    return <main className="shell"><p>Loading…</p></main>;
  }
  if (!session.authenticated) {
    return <LoginPage onSignedIn={setSession} />;
  }
  const page = PAGES.find((entry) => entry.key === active) ?? PAGES[0];
  return (
    <div className="shell">
      <header className="topbar">
        <strong>{PROJECT_NAME}</strong>
        <nav>
          {PAGES.map((entry) => (
            <button
              key={entry.key}
              type="button"
              onClick={() => setActive(entry.key)}
              aria-pressed={entry.key === page.key}
            >
              {entry.label}
            </button>
          ))}
        </nav>
        <span>{session.user?.username}</span>
        <button type="button" onClick={() => void signOut()}>Sign out</button>
      </header>
      {error && <p role="alert" className="error">{error}</p>}
      {page ? page.render() : <p>No approved resource is readable for this application.</p>}
    </div>
  );
}

function LoginPage({ onSignedIn }: { onSignedIn: (session: SessionState) => void }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      onSignedIn(await login(username, password));
    } catch (problem) {
      setError(problem instanceof ApiError ? problem.message : "Sign in failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="shell">
      <h1>{PROJECT_NAME}</h1>
      <form onSubmit={submit} className="form">
        <label>
          Username
          <input value={username} onChange={(event) => setUsername(event.target.value)} required autoComplete="username" />
        </label>
        <label>
          Password
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
            autoComplete="current-password"
          />
        </label>
        {error && <p role="alert" className="error">{error}</p>}
        <button type="submit" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
      </form>
    </main>
  );
}
