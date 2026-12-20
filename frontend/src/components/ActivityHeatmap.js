import { useCallback, useEffect, useMemo, useState } from "react";
import API from "../api/axios";

const MONTH_NAMES = [
  "Jan",
  "Feb",
  "Mar",
  "Apr",
  "May",
  "Jun",
  "Jul",
  "Aug",
  "Sep",
  "Oct",
  "Nov",
  "Dec",
];

function shiftIsoDate(isoDate, deltaDays) {
  const [y, m, d] = isoDate.split("-").map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d + deltaDays));
  return dt.toISOString().slice(0, 10);
}

function shiftIsoYears(isoDate, deltaYears) {
  const [y, m, d] = isoDate.split("-").map(Number);
  const targetYear = y + deltaYears;
  const maxDay = new Date(Date.UTC(targetYear, m, 0)).getUTCDate();
  const dt = new Date(Date.UTC(targetYear, m - 1, Math.min(d, maxDay)));
  return dt.toISOString().slice(0, 10);
}

export default function ActivityHeatmap() {
  const [endDate, setEndDate] = useState(null);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedDay, setSelectedDay] = useState(null);
  const [hoveredDay, setHoveredDay] = useState(null);

  const loadHeatmap = useCallback(async (targetEndDate) => {
    try {
      setLoading(true);
      setError("");
      const params = { months: 12 };
      if (targetEndDate) {
        params.end_date = targetEndDate;
      }
      const res = await API.get("/activity/heatmap", { params });
      setData(res.data);
      setSelectedDay(null);
      setHoveredDay(null);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load activity heatmap");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadHeatmap(endDate);
  }, [endDate, loadHeatmap]);

  const { weeks, monthLabels } = useMemo(() => {
    if (!data?.days?.length) {
      return { weeks: [], monthLabels: [] };
    }

    const firstIso = data.days[0].date;
    const [fy, fm, fd] = firstIso.split("-").map(Number);
    const firstWeekday = new Date(Date.UTC(fy, fm - 1, fd)).getUTCDay(); // 0=Sun..6=Sat

    const padded = Array(firstWeekday).fill(null).concat(data.days);
    const weekColumns = [];
    for (let i = 0; i < padded.length; i += 7) {
      const slice = padded.slice(i, i + 7);
      while (slice.length < 7) slice.push(null);
      weekColumns.push(slice);
    }

    // Place month labels at the column where each month's 1st day (or first week) sits,
    // ensuring at least 3 columns (~48px) between adjacent labels so text never overlaps.
    const rawLabels = [];
    let lastMonth = -1;
    weekColumns.forEach((col, colIndex) => {
      const firstOfMonth = col.find((d) => d !== null && d.date.endsWith("-01"));
      const anchor = firstOfMonth || (colIndex === 0 ? col.find((d) => d !== null) : null);
      if (!anchor) return;
      const monthIdx = Number(anchor.date.slice(5, 7)) - 1;
      if (monthIdx !== lastMonth) {
        rawLabels.push({ colIndex, label: MONTH_NAMES[monthIdx] });
        lastMonth = monthIdx;
      }
    });

    const filteredLabels = [];
    for (let i = 0; i < rawLabels.length; i++) {
      const curr = rawLabels[i];
      const next = rawLabels[i + 1];
      if (i === 0 && next && next.colIndex - curr.colIndex < 3) {
        continue;
      }
      filteredLabels.push(curr);
    }

    return { weeks: weekColumns, monthLabels: filteredLabels };
  }, [data]);

  const handlePreviousPeriod = () => {
    if (!data?.start_date) return;
    setEndDate(shiftIsoDate(data.start_date, -1));
  };

  const handleNextPeriod = () => {
    if (!data?.end_date || !data?.today_date) return;
    const nextEnd = shiftIsoYears(data.end_date, 1);
    if (nextEnd >= data.today_date) {
      setEndDate(null);
    } else {
      setEndDate(nextEnd);
    }
  };

  const handleCurrentPeriod = () => {
    setEndDate(null);
  };

  if (loading) {
    return (
      <section className="well heatmap-well" aria-busy="true">
        <div className="heatmap-header">
          <div>
            <h2>Coding activity</h2>
            <p className="form-sub">Loading 12-month contribution grid...</p>
          </div>
        </div>
        <div className="skeleton-block" style={{ height: "148px", marginTop: "16px" }} />
      </section>
    );
  }

  if (error) {
    return (
      <section className="well heatmap-well">
        <div className="heatmap-header">
          <h2>Coding activity</h2>
          <button
            type="button"
            className="btn btn--sm"
            onClick={() => loadHeatmap(endDate)}
          >
            Retry
          </button>
        </div>
        <p className="status-banner status-banner--error" style={{ marginTop: "12px" }}>
          {error}
        </p>
      </section>
    );
  }

  if (!data) return null;

  const inspectedDay = hoveredDay || selectedDay;

  const renderDaySummary = (day) => {
    if (day.data_status === "unavailable" && day.count === 0) {
      return (
        <span className="measure">
          {day.date} — No submission records available
          {data.earliest_recorded_date
            ? ` (tracking starts ${data.earliest_recorded_date})`
            : ""}
        </span>
      );
    }

    if (day.count === 0) {
      return (
        <span className="measure">
          {day.date} — 0 problems solved — No activity
        </span>
      );
    }

    const problemWord = day.count === 1 ? "problem" : "problems";
    return (
      <span className="measure">
        {day.date} — {day.count} {problemWord} solved — Completed (E:{day.easy} M:
        {day.medium} H:{day.hard})
      </span>
    );
  };

  return (
    <section className="well heatmap-well" aria-label="12-month coding activity heatmap">
      <div className="heatmap-header">
        <div>
          <h2>Coding activity</h2>
          <p className="form-sub">
            <span className="measure">{data.total_solved}</span> accepted{" "}
            {data.total_solved === 1 ? "problem" : "problems"} across{" "}
            <span className="measure">{data.active_days}</span> active{" "}
            {data.active_days === 1 ? "day" : "days"} ({data.start_date} to{" "}
            {data.end_date}, {data.timezone})
          </p>
        </div>

        <div className="heatmap-controls">
          <button
            type="button"
            className="btn btn--sm"
            onClick={handlePreviousPeriod}
          >
            Previous
          </button>
          <button
            type="button"
            className="btn btn--sm"
            onClick={handleNextPeriod}
            disabled={!data.can_go_forward}
          >
            Next
          </button>
          {endDate !== null && (
            <button
              type="button"
              className="btn btn--sm btn--primary"
              onClick={handleCurrentPeriod}
            >
              Current
            </button>
          )}
        </div>
      </div>

      {data.sync_warning && (
        <p className="status-banner" style={{ marginTop: "12px" }}>
          {data.sync_warning}
        </p>
      )}

      <div className="heatmap-scroll">
        <div className="heatmap-matrix" style={{ width: `${34 + weeks.length * 16}px` }}>
          <div className="heatmap-months" aria-hidden="true">
            {monthLabels.map((m) => (
              <span
                key={`${m.label}-${m.colIndex}`}
                className="heatmap-month-label"
                style={{ left: `${m.colIndex * 16}px` }}
              >
                {m.label}
              </span>
            ))}
          </div>

          <div className="heatmap-body">
            <div className="heatmap-weekdays" aria-hidden="true">
              <span />
              <span>Mon</span>
              <span />
              <span>Wed</span>
              <span />
              <span>Fri</span>
              <span />
            </div>

            <div
              className="heatmap-weeks"
              role="grid"
              aria-label="Activity calendar"
              onMouseLeave={() => setHoveredDay(null)}
            >
              {weeks.map((week, wIdx) => (
                <div key={wIdx} className="heatmap-week-col" role="row">
                  {week.map((day, dIdx) => {
                    if (!day) {
                      return <span key={dIdx} className="heatmap-cell heatmap-cell--empty" />;
                    }
                    const isUnavailable = day.data_status === "unavailable" && day.count === 0;
                    const isSelected = selectedDay?.date === day.date;
                    const problemWord = day.count === 1 ? "problem" : "problems";
                    const ariaText = isUnavailable
                      ? `${day.date}: No submission records available`
                      : `${day.date}: ${day.count} ${problemWord} solved, ${
                          day.completed ? "Completed" : "No activity"
                        }`;
                    const cellClasses = [
                      "heatmap-cell",
                      `heatmap-cell--l${day.level}`,
                      isUnavailable ? "heatmap-cell--unavailable" : "",
                      isSelected ? "heatmap-cell--selected" : "",
                    ]
                      .filter(Boolean)
                      .join(" ");

                    return (
                      <button
                        key={day.date}
                        type="button"
                        className={cellClasses}
                        aria-label={ariaText}
                        aria-pressed={isSelected}
                        onMouseEnter={() => setHoveredDay(day)}
                        onFocus={() => setHoveredDay(day)}
                        onBlur={() => setHoveredDay(null)}
                        onClick={() => setSelectedDay(day)}
                      />
                    );
                  })}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      <div className="heatmap-footer">
        <div className="heatmap-tooltip" aria-live="polite">
          {inspectedDay ? (
            renderDaySummary(inspectedDay)
          ) : data.total_solved === 0 ? (
            <span className="label-sm">
              No accepted submissions recorded in this window yet. Solve a problem on LeetCode to start your heatmap.
            </span>
          ) : (
            <span className="label-sm">
              Hover or click any day cell to inspect date, count, and completion status.
            </span>
          )}
        </div>

        <div className="heatmap-legend" aria-label="Activity intensity legend">
          <span className="label-sm">Less</span>
          <span className="heatmap-cell heatmap-cell--l0" title="0 problems" />
          <span className="heatmap-cell heatmap-cell--l1" title="1 problem" />
          <span className="heatmap-cell heatmap-cell--l2" title="2-3 problems" />
          <span className="heatmap-cell heatmap-cell--l3" title="4-5 problems" />
          <span className="heatmap-cell heatmap-cell--l4" title="6+ problems" />
          <span className="label-sm">More</span>
        </div>
      </div>
    </section>
  );
}
