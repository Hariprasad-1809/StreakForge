import { useCallback, useContext, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import API from "../api/axios";
import ActivityHeatmap from "../components/ActivityHeatmap";
import { AuthContext } from "../context/AuthContext";

const PERIODS = [
  { id: "30d", label: "30 days" },
  { id: "90d", label: "90 days" },
  { id: "365d", label: "365 days" },
  { id: "all", label: "All recorded" },
];

export default function Analytics() {
  const { logout } = useContext(AuthContext);
  const navigate = useNavigate();

  const [period, setPeriod] = useState("30d");
  const [overview, setOverview] = useState(null);
  const [weekly, setWeekly] = useState(null);
  const [monthly, setMonthly] = useState(null);
  const [difficulty, setDifficulty] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadAnalytics = useCallback(
    async (selectedPeriod) => {
      try {
        setLoading(true);
        setError("");
        const [ovRes, wkRes, moRes, dfRes] = await Promise.all([
          API.get("/analytics/overview", { params: { period: selectedPeriod } }),
          API.get("/analytics/weekly", { params: { weeks: 8 } }),
          API.get("/analytics/monthly", { params: { months: 6 } }),
          API.get("/analytics/difficulty", { params: { period: selectedPeriod } }),
        ]);
        setOverview(ovRes.data);
        setWeekly(wkRes.data);
        setMonthly(moRes.data);
        setDifficulty(dfRes.data);
      } catch (err) {
        if (err.response?.status === 401) {
          logout();
          navigate("/login");
          return;
        }
        setError(err.response?.data?.detail || "Failed to load analytics");
      } finally {
        setLoading(false);
      }
    },
    [logout, navigate]
  );

  useEffect(() => {
    loadAnalytics(period);
  }, [period, loadAnalytics]);

  if (loading) {
    return (
      <main className="container page-shell" aria-busy="true">
        <div className="dash-header">
          <div>
            <h1>Coding analytics</h1>
            <p>Loading metrics, streaks, and activity charts...</p>
          </div>
        </div>
        <div className="kpi-grid" style={{ marginTop: "20px" }}>
          {[0, 1, 2, 3].map((idx) => (
            <div key={idx} className="kpi-cell">
              <div className="skeleton-block" style={{ height: "54px" }} />
            </div>
          ))}
        </div>
        <div className="dash-panels">
          <div className="skeleton-block" style={{ height: "220px" }} />
          <div className="skeleton-block" style={{ height: "220px" }} />
        </div>
      </main>
    );
  }

  if (error) {
    return (
      <main className="container page-shell">
        <div className="well ticks">
          <h1>Analytics unavailable</h1>
          <p className="status-banner status-banner--error" style={{ marginTop: "12px" }}>
            {error}
          </p>
          <button
            type="button"
            className="btn btn--primary"
            style={{ marginTop: "16px" }}
            onClick={() => loadAnalytics(period)}
          >
            Retry
          </button>
        </div>
      </main>
    );
  }

  if (!overview) return null;

  const weekItems = weekly?.weeks || [];
  const maxWeekly = Math.max(1, ...weekItems.map((w) => w.problems_solved));

  const monthItems = monthly?.months || [];
  const maxMonthly = Math.max(1, ...monthItems.map((m) => m.problems_solved));

  const diffTotal = difficulty?.total || 0;
  const easyPct = diffTotal ? Math.round((difficulty.easy / diffTotal) * 100) : 0;
  const medPct = diffTotal ? Math.round((difficulty.medium / diffTotal) * 100) : 0;
  const hardPct = diffTotal ? Math.round((difficulty.hard / diffTotal) * 100) : 0;
  const unknownPct = diffTotal ? Math.max(0, 100 - easyPct - medPct - hardPct) : 0;

  const wc = overview.week_comparison;
  const hasRecords = overview.data_availability?.has_records;

  return (
    <main className="container page-shell">
      <section className="dash-header">
        <div>
          <h1>Coding analytics</h1>
          <p>
            Timezone: <span className="measure">{overview.timezone}</span>
            {overview.data_availability?.earliest_recorded_date
              ? ` · Recorded since ${overview.data_availability.earliest_recorded_date}`
              : " · No recorded submissions yet"}
          </p>
        </div>

        <div className="period-tabs" role="tablist" aria-label="Analytics period filter">
          {PERIODS.map((p) => (
            <button
              key={p.id}
              type="button"
              role="tab"
              aria-selected={period === p.id}
              className={period === p.id ? "btn btn--sm btn--primary" : "btn btn--sm"}
              onClick={() => setPeriod(p.id)}
            >
              {p.label}
            </button>
          ))}
        </div>
      </section>

      {overview.data_availability?.sync_warning && (
        <p className="status-banner" style={{ marginTop: "16px" }}>
          {overview.data_availability.sync_warning}
        </p>
      )}

      {!hasRecords && (
        <section className="well" style={{ marginTop: "20px" }}>
          <h2>No recorded activity yet</h2>
          <p className="form-sub">
            {overview.data_availability?.note} Solve at least one problem on
            LeetCode and refresh to begin building your analytics history.
          </p>
        </section>
      )}

      <section className="kpi-grid" aria-label="Primary analytics metrics">
        <article className="kpi-cell">
          <span className="label-sm">Total problems solved</span>
          <p className="kpi-value">{overview.total_problems_solved}</p>
        </article>
        <article className="kpi-cell">
          <span className="label-sm">Current streak</span>
          <p className="kpi-value kpi-value--success">
            {overview.current_streak} {overview.current_streak === 1 ? "day" : "days"}
          </p>
          <span className="label-sm" style={{ fontSize: "0.78rem" }}>
            {overview.solved_today ? "Solved today" : "Not solved today"}
          </span>
        </article>
        <article className="kpi-cell">
          <span className="label-sm">Longest streak</span>
          <p className="kpi-value">
            {overview.longest_streak} {overview.longest_streak === 1 ? "day" : "days"}
          </p>
        </article>
        <article className="kpi-cell">
          <span className="label-sm">Consistency ({period})</span>
          <p className="kpi-value">
            {hasRecords ? `${overview.consistency_percentage}%` : "Unavailable"}
          </p>
        </article>
      </section>

      <section className="kpi-grid" aria-label="Activity volume metrics">
        <article className="kpi-cell">
          <span className="label-sm">This week</span>
          <p className="kpi-value">{overview.weekly_activity}</p>
        </article>
        <article className="kpi-cell">
          <span className="label-sm">This month</span>
          <p className="kpi-value">{overview.monthly_activity}</p>
        </article>
        <article className="kpi-cell">
          <span className="label-sm">Avg / week ({period})</span>
          <p className="kpi-value">{overview.avg_problems_per_week}</p>
        </article>
        <article className="kpi-cell">
          <span className="label-sm">Total active days</span>
          <p className="kpi-value">{overview.total_active_days}</p>
        </article>
      </section>

      <div style={{ marginTop: "24px" }}>
        <ActivityHeatmap />
      </div>

      <section className="dash-panels">
        <article className="well" aria-label="Weekly activity bar chart">
          <div className="chart-head">
            <h2>Weekly activity</h2>
            <span className="measure label-sm">Last 8 weeks</span>
          </div>
          <div className="bar-chart">
            {weekItems.map((w) => {
              const heightPct = Math.round((w.problems_solved / maxWeekly) * 100);
              return (
                <div key={w.week_start} className="bar-col">
                  <span className="bar-value measure">{w.problems_solved}</span>
                  <div className="bar-track">
                    <div
                      className="bar-fill"
                      style={{ height: `${w.problems_solved > 0 ? Math.max(8, heightPct) : 0}%` }}
                      title={`${w.week_start} to ${w.week_end}: ${w.problems_solved} solved`}
                    />
                  </div>
                  <span className="bar-label measure">{w.label}</span>
                </div>
              );
            })}
          </div>
        </article>

        <article className="well" aria-label="Monthly progress bar chart">
          <div className="chart-head">
            <h2>Monthly progress</h2>
            <span className="measure label-sm">Last 6 months</span>
          </div>
          <div className="bar-chart">
            {monthItems.map((m) => {
              const heightPct = Math.round((m.problems_solved / maxMonthly) * 100);
              return (
                <div key={m.month} className="bar-col">
                  <span className="bar-value measure">{m.problems_solved}</span>
                  <div className="bar-track">
                    <div
                      className="bar-fill bar-fill--sky"
                      style={{ height: `${m.problems_solved > 0 ? Math.max(8, heightPct) : 0}%` }}
                      title={`${m.label}: ${m.problems_solved} solved across ${m.active_days} active days`}
                    />
                  </div>
                  <span className="bar-label measure">{m.label.split(" ")[0]}</span>
                </div>
              );
            })}
          </div>
        </article>
      </section>

      <section className="dash-panels">
        <article className="well" aria-label="Difficulty distribution">
          <div className="chart-head">
            <h2>Difficulty distribution ({period})</h2>
            <span className="measure label-sm">{diffTotal} total</span>
          </div>

          {diffTotal === 0 ? (
            <p className="form-sub" style={{ marginTop: "12px" }}>
              No difficulty data recorded for this period yet.
            </p>
          ) : (
            <>
              <div className="diff-bar" role="img" aria-label={`Easy ${easyPct}%, Medium ${medPct}%, Hard ${hardPct}%`}>
                {easyPct > 0 && (
                  <div className="diff-seg diff-seg--easy" style={{ width: `${easyPct}%` }} />
                )}
                {medPct > 0 && (
                  <div className="diff-seg diff-seg--medium" style={{ width: `${medPct}%` }} />
                )}
                {hardPct > 0 && (
                  <div className="diff-seg diff-seg--hard" style={{ width: `${hardPct}%` }} />
                )}
                {unknownPct > 0 && (
                  <div className="diff-seg diff-seg--unknown" style={{ width: `${unknownPct}%` }} />
                )}
              </div>

              <ul className="dash-list" style={{ marginTop: "16px" }}>
                <li className="diff-row">
                  <span>Easy</span>
                  <span className="measure">{difficulty.easy} ({easyPct}%)</span>
                </li>
                <li className="diff-row">
                  <span>Medium</span>
                  <span className="measure">{difficulty.medium} ({medPct}%)</span>
                </li>
                <li className="diff-row">
                  <span>Hard</span>
                  <span className="measure">{difficulty.hard} ({hardPct}%)</span>
                </li>
                {difficulty.unknown > 0 && (
                  <li className="diff-row">
                    <span>Unavailable difficulty</span>
                    <span className="measure">{difficulty.unknown} ({unknownPct}%)</span>
                  </li>
                )}
              </ul>
            </>
          )}
        </article>

        <article className="well" aria-label="Current vs previous week comparison">
          <div className="chart-head">
            <h2>Week-over-week comparison</h2>
            <span className="measure label-sm">
              {wc.delta >= 0 ? `+${wc.delta}` : wc.delta} problems
            </span>
          </div>

          <ul className="dash-list" style={{ marginTop: "12px" }}>
            <li className="diff-row">
              <span>Current week</span>
              <span className="measure">{wc.current_week}</span>
            </li>
            <li className="diff-row">
              <span>Previous week</span>
              <span className="measure">{wc.previous_week}</span>
            </li>
            <li className="diff-row">
              <span>Change</span>
              <span className="measure">
                {wc.percent_change !== null
                  ? `${wc.percent_change >= 0 ? "+" : ""}${wc.percent_change}%`
                  : "No prior week baseline"}
              </span>
            </li>
          </ul>

          <p className="form-sub" style={{ marginTop: "16px" }}>
            {overview.data_availability?.note}
          </p>
        </article>
      </section>
    </main>
  );
}
