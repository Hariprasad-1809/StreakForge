import { useContext, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import API from "../api/axios";
import ActivityHeatmap from "../components/ActivityHeatmap";
import { AuthContext } from "../context/AuthContext";

export default function Dashboard() {
  const { logout } = useContext(AuthContext);
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loadError, setLoadError] = useState("");
  const [deleteLoading, setDeleteLoading] = useState(false);
  const [deleteError, setDeleteError] = useState("");

  useEffect(() => {
    API.get("/dashboard")
      .then((res) => setData(res.data))
      .catch((err) => {
        if (err.response?.status === 401) {
          logout();
          navigate("/login");
          return;
        }
        setLoadError(err.response?.data?.detail || "Failed to load dashboard");
      });
  }, [logout, navigate]);

  if (loadError) {
    return (
      <main className="auth-center">
        <div className="well ticks auth-well">
          <h1>Dashboard unavailable</h1>
          <p className="status-banner status-banner--error" style={{ marginTop: "16px" }}>
            {loadError}
          </p>
        </div>
      </main>
    );
  }

  if (!data) {
    return (
      <main className="container page-shell">
        <p className="measure label-sm">Loading dashboard readout...</p>
      </main>
    );
  }

  const status = String(data.today_status || "unknown").toLowerCase();
  const isSolvedToday =
    status.includes("completed") ||
    status.includes("done") ||
    status.includes("solved");

  const storedNames = JSON.parse(
    localStorage.getItem("streakforge_names_by_email") || "{}"
  );
  const emailKey = (data.email || "").toLowerCase();
  const localName = storedNames[emailKey];
  const fallbackName = data.email ? data.email.split("@")[0] : "Developer";
  const displayName = (localName || fallbackName || "Developer").trim();

  const handleDeleteAccount = async () => {
    const confirmed = window.confirm(
      "Delete your account permanently? This cannot be undone."
    );

    if (!confirmed) return;

    try {
      setDeleteLoading(true);
      setDeleteError("");
      await API.delete("/delete-account");

      const namesMap = JSON.parse(
        localStorage.getItem("streakforge_names_by_email") || "{}"
      );
      delete namesMap[emailKey];
      localStorage.setItem("streakforge_names_by_email", JSON.stringify(namesMap));

      logout();
      navigate("/signup");
    } catch (error) {
      setDeleteError(
        error.response?.data?.detail || "Failed to delete account"
      );
    } finally {
      setDeleteLoading(false);
    }
  };

  return (
    <main className="container page-shell">
      <section className="dash-header">
        <div>
          <h1>Welcome back, {displayName}</h1>
          <p>
            Live LeetCode submission status and daily reminder state for your account.
          </p>
        </div>
        <span className="measure label-sm">
          {isSolvedToday ? "Status: Completed" : "Status: Pending"}
        </span>
      </section>

      <div style={{ marginTop: "20px", display: "flex", justifyContent: "flex-end" }}>
        <Link to="/analytics" className="btn btn--sm">
          View full analytics
        </Link>
      </div>

      <section className="kpi-grid" aria-label="Account status metrics">
        <article className="kpi-cell">
          <span className="label-sm">Today&apos;s status</span>
          <p
            className={
              isSolvedToday
                ? "kpi-value kpi-value--success"
                : "kpi-value kpi-value--pending"
            }
          >
            {isSolvedToday ? "Completed" : "Not completed"}
          </p>
        </article>

        <article className="kpi-cell">
          <span className="label-sm">Last accepted</span>
          <p className="kpi-value">{data.last_submission_date || "No record"}</p>
        </article>

        <article className="kpi-cell">
          <span className="label-sm">Reminder email</span>
          <p className="kpi-value">
            {data.reminder_sent ? "Sent today" : "Not sent yet"}
          </p>
        </article>

        <article className="kpi-cell">
          <span className="label-sm">Account email</span>
          <p className="kpi-value">{data.email}</p>
        </article>
      </section>

      <div style={{ marginTop: "20px" }}>
        <ActivityHeatmap />
      </div>

      <section className="dash-panels">
        <article className="well ticks">
          <h2>Daily checklist</h2>
          <ul className="dash-list">
            <li>Solve at least one problem and verify an Accepted verdict.</li>
            <li>Review edge cases and time complexity before closing.</li>
            <li>Submit before your 20:00 local reminder check.</li>
          </ul>
        </article>

        <article className="well">
          <h2>Reminder schedule</h2>
          <p className="form-sub">
            Automated checks run against your LeetCode profile and send an email
            only when no accepted submission is found for today.
          </p>
          <ul className="dash-list">
            <li>
              <span className="measure">After 20:00 local</span> — Daily reminder sent if no accepted solve is found today
            </li>
            <li>
              <span className="measure">1 email / day</span> — Never duplicates once sent for the current day
            </li>
          </ul>
        </article>
      </section>

      <section className="well danger-well">
        <div>
          <h2>Danger zone</h2>
          <p>
            Permanently delete your StreakForge profile, stored reset codes, and
            support history.
          </p>
          {deleteError && (
            <p className="status-banner status-banner--error" style={{ marginTop: "12px" }}>
              {deleteError}
            </p>
          )}
        </div>
        <button
          className="btn btn--danger"
          type="button"
          onClick={handleDeleteAccount}
          disabled={deleteLoading}
        >
          {deleteLoading ? "Deleting account..." : "Delete account"}
        </button>
      </section>
    </main>
  );
}
