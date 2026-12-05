import { useState } from "react";

const DOW = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"];

function sameDay(a, b) {
  return (
    a.getFullYear() === b.getFullYear() &&
    a.getMonth() === b.getMonth() &&
    a.getDate() === b.getDate()
  );
}

/**
 * Calendar panel.
 *
 * tasks       — array of pending tasks (have .id, .title, .deadline)
 * oppDeadlines — array of saved opportunity deadlines shown as reminders only,
 *                NOT as tasks. Format: [{id, title, deadline}]
 *                These appear in the upcoming panel with a 🔔 indicator.
 */
export default function Calendar({ tasks, oppDeadlines = [] }) {
  const today = new Date();
  const [view, setView] = useState(
    new Date(today.getFullYear(), today.getMonth(), 1)
  );

  const year = view.getFullYear();
  const month = view.getMonth();
  const offset = (new Date(year, month, 1).getDay() + 6) % 7;
  const daysInMonth = new Date(year, month + 1, 0).getDate();

  const cells = [];
  for (let i = 0; i < offset; i++) cells.push(null);
  for (let d = 1; d <= daysInMonth; d++) cells.push(new Date(year, month, d));

  const taskDeadlines  = tasks.map((t) => new Date(t.deadline));
  const oppDates       = oppDeadlines.map((o) => new Date(o.deadline));
  const hasDeadline    = (day) => taskDeadlines.some((d) => sameDay(d, day));
  const hasOppDeadline = (day) => oppDates.some((d) => sameDay(d, day));

  // Merge and sort: top 5 upcoming items (tasks + opportunity deadlines)
  const allUpcoming = [
    ...tasks.map((t) => ({ ...t, _type: "task" })),
    ...oppDeadlines.map((o) => ({ ...o, _type: "opportunity" })),
  ]
    .filter((item) => new Date(item.deadline) >= today)
    .sort((a, b) => new Date(a.deadline) - new Date(b.deadline))
    .slice(0, 7);

  function shift(n) {
    setView(new Date(year, month + n, 1));
  }

  return (
    <>
      <div className="panel">
        <div className="cal-head">
          <button className="cal-nav" onClick={() => shift(-1)}>‹</button>
          <span className="cal-title">
            {view.toLocaleString("en-US", { month: "long", year: "numeric" })}
          </span>
          <button className="cal-nav" onClick={() => shift(1)}>›</button>
        </div>
        <div className="cal-grid">
          {DOW.map((d) => (
            <span key={d} className="cal-dow">{d}</span>
          ))}
          {cells.map((day, i) =>
            day ? (
              <span
                key={i}
                className={
                  "cal-day" +
                  (sameDay(day, today)   ? " today" : "") +
                  (hasDeadline(day)       ? " due"   : "") +
                  (hasOppDeadline(day) && !hasDeadline(day) ? " opp-due" : "")
                }
              >
                {day.getDate()}
              </span>
            ) : (
              <span key={i} />
            )
          )}
        </div>
      </div>

      <div className="panel">
        <strong>Upcoming deadlines</strong>
        {allUpcoming.length === 0 && (
          <p className="muted">Nothing due, you're free 😌</p>
        )}
        {allUpcoming.map((item) => (
          <div className="tl-item" key={item.id + item._type}>
            {item._type === "opportunity" ? (
              <span className="tl-dot" style={{ background: "#f59e0b" }} />
            ) : (
              <span className="tl-dot" />
            )}
            <div>
              <div className="tl-name" style={{ display: "flex", alignItems: "center", gap: 4 }}>
                {item._type === "opportunity" && (
                  <span style={{ fontSize: 11, background: "#fef3c7", color: "#92400e", padding: "1px 5px", borderRadius: 4, fontWeight: 600 }}>
                    OPP
                  </span>
                )}
                {item.title}
              </div>
              <div className="tl-time">
                {new Date(item.deadline).toLocaleString([], {
                  day: "numeric",
                  month: "short",
                  hour: "2-digit",
                  minute: "2-digit",
                })}
              </div>
            </div>
          </div>
        ))}
        {oppDeadlines.length > 0 && (
          <p style={{ fontSize: 11, color: "#f59e0b", marginTop: 6, marginBottom: 0 }}>
            🔔 OPP = saved opportunity deadline
          </p>
        )}
      </div>
    </>
  );
}
