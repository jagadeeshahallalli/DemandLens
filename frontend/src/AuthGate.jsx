import { useEffect, useState } from "react";
import { TrendingUp, ShieldCheck, LogOut } from "lucide-react";
import { authenticate, setSessionToken } from "./api.js";
import Dashboard from "./App.jsx";

export default function AuthGate() {

  const [mode, setMode] = useState("login");
  const [account, setAccount] = useState(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function logout() {
    setSessionToken("");
    setAccount(null);
    setPassword("");
  }

  useEffect(() => {
    window.addEventListener("demandlens:unauthorized", logout);
    return () => {
      window.removeEventListener("demandlens:unauthorized", logout);
    };
  }, []);

  async function submit(event) {

    event.preventDefault();
    setError("");
    setLoading(true);

    try {

      const data = mode === "register"
        ? { name, email, password }
        : { email, password };

      const result = await authenticate(mode, data);

      setSessionToken(result.token);
      setAccount(result.user);
      setPassword("");

    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  if (account) {
    return (
      <>
        <div className="account-bar">
          <span>Signed in as <strong>{account.name}</strong></span>
          <button onClick={logout}>
            <LogOut size={16} /> Sign out
          </button>
        </div>
        <Dashboard />
      </>
    );
  }

  return (
    <div className="auth-layout">

      <section className="auth-intro">
        <TrendingUp size={45} />
        <h1>DemandLens</h1>
        <h2>Intelligent retail analytics.</h2>
        <p>
          Forecast product demand and make better
          inventory decisions using machine learning.
        </p>
      </section>

      <section className="auth-side">

        <div className="auth-card">

          <ShieldCheck size={35} color="#0f9f90" />

          <h1>
            {mode === "login"
              ? "Welcome back"
              : "Create your account"}
          </h1>

          <p>
            {mode === "login"
              ? "Sign in to your analytics workspace."
              : "Get started with DemandLens."}
          </p>

          {error && <div className="error">{error}</div>}

          <form onSubmit={submit}>

            {mode === "register" && (
              <label>
                Full name
                <input required minLength={2} maxLength={100}
                  autoComplete="name"
                  value={name}
                  onChange={e => setName(e.target.value)} />
              </label>
            )}

            <label>
              Email address
              <input required type="email" maxLength={254}
                autoComplete="email"
                value={email}
                placeholder="you@example.com"
                onChange={e => setEmail(e.target.value)} />
            </label>

            <label>
              Password
              <input required type="password" maxLength={128}
                minLength={mode === "register" ? 12 : 1}
                autoComplete={mode === "register"
                  ? "new-password" : "current-password"}
                value={password}
                placeholder={mode === "register"
                  ? "At least 12 characters" : "Enter password"}
                onChange={e => setPassword(e.target.value)} />
            </label>

            <button className="primary" disabled={loading}>
              {loading ? "Please wait..." :
                mode === "login" ? "Sign in" : "Create account"}
            </button>

          </form>

          <div className="auth-switch">
            {mode === "login"
              ? "Don't have an account?"
              : "Already have an account?"}

            <button disabled={loading} onClick={() => {
              setMode(mode === "login" ? "register" : "login");
              setError("");
              setPassword("");
            }}>
              {mode === "login" ? "Create account" : "Sign in"}
            </button>
          </div>

        </div>

      </section>
    </div>
  );
}
