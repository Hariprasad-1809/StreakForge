import { useState } from "react";
import API from "../api/axios";
import { Link, useNavigate } from "react-router-dom";

export default function Signup() {
  const navigate = useNavigate();

  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    leetcode_username: "",
    timezone: "Asia/Kolkata",
  });

  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();

    try {
      setLoading(true);
      setMessage("");
      setError("");

      await API.post("/signup", form);

      const storedNames = JSON.parse(
        localStorage.getItem("streakforge_names_by_email") || "{}"
      );
      localStorage.setItem(
        "streakforge_names_by_email",
        JSON.stringify({
          ...storedNames,
          [form.email.toLowerCase()]: form.name.trim(),
        })
      );

      setMessage("Account created. Redirecting to login...");
      setTimeout(() => navigate("/login"), 1200);
    } catch (err) {
      setError(err.response?.data?.detail || "Signup failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="auth-center">
      <form className="well ticks auth-well" onSubmit={handleSubmit}>
        <h1>Create account</h1>
        <p className="form-sub">
          Connect your LeetCode handle and local timezone.
        </p>

        <div className="form-stack">
          <div className="field-group">
            <label className="field-label" htmlFor="signup-name">
              Full name
            </label>
            <input
              id="signup-name"
              className="field-input"
              placeholder="Alex Rivera"
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
          </div>

          <div className="field-group">
            <label className="field-label" htmlFor="signup-email">
              Email
            </label>
            <input
              id="signup-email"
              className="field-input field-input--mono"
              placeholder="you@domain.com"
              type="email"
              required
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
            />
          </div>

          <div className="field-group">
            <label className="field-label" htmlFor="signup-password">
              Password
            </label>
            <input
              id="signup-password"
              className="field-input"
              type="password"
              placeholder="Minimum 6 characters"
              minLength={6}
              required
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
            />
          </div>

          <div className="field-group">
            <label className="field-label" htmlFor="signup-handle">
              LeetCode username
            </label>
            <input
              id="signup-handle"
              className="field-input field-input--mono"
              placeholder="leetcode_handle"
              required
              value={form.leetcode_username}
              onChange={(e) =>
                setForm({ ...form, leetcode_username: e.target.value })
              }
            />
          </div>

          <div className="field-group">
            <label className="field-label" htmlFor="signup-tz">
              Timezone
            </label>
            <select
              id="signup-tz"
              className="field-input field-input--mono"
              value={form.timezone}
              onChange={(e) => setForm({ ...form, timezone: e.target.value })}
            >
              <option value="Asia/Kolkata">Asia/Kolkata</option>
              <option value="America/New_York">America/New_York</option>
              <option value="Europe/London">Europe/London</option>
              <option value="UTC">UTC</option>
            </select>
          </div>

          {message && (
            <p className="status-banner status-banner--success">{message}</p>
          )}
          {error && <p className="status-banner status-banner--error">{error}</p>}

          <button className="btn btn--primary" type="submit" disabled={loading}>
            {loading ? "Creating account..." : "Create account"}
          </button>
        </div>

        <div className="form-footer">
          <span>
            Already registered?{" "}
            <Link to="/login" className="text-link">
              Log in
            </Link>
          </span>
        </div>
      </form>
    </main>
  );
}
