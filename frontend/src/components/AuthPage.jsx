
import { useState } from "react";
import { authAPI } from "../services/api";
import "./AuthPage.css";

function AuthPage({ onLogin }) {
  const [mode, setMode] = useState("login");

  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const handleChange = (event) => {
    setForm({
      ...form,
      [event.target.name]: event.target.value,
    });
  };

  const switchMode = (nextMode) => {
    if (loading) return;

    setMode(nextMode);
    setError("");
    setSuccess("");
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    if (loading) return;

    setError("");
    setSuccess("");
    setLoading(true);

    try {
      if (mode === "register") {
        await authAPI.register(form);

        setSuccess("Registration successful. Please log in.");
        setMode("login");

        setForm((previous) => ({
          ...previous,
          full_name: "",
          password: "",
        }));
      } else {
        const result = await authAPI.login({
          email: form.email,
          password: form.password,
        });

        localStorage.setItem("access_token", result.access_token);

        const profile = await authAPI.getProfile();

        onLogin(profile);
      }
    } catch (err) {
      localStorage.removeItem("access_token");
      setError(err.message || "Authentication failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="auth-page">
      <section className="auth-card" aria-labelledby="auth-title">
        {/* Brand */}
        <div className="auth-brand">
          <div className="auth-logo" aria-hidden="true">
            K
          </div>

          <div>
            <h2>KnowledgeAI</h2>
            <p>Enterprise Platform</p>
          </div>
        </div>

        {/* Authentication heading */}
        <div className="auth-heading">
          <p className="eyebrow">
            ENTERPRISE KNOWLEDGE INTELLIGENCE
          </p>

          <h1 id="auth-title">
            {mode === "login"
              ? "Welcome back"
              : "Create your account"}
          </h1>

          <p>
            {mode === "login"
              ? "Sign in to access your knowledge workspace."
              : "Register to get started with your workspace."}
          </p>
        </div>

        {/* Authentication form */}
        <form onSubmit={handleSubmit} aria-busy={loading}>
          {mode === "register" && (
            <div className="auth-field">
              <label htmlFor="register-full-name">
                Full name
              </label>

              <input
                id="register-full-name"
                type="text"
                name="full_name"
                value={form.full_name}
                onChange={handleChange}
                placeholder="Enter your full name"
                autoComplete="name"
                minLength={2}
                maxLength={100}
                required
                disabled={loading}
              />
            </div>
          )}

          <div className="auth-field">
            <label htmlFor="auth-email">
              Email address
            </label>

            <input
              id="auth-email"
              type="email"
              name="email"
              value={form.email}
              onChange={handleChange}
              placeholder="you@example.com"
              autoComplete="email"
              required
              disabled={loading}
            />
          </div>

          <div className="auth-field">
            <label htmlFor="auth-password">
              Password
            </label>

            <input
              id="auth-password"
              type="password"
              name="password"
              value={form.password}
              onChange={handleChange}
              placeholder="Enter your password"
              autoComplete={
                mode === "login"
                  ? "current-password"
                  : "new-password"
              }
              minLength={mode === "register" ? 8 : 1}
              maxLength={128}
              required
              disabled={loading}
            />
          </div>

          {/* Error announcement */}
          {error && (
            <div
              className="auth-error"
              role="alert"
              aria-live="assertive"
            >
              {error}
            </div>
          )}

          {/* Success announcement */}
          {success && (
            <div
              className="auth-success"
              role="status"
              aria-live="polite"
            >
              {success}
            </div>
          )}

          {/* Submit */}
          <button
            type="submit"
            className="auth-submit"
            disabled={loading}
            aria-busy={loading}
          >
            {loading
              ? "Please wait..."
              : mode === "login"
                ? "Sign in"
                : "Create account"}
          </button>
        </form>

        {/* Switch authentication mode */}
        <div className="auth-switch">
          {mode === "login" ? (
            <>
              Don't have an account?{" "}

              <button
                type="button"
                onClick={() => switchMode("register")}
                disabled={loading}
              >
                Register
              </button>
            </>
          ) : (
            <>
              Already have an account?{" "}

              <button
                type="button"
                onClick={() => switchMode("login")}
                disabled={loading}
              >
                Sign in
              </button>
            </>
          )}
        </div>

        <p className="auth-security">
          Protected by enterprise role-based access control.
        </p>
      </section>
    </main>
  );
}

export default AuthPage;
