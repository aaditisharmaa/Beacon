/**
 * Feature 8: Daily digest notification on startup
 * Shows summary of today's tasks when app opens
 */
import { useEffect, useState } from "react";
import { getAnalytics } from "./api";

export default function DailyDigest({ token, onExpired, onClose }) {
  const [data, setData] = useState(null);

  useEffect(() => {
    getAnalytics(token)
      .then(setData)
      .catch((err) => {
        if (err.message === "SESSION_EXPIRED") onExpired();
      });
  }, [token]);

  if (!data) return null;

  const { pending, completed_today, overdue } = data;

  return (
    <div
      style={{
        position: "fixed",
        top: 20,
        right: 20,
        zIndex: 9999,
        background: "var(--card)",
        border: "2px solid var(--pink)",
        borderRadius: 16,
        padding: 20,
        maxWidth: 320,
        boxShadow: "0 8px 24px rgba(0,0,0,0.15)",
      }}
    >
      <h3 style={{ margin: "0 0 12px", fontSize: 18 }}>Good morning! ☀️</h3>
      <p style={{ margin: 0, fontSize: 14 }}>
        You have <strong>{pending}</strong> pending task(s), <strong>{overdue}</strong> overdue.
      </p>
      <p style={{ margin: "8px 0 0", fontSize: 14 }}>
        Completed today: <strong>{completed_today}</strong> 🎉
      </p>
      <button
        style={{ marginTop: 12, width: "100%" }}
        onClick={onClose}
      >
        Got it
      </button>
    </div>
  );
}
