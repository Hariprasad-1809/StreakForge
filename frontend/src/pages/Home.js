import { useContext } from "react";
import { useNavigate } from "react-router-dom";
import { AuthContext } from "../context/AuthContext";

export default function Home() {
  const navigate = useNavigate();
  const { user } = useContext(AuthContext);

  return (
    <main>
      <section className="hero-section">
        <div className="container hero-grid">
          <div className="hero-copy">
            <h1>Keep your daily LeetCode streak alive.</h1>
            <p>
              StreakForge checks your accepted LeetCode submissions in your own
              timezone and sends email reminders before the day closes.
            </p>
            <div className="hero-actions">
              <button
                type="button"
                className="btn btn--primary"
                onClick={() => navigate(user ? "/dashboard" : "/signup")}
              >
                {user ? "Open dashboard" : "Start tracking"}
              </button>
              <button
                type="button"
                className="btn"
                onClick={() => navigate("/about")}
              >
                How it works
              </button>
            </div>
          </div>

          <aside
            className="well ticks instrument-panel"
            aria-label="Daily reminder instrument preview"
          >
            <div className="instrument-header">
              <span className="label-sm">Daily check readout</span>
              <span className="measure instrument-value--sky">Asia/Kolkata</span>
            </div>

            <div className="instrument-row">
              <span className="label-sm">Submission check</span>
              <span className="instrument-value instrument-value--success">
                Accepted today
              </span>
            </div>

            <div className="instrument-row">
              <span className="label-sm">Reminder window</span>
              <span className="instrument-value instrument-value--accent">
                After 20:00 IST
              </span>
            </div>

            <div className="instrument-row">
              <span className="label-sm">Daily limit</span>
              <span className="instrument-value">1 email / day</span>
            </div>

            <div className="instrument-row">
              <span className="label-sm">Source</span>
              <span className="instrument-value">LeetCode GraphQL</span>
            </div>
          </aside>
        </div>
      </section>

      <section className="section-band section-band--raised">
        <div className="container">
          <div className="metrics-grid">
            <div className="metric-cell">
              <span className="label-sm">Evening window</span>
              <div className="metric-figure">
                After 20:00<span className="metric-unit">local</span>
              </div>
              <p className="metric-desc">
                One daily reminder after 8:00 PM in your configured timezone.
              </p>
            </div>

            <div className="metric-cell">
              <span className="label-sm">Verification filter</span>
              <div className="metric-figure">
                Accepted<span className="metric-unit">only</span>
              </div>
              <p className="metric-desc">
                Only accepted LeetCode submissions count toward today.
              </p>
            </div>

            <div className="metric-cell">
              <span className="label-sm">Reset code expiry</span>
              <div className="metric-figure">
                10<span className="metric-unit">min</span>
              </div>
              <p className="metric-desc">
                Six-digit email verification for password recovery.
              </p>
            </div>
          </div>
        </div>
      </section>

      <section className="section-band">
        <div className="container">
          <div className="section-head">
            <div>
              <h2>Daily reminder schedule</h2>
              <p className="section-sub">
                Checks run every 30 minutes UTC and send one reminder per day
                after 20:00 in your local timezone if no accepted solve is found.
              </p>
            </div>
          </div>

          <div className="timeline-axis" aria-label="24-hour reminder window diagram">
            <div className="timeline-labels">
              <span>00:00 local</span>
              <span>12:00 local</span>
              <span>20:00 window</span>
              <span>23:59 local</span>
            </div>
            <div className="timeline-bar">
              <div className="timeline-window timeline-window--evening" />
              <div className="timeline-pin" style={{ left: "83.33%" }} />
            </div>
          </div>

          <div className="ruled-list">
            <div className="ruled-row">
              <span className="measure label-sm">01</span>
              <span className="ruled-row-title">Connect LeetCode handle</span>
              <span className="ruled-row-body">
                Enter your public LeetCode username and local timezone at signup.
              </span>
            </div>
            <div className="ruled-row">
              <span className="measure label-sm">02</span>
              <span className="ruled-row-title">Solve one problem</span>
              <span className="ruled-row-body">
                StreakForge queries recent accepted submissions on LeetCode.
              </span>
            </div>
            <div className="ruled-row">
              <span className="measure label-sm">03</span>
              <span className="ruled-row-title">Automatic evening nudge</span>
              <span className="ruled-row-body">
                If no accepted submission is recorded, a reminder email is sent.
              </span>
            </div>
            <div className="ruled-row">
              <span className="measure label-sm">04</span>
              <span className="ruled-row-title">Review status anytime</span>
              <span className="ruled-row-body">
                Check today&apos;s completion state and last accepted timestamp on your dashboard.
              </span>
            </div>
          </div>
        </div>
      </section>
    </main>
  );
}
