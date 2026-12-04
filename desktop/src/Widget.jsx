/**
 * Feature 20: Desktop widget — minimal always-on-top window showing top 3 tasks
 */
import { useEffect, useState } from "react";
import { getTasks } from "./api";
import { loadTokens } from "./api";
import Countdown from "./Countdown";

export default function Widget() {
  const [tasks, setTasks] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    const tokens = loadTokens();
    if (!tokens?.access) {
      setError("Not logged in");
      return;
    }

    async function load() {
      try {
        const data = await getTasks(tokens.access);
        setTasks(data.slice(0, 3)); // top 3 only
      } catch (err) {
        setError(err.message);
      }
    }

    load();
    const timer = setInterval(load, 60000); // refresh every minute
    return () => clearInterval(timer);
  }, []);

  if (error) {
    return (
      <div style={{ padding: 12, fontSize: 12, color: "#ff6b6b" }}>
        {error}
      </div>
    );
  }

  if (tasks.length === 0) {
    return (
      <div style={{ padding: 12, fontSize: 12, color: "#7a7160" }}>
        No tasks
      </div>
    );
  }

  return (
    <div style={{ padding: 8, fontSize: 11, lineHeight: 1.4 }}>
      {tasks.map((t, i) => (
        <div
          key={t.id}
          style={{
            padding: "6px 8px",
            marginBottom: 4,
            borderRadius: 8,
            background: i === 0 ? "#f5b8d9" : "#f8f1e3",
            border: "1px solid #e6dbc3",
          }}
        >
          <div style={{ fontWeight: 700, fontSize: 12, marginBottom: 2 }}>
            {t.title.slice(0, 40)}
          </div>
          <div style={{ fontSize: 10, color: "#7a7160" }}>
            <Countdown deadline={t.deadline} />
          </div>
        </div>
      ))}
    </div>
  );
}
