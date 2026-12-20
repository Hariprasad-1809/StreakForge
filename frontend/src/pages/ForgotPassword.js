import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import API from "../api/axios";

export default function ForgotPassword() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    email: "",
    code: "",
    new_password: "",
  });
  const [loadingCode, setLoadingCode] = useState(false);
  const [loadingReset, setLoadingReset] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const requestCode = async () => {
    try {
      setLoadingCode(true);
      setMessage("");
      setError("");

      await API.post("/forgot-password", { email: form.email });
      setMessage("Reset code sent to your email.");
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Failed to send reset code");
    } finally {
      setLoadingCode(false);
    }
  };

  const handleReset = async (event) => {
    event.preventDefault();
    try {
      setLoadingReset(true);
      setMessage("");
      setError("");

      await API.post("/reset-password", {
        email: form.email,
        code: form.code,
        new_password: form.new_password,
      });

      setMessage("Password updated. Redirecting to login...");
      setTimeout(() => navigate("/login"), 1200);
    } catch (resetError) {
      setError(resetError.response?.data?.detail || "Failed to reset password");
    } finally {
      setLoadingReset(false);
    }
  };

  return (
    <main className="auth-center">
      <form className="well ticks auth-well" onSubmit={handleReset}>
        <h1>Reset password</h1>
        <p className="form-sub">
          Request a six-digit verification code, then set a new password.
        </p>

        <div className="form-stack">
          <div className="field-group">
            <label className="field-label" htmlFor="reset-email">
              Email
            </label>
            <input
              id="reset-email"
              className="field-input field-input--mono"
              type="email"
              placeholder="you@domain.com"
              required
              value={form.email}
              onChange={(event) => setForm({ ...form, email: event.target.value })}
            />
          </div>

          <button
            className="btn"
            type="button"
            disabled={loadingCode || !form.email}
            onClick={requestCode}
          >
            {loadingCode ? "Sending code..." : "Send reset code"}
          </button>

          <div className="field-group">
            <label className="field-label" htmlFor="reset-code">
              6-digit code
            </label>
            <input
              id="reset-code"
              className="field-input field-input--mono"
              placeholder="123456"
              required
              value={form.code}
              onChange={(event) => setForm({ ...form, code: event.target.value })}
            />
          </div>

          <div className="field-group">
            <label className="field-label" htmlFor="reset-password">
              New password
            </label>
            <input
              id="reset-password"
              className="field-input"
              type="password"
              placeholder="Minimum 6 characters"
              minLength={6}
              required
              value={form.new_password}
              onChange={(event) =>
                setForm({ ...form, new_password: event.target.value })
              }
            />
          </div>

          {message && (
            <p className="status-banner status-banner--success">{message}</p>
          )}
          {error && <p className="status-banner status-banner--error">{error}</p>}

          <button className="btn btn--primary" type="submit" disabled={loadingReset}>
            {loadingReset ? "Resetting..." : "Reset password"}
          </button>
        </div>

        <div className="form-footer">
          <span>
            Back to{" "}
            <Link to="/login" className="text-link">
              Log in
            </Link>
          </span>
        </div>
      </form>
    </main>
  );
}
