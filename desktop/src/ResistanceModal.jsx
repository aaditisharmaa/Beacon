/**
 * Resistance Diagnosis Modal
 * Asks user why they're struggling and shows personalized interventions
 */
import { useState } from "react";

const REASONS = [
  { id: "overwhelm",   emoji: "😰", label: "The task feels too overwhelming" },
  { id: "confusion",   emoji: "🤔", label: "I don't understand what to do" },
  { id: "distraction", emoji: "📱", label: "I am getting distracted" },
  { id: "fear",        emoji: "😨", label: "I am afraid of making mistakes" },
  { id: "motivation",  emoji: "😑", label: "I don't feel motivated" },
  { id: "energy",      emoji: "😴", label: "I am tired or low on energy" },
  { id: "other",       emoji: "🤷", label: "Something else" },
];

const INTERVENTIONS = {
  overwhelm: {
    title: "Let's break this down into smaller steps",
    color: "#e0e7ff",
    suggestions: [
      "Start with just 5 minutes of work",
      "Focus on the first tiny step only",
      "You don't need to finish everything today",
    ],
    action: "break_down",
    actionLabel: "Break it into steps →",
  },
  confusion: {
    title: "Let's clarify what needs to be done",
    color: "#fef3c7",
    suggestions: [
      "Write down what you understand so far",
      "List the specific part that's confusing",
      "Identify one question to answer first",
    ],
    action: "clarify",
    actionLabel: "Start clarifying →",
  },
  distraction: {
    title: "Let's minimize distractions",
    color: "#d1fae5",
    suggestions: [
      "Put your phone in another room",
      "Close all other browser tabs",
      "Try a 10-minute focus session",
    ],
    action: "focus_session",
    actionLabel: "Start 10-min focus →",
  },
  fear: {
    title: "It's okay to make it imperfect",
    color: "#fce7f3",
    suggestions: [
      "Aim for 60% quality on the first attempt",
      "Give yourself permission to make a rough draft",
      "Done is better than perfect",
    ],
    action: "imperfect_start",
    actionLabel: "Start imperfectly →",
  },
  motivation: {
    title: "Let's find a reason to start",
    color: "#ede9fe",
    suggestions: [
      "Commit to just 2 minutes of work",
      "Think about how you'll feel when it's done",
      "What's the tiniest action you could take right now?",
    ],
    action: "tiny_action",
    actionLabel: "Take tiny action →",
  },
  energy: {
    title: "Let's respect your energy level",
    color: "#fff7ed",
    suggestions: [
      "Take 5 deep breaths first",
      "Reduce the goal to just 10 minutes",
      "Reschedule if energy is really low",
    ],
    action: "adjust_energy",
    actionLabel: "Adjust my plan →",
  },
  other: {
    title: "Let's try to get started anyway",
    color: "#f1f5f9",
    suggestions: [
      "Set a timer for just 5 minutes",
      "Focus only on starting, not finishing",
      "Tell yourself: I'll just take the first step",
    ],
    action: "simple_start",
    actionLabel: "Start for 5 min →",
  },
};

