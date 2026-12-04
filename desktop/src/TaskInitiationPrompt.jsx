/**
 * Task Initiation Prompt
 * Shows when it's time to start a task - personalized encouragement
 */
import { useState } from "react";

export default function TaskInitiationPrompt({ task, onStart, onPostpone, onDismiss }) {
  const [postponing, setPostponing] = useState(false);

  const categoryEmoji = {
    academic: "📚",
    fitness: "💪",
    project: "🚀",
    career: "💼",
    personal: "🎯",
    everyday: "🏠",
  };

  const encouragements = {
    academic: `Your ${task.subject || "assignment"} is waiting! You don't need to finish it right now. Just take the first step.`,
    fitness: `Time for your workout! Even 5 minutes will make you feel better. Let's go!`,
    project: `Your project needs attention. Just open it up and see where you left off.`,
    career: `This career task will get you closer to your goals. Start small, start now.`,
    personal: `A small effort now will make you feel great later. Ready to begin?`,
    everyday: `Quick task waiting! Won't take long once you start.`,
  };

  const emoji = categoryEmoji[task.category] || "🎯";
  const message = encouragements[task.category] || `"${task.title}" is waiting! You don't need to finish it right now. Just take the first step.`;

  return (
    <div style={styles.overlay}>
      <div style={styles.card}>
        <div style={styles.emoji}>{emoji}</div>
        <h2 style={styles.title}>Time to start!</h2>
        <p style={styles.taskName}>{task.title}</p>
        <p style={styles.message}>{message}</p>

        {task.subject && (
          <span style={styles.subject}>📖 {task.subject}</span>
        )}

        <div style={styles.actions}>
          <button style={styles.startBtn} onClick={onStart}>
            🚀 Let's Get Started
          </button>
          <button
            style={styles.postponeBtn}
            onClick={() => setPostponing(true)}
          >
            ⏰ Not right now
          </button>
        </div>

        {postponing && (
          <div style={styles.postponeOptions}>
            <p style={styles.postponeLabel}>Postpone for how long?</p>
            {[15, 30, 60, 120].map((mins) => (
              <button
                key={mins}
                style={styles.postponeOption}
                onClick={() => onPostpone(mins)}
              >
                {mins < 60 ? `${mins} min` : `${mins / 60} hr`}
              </button>
            ))}
          </div>
        )}

        <button style={styles.dismissBtn} onClick={onDismiss}>
          Dismiss
        </button>
      </div>
    </div>
  );
}

const styles = {
  overlay: {
    position: "fixed",
    inset: 0,
    background: "rgba(0,0,0,0.6)",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    zIndex: 9999,
  },
  card: {
    background: "var(--card)",
    borderRadius: 24,
    padding: "40px 32px",
    maxWidth: 420,
    width: "90%",
    textAlign: "center",
    boxShadow: "0 24px 64px rgba(0,0,0,0.3)",
  },
  emoji: { fontSize: 56, marginBottom: 12 },
  title: { margin: "0 0 4px", fontSize: 22, fontWeight: 700, color: "var(--ink)" },
  taskName: { margin: "0 0 12px", fontSize: 18, fontWeight: 600, color: "var(--blue)" },
  message: { margin: "0 0 16px", fontSize: 14, color: "var(--muted)", lineHeight: 1.6 },
  subject: {
    display: "inline-block",
    fontSize: 12,
    padding: "4px 12px",
    borderRadius: 999,
    background: "var(--line)",
    color: "var(--ink)",
    marginBottom: 20,
  },
  actions: { display: "flex", flexDirection: "column", gap: 10, marginBottom: 12 },
  startBtn: {
    background: "var(--blue)",
    border: "none",
    borderRadius: 12,
    padding: "14px 24px",
    color: "#fff",
    fontSize: 16,
    fontWeight: 700,
    cursor: "pointer",
  },
  postponeBtn: {
    background: "transparent",
    border: "2px solid var(--line)",
    borderRadius: 12,
    padding: "12px 24px",
    color: "var(--muted)",
    fontSize: 14,
    fontWeight: 600,
    cursor: "pointer",
  },
  postponeOptions: {
    display: "flex",
    gap: 8,
    justifyContent: "center",
    flexWrap: "wrap",
    marginBottom: 12,
  },
  postponeLabel: { width: "100%", margin: "0 0 8px", fontSize: 13, color: "var(--muted)" },
  postponeOption: {
    background: "var(--line)",
    border: "none",
    borderRadius: 8,
    padding: "8px 16px",
    fontSize: 13,
    cursor: "pointer",
    color: "var(--ink)",
  },
  dismissBtn: {
    background: "transparent",
    border: "none",
    color: "var(--muted)",
    fontSize: 12,
    cursor: "pointer",
    textDecoration: "underline",
  },
};
