export default function About() {
  return (
    <main className="container page-shell">
      <section style={{ paddingBottom: "var(--space-lg)" }}>
        <h1>Built for daily coding consistency</h1>
        <p className="section-sub">
          StreakForge removes the friction of remembering daily practice by
          combining LeetCode submission checks with timezone-aware reminders.
        </p>
      </section>

      <section className="section-band section-band--raised">
        <div className="container" style={{ paddingInline: 0 }}>
          <div className="metrics-grid">
            <article className="metric-cell">
              <span className="label-sm">Problem</span>
              <h2 style={{ marginTop: "8px", fontSize: "1.25rem" }}>
                Consistency breaks quietly
              </h2>
              <p className="metric-desc">
                Most learners lose momentum on busy evenings, not from lack of
                ability.
              </p>
            </article>

            <article className="metric-cell">
              <span className="label-sm">Mechanism</span>
              <h2 style={{ marginTop: "8px", fontSize: "1.25rem" }}>
                Accepted-only checks
              </h2>
              <p className="metric-desc">
                StreakForge verifies accepted submissions directly against
                LeetCode GraphQL.
              </p>
            </article>

            <article className="metric-cell">
              <span className="label-sm">Audience</span>
              <h2 style={{ marginTop: "8px", fontSize: "1.25rem" }}>
                Interview candidates
              </h2>
              <p className="metric-desc">
                Students and engineers building a steady daily DSA habit.
              </p>
            </article>
          </div>
        </div>
      </section>

      <section className="section-band">
        <h2>Design principles</h2>
        <div className="ruled-list" style={{ marginTop: "var(--space-md)" }}>
          <div className="ruled-row">
            <span className="measure label-sm">01</span>
            <span className="ruled-row-title">Routine over motivation</span>
            <span className="ruled-row-body">
              Fixed evening reminder windows turn practice into a predictable
              daily habit.
            </span>
          </div>
          <div className="ruled-row">
            <span className="measure label-sm">02</span>
            <span className="ruled-row-title">Minimal surface</span>
            <span className="ruled-row-body">
              One dashboard readout shows whether today is complete, when you
              last submitted, and if a reminder was sent.
            </span>
          </div>
          <div className="ruled-row">
            <span className="measure label-sm">03</span>
            <span className="ruled-row-title">Full account control</span>
            <span className="ruled-row-body">
              Reset your password via email or delete your account permanently
              at any time.
            </span>
          </div>
        </div>
      </section>
    </main>
  );
}
