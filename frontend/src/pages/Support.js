import { useState } from "react";
import API from "../api/axios";

export default function Support() {
  const [form, setForm] = useState({ name: "", email: "", message: "" });
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const handleSubmit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setMessage("");
    setError("");

    try {
      await API.post("/support-query", form);
      setMessage("Your query has been submitted.");
      setForm({ name: "", email: "", message: "" });
    } catch (submitError) {
      setError(submitError.response?.data?.detail || "Failed to submit query");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="container page-shell">
      <div className="two-col-grid">
        <section>
          <h1>Support</h1>
          <p className="section-sub">
            Questions about reminder timing, LeetCode username sync, or account
            access? Send a message and we will review it.
          </p>

          <div className="ruled-list" style={{ marginTop: "var(--space-lg)" }}>
            <div className="ruled-row" style={{ gridTemplateColumns: "1fr" }}>
              <span className="ruled-row-title">Account access</span>
              <span className="ruled-row-body">
                Issues with signup, login, or six-digit password reset codes.
              </span>
            </div>
            <div className="ruled-row" style={{ gridTemplateColumns: "1fr" }}>
              <span className="ruled-row-title">Reminder timing</span>
              <span className="ruled-row-body">
                Missing evening emails or timezone mismatch on your dashboard.
              </span>
            </div>
            <div className="ruled-row" style={{ gridTemplateColumns: "1fr" }}>
              <span className="ruled-row-title">Submission sync</span>
              <span className="ruled-row-body">
                Accepted solves not appearing under your configured handle.
              </span>
            </div>
          </div>
        </section>

        <form className="well ticks" onSubmit={handleSubmit}>
          <h2>Send a message</h2>
          <p className="form-sub">Typical response window: within 24 hours.</p>

          <div className="form-stack">
            <div className="field-group">
              <label className="field-label" htmlFor="support-name">
                Name
              </label>
              <input
                id="support-name"
                className="field-input"
                placeholder="Your name"
                required
                value={form.name}
                onChange={(event) =>
                  setForm({ ...form, name: event.target.value })
                }
              />
            </div>

            <div className="field-group">
              <label className="field-label" htmlFor="support-email">
                Email
              </label>
              <input
                id="support-email"
                className="field-input field-input--mono"
                placeholder="you@domain.com"
                type="email"
                required
                value={form.email}
                onChange={(event) =>
                  setForm({ ...form, email: event.target.value })
                }
              />
            </div>

            <div className="field-group">
              <label className="field-label" htmlFor="support-message">
                Issue details
              </label>
              <textarea
                id="support-message"
                className="field-input"
                placeholder="Describe what happened..."
                required
                value={form.message}
                onChange={(event) =>
                  setForm({ ...form, message: event.target.value })
                }
              />
            </div>

            {message && (
              <p className="status-banner status-banner--success">{message}</p>
            )}
            {error && <p className="status-banner status-banner--error">{error}</p>}

            <button className="btn btn--primary" type="submit" disabled={loading}>
              {loading ? "Submitting..." : "Submit query"}
            </button>
          </div>
        </form>
      </div>
    </main>
  );
}