export default function ResistanceModal({ task, onAction, onDismiss, onReschedule }) {
  const [selectedReason, setSelectedReason] = useState(null);
  const [feedback, setFeedback] = useState(null);

  const intervention = selectedReason ? INTERVENTIONS[selectedReason] : null;

  if (feedback) {
    return (
      <div style={styles.overlay}>
        <div style={styles.card}>
          <div style={{ fontSize: 48, marginBottom: 12 }}>
            {feedback === "started" ? "🎉" : feedback === "helped" ? "👍" : "💙"}
          </div>
          <h3 style={{ margin: "0 0 8px", color: "var(--ink)" }}>
            {feedback === "started" ? "Awesome! You started!" : feedback === "helped" ? "Glad it helped!" : "No worries!"}
          </h3>
          <p style={{ color: "var(--muted)", fontSize: 14, margin: "0 0 20px" }}>
            {feedback === "started"
              ? "Every start counts. Keep going!"
              : feedback === "helped"
              ? "Progress is progress, no matter how small."
              : "It's okay to reschedule. Tomorrow is a new chance."}
          </p>
          <button style={styles.primaryBtn} onClick={onDismiss}>Close</button>
        </div>
      </div>
    );
  }

  return (
    <div style={styles.overlay}>
      <div style={styles.card}>
        {!selectedReason ? (
          <>
            <h2 style={styles.heading}>What's making it difficult to start?</h2>
            <p style={styles.subtext}>Task: <strong>{task.title}</strong></p>
            <div style={styles.reasonGrid}>
              {REASONS.map((r) => (
                <button
                  key={r.id}
                  style={styles.reasonBtn}
                  onClick={() => setSelectedReason(r.id)}
                >
                  <span style={{ fontSize: 24 }}>{r.emoji}</span>
                  <span style={{ fontSize: 13, lineHeight: 1.3 }}>{r.label}</span>
                </button>
              ))}
            </div>
            <div style={styles.bottomRow}>
              <button style={styles.ghostBtn} onClick={onReschedule}>Reschedule task</button>
              <button style={styles.dismissLink} onClick={onDismiss}>Not now</button>
            </div>
          </>
        ) : (
          <>
            <button style={styles.backBtn} onClick={() => setSelectedReason(null)}>← Back</button>
            <div style={{ ...styles.interventionBox, background: intervention.color }}>
              <h3 style={styles.interventionTitle}>{intervention.title}</h3>
              <ul style={styles.suggestionList}>
                {intervention.suggestions.map((s, i) => (
                  <li key={i} style={styles.suggestionItem}>
                    <span style={styles.checkDot}>✓</span> {s}
                  </li>
                ))}
              </ul>
            </div>

            <div style={styles.actionRow}>
              <button
                style={styles.primaryBtn}
                onClick={() => { onAction(selectedReason, intervention.action); setFeedback("started"); }}
              >
                {intervention.actionLabel}
              </button>
            </div>

            <p style={styles.feedbackLabel}>Did this help?</p>
            <div style={styles.feedbackRow}>
              {[
                { label: "Yes, I started! 🎉",    value: "started" },
                { label: "Helped a bit 👍",        value: "helped" },
                { label: "Still struggling 😔",    value: "struggling" },
                { label: "Valid reason to reschedule", value: "reschedule" },
              ].map((f) => (
                <button
                  key={f.value}
                  style={styles.feedbackBtn}
                  onClick={() => {
                    setFeedback(f.value);
                    if (f.value === "reschedule") onReschedule();
                  }}
                >
                  {f.label}
                </button>
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  );
}

const styles = {
  overlay: {
    position: "fixed", inset: 0,
    background: "rgba(0,0,0,0.6)",
    display: "flex", alignItems: "center", justifyContent: "center",
    zIndex: 9999, padding: 16,
  },
  card: {
    background: "var(--card)",
    borderRadius: 24, padding: "32px 28px",
    maxWidth: 480, width: "100%",
    maxHeight: "90vh", overflowY: "auto",
    boxShadow: "0 24px 64px rgba(0,0,0,0.3)",
  },
  heading: { margin: "0 0 6px", fontSize: 20, fontWeight: 700, color: "var(--ink)" },
  subtext: { margin: "0 0 20px", fontSize: 13, color: "var(--muted)" },
  reasonGrid: { display: "flex", flexDirection: "column", gap: 8, marginBottom: 20 },
  reasonBtn: {
    display: "flex", alignItems: "center", gap: 12,
    padding: "12px 16px", borderRadius: 12,
    border: "2px solid var(--line)", background: "var(--bg)",
    cursor: "pointer", textAlign: "left", color: "var(--ink)",
    transition: "all 0.15s",
  },
  bottomRow: { display: "flex", justifyContent: "space-between", alignItems: "center" },
  ghostBtn: {
    background: "transparent", border: "2px solid var(--line)",
    borderRadius: 8, padding: "8px 16px", cursor: "pointer",
    color: "var(--muted)", fontSize: 13,
  },
  dismissLink: {
    background: "transparent", border: "none",
    color: "var(--muted)", fontSize: 12,
    cursor: "pointer", textDecoration: "underline",
  },
  backBtn: {
    background: "transparent", border: "none",
    color: "var(--blue)", fontSize: 13,
    cursor: "pointer", marginBottom: 16, padding: 0,
  },
  interventionBox: { borderRadius: 16, padding: "20px", marginBottom: 20 },
  interventionTitle: { margin: "0 0 12px", fontSize: 16, fontWeight: 700, color: "#1f2937" },
  suggestionList: { listStyle: "none", padding: 0, margin: 0, display: "flex", flexDirection: "column", gap: 8 },
  suggestionItem: { fontSize: 14, color: "#374151", display: "flex", alignItems: "flex-start", gap: 8 },
  checkDot: { color: "#059669", fontWeight: 700, flexShrink: 0 },
  actionRow: { marginBottom: 20 },
  primaryBtn: {
    width: "100%", background: "var(--blue)", border: "none",
    borderRadius: 12, padding: "14px", color: "#fff",
    fontSize: 15, fontWeight: 700, cursor: "pointer",
  },
  feedbackLabel: { fontSize: 13, color: "var(--muted)", marginBottom: 10, textAlign: "center" },
  feedbackRow: { display: "flex", flexDirection: "column", gap: 8 },
  feedbackBtn: {
    background: "var(--bg)", border: "1px solid var(--line)",
    borderRadius: 8, padding: "10px", color: "var(--ink)",
    fontSize: 13, cursor: "pointer", textAlign: "left",
  },
};
