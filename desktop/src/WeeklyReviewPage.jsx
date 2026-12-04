import { useEffect, useState } from "react";
import { getWeeklyReviews, createWeeklyReview } from "./api";

export default function WeeklyReviewPage({ token, onExpired }) {
  const [reviews, setReviews] = useState([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    try {
      const data = await getWeeklyReviews(token);
      setReviews(data);
    } catch (err) {
      if (err.message === "SESSION_EXPIRED") onExpired();
      else setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function generate() {
    setCreating(true);
    setError("");
    try {
      await createWeeklyReview(token);
      await load();
    } catch (err) {
      if (err.message === "SESSION_EXPIRED") onExpired();
      else setError(err.message);
    } finally {
      setCreating(false);
    }
  }

  return (
    <div className="tasks">
      <h1>📊 Weekly Review</h1>
      <p className="muted">
        BEACON analyzes your task patterns and suggests one habit change.
      </p>

      <div style={{ marginBottom: 20 }}>
        <button onClick={generate} disabled={creating}>
          {creating ? "Generating..." : "Generate This Week's Review"}
        </button>
      </div>

      {error && <p className="error">{error}</p>}
      {loading && <p className="muted">Loading...</p>}

      {reviews.length === 0 && !loading && (
        <p className="muted">No reviews yet. Click above to create your first one.</p>
      )}

      {reviews.map((r) => (
        <div
          key={r.id}
          style={{
            background: "var(--card)",
            border: "1px solid var(--line)",
            borderRadius: 16,
            padding: 20,
            marginBottom: 16,
          }}
        >
          <h3 style={{ margin: "0 0 12px", fontSize: 18 }}>
            Week of {new Date(r.week_start).toLocaleDateString()}
          </h3>
          <p style={{ fontSize: 14, marginBottom: 12 }}>{r.summary}</p>
          {r.groq_advice && (
            <div
              style={{
                background: "#fff1c9",
                padding: 12,
                borderRadius: 12,
                fontSize: 14,
                fontWeight: 600,
              }}
            >
              💡 Advice: {r.groq_advice}
            </div>
          )}
          <p className="muted" style={{ marginTop: 8, fontSize: 12 }}>
            Created: {new Date(r.created_at).toLocaleString()}
          </p>
        </div>
      ))}
    </div>
  );
}
