/**
 * Micro-Actions Panel
 * Shows baby steps breakdown for a task with progress tracking
 */
import { useState, useEffect } from "react";
import { getMicroActions, generateMicroActions, completeMicroAction, get2MinuteAction } from "./api";

export default function MicroActionsPanel({ task, token, onExpired }) {
  const [microActions, setMicroActions] = useState([]);
  const [tinyAction, setTinyAction] = useState("");
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    loadMicroActions();
  }, [task.id]);

  async function loadMicroActions() {
    setLoading(true);
    try {
      const data = await getMicroActions(token, task.id);
      setMicroActions(data.micro_actions || []);
    } catch (e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
    } finally {
      setLoading(false);
    }
  }

  async function handleGenerate() {
    setGenerating(true);
    setError("");
    try {
      const data = await generateMicroActions(token, task.id);
      setMicroActions(data.micro_actions || []);
      setTinyAction(data.tiny_commitment || "");
    } catch (e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
      else setError("Could not generate steps. Try again.");
    } finally {
      setGenerating(false);
    }
  }

  async function handleComplete(actionId) {
    try {
      const res = await completeMicroAction(token, task.id, actionId);
      setMicroActions((prev) =>
        prev.map((a) => a.id === actionId ? { ...a, completed: true } : a)
      );
    } catch (e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
    }
  }

  const doneCount = microActions.filter((a) => a.completed).length;
  const totalCount = microActions.length;
  const progressPct = totalCount > 0 ? Math.round((doneCount / totalCount) * 100) : 0;

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <span style={styles.headerTitle}>⚡ Baby Steps</span>
        {totalCount > 0 && (
          <span style={styles.progress}>{doneCount}/{totalCount} done</span>
        )}
      </div>

      {/* Progress bar */}
      {totalCount > 0 && (
        <div style={styles.progressBar}>
          <div style={{ ...styles.progressFill, width: `${progressPct}%` }} />
        </div>
      )}

      {error && <p style={styles.error}>{error}</p>}

      {loading ? (
        <p style={styles.muted}>Loading steps...</p>
      ) : microActions.length === 0 ? (
        <div style={styles.emptyState}>
          <p style={styles.muted}>Break this task into tiny steps.</p>
          <button style={styles.generateBtn} onClick={handleGenerate} disabled={generating}>
            {generating ? "Generating..." : "✨ Generate Steps"}
          </button>
        </div>
      ) : (
        <>
          {tinyAction && (
            <div style={styles.tinyAction}>
              <span style={{ fontSize: 16 }}>⚡</span>
              <div>
                <p style={styles.tinyLabel}>2-minute start:</p>
                <p style={styles.tinyText}>{tinyAction}</p>
              </div>
            </div>
          )}

          <ul style={styles.stepList}>
            {microActions.map((action, i) => (
              <li key={action.id} style={styles.stepItem}>
                <button
                  style={{
                    ...styles.checkbox,
                    background: action.completed ? "var(--green)" : "transparent",
                    borderColor: action.completed ? "var(--green)" : "var(--line)",
                  }}
                  onClick={() => !action.completed && handleComplete(action.id)}
                >
                  {action.completed && "✓"}
                </button>
                <span style={{
                  ...styles.stepText,
                  textDecoration: action.completed ? "line-through" : "none",
                  color: action.completed ? "var(--muted)" : "var(--ink)",
                }}>
                  <strong style={{ color: "var(--muted)", marginRight: 6 }}>{i + 1}.</strong>
                  {action.text}
                </span>
              </li>
            ))}
          </ul>

          {doneCount === totalCount && totalCount > 0 && (
            <div style={styles.allDone}>
              🎉 All steps completed! Great work!
            </div>
          )}
        </>
      )}
    </div>
  );
}

const styles = {
  container: {
    marginTop: 16,
    padding: "16px",
    background: "var(--bg)",
    borderRadius: 12,
    border: "1px solid var(--line)",
  },
  header: {
    display: "flex", justifyContent: "space-between",
    alignItems: "center", marginBottom: 10,
  },
  headerTitle: { fontSize: 14, fontWeight: 700, color: "var(--ink)" },
  progress: { fontSize: 12, color: "var(--muted)" },
  progressBar: {
    height: 6, background: "var(--line)",
    borderRadius: 999, marginBottom: 12, overflow: "hidden",
  },
  progressFill: {
    height: "100%", background: "var(--green)",
    borderRadius: 999, transition: "width 0.3s ease",
  },
  muted: { fontSize: 13, color: "var(--muted)", margin: "0 0 10px" },
  error: { fontSize: 12, color: "var(--coral)", margin: "0 0 8px" },
  emptyState: { textAlign: "center", padding: "12px 0" },
  generateBtn: {
    background: "var(--blue)", border: "none",
    borderRadius: 8, padding: "10px 20px",
    color: "#fff", fontSize: 13, fontWeight: 600,
    cursor: "pointer",
  },
  tinyAction: {
    display: "flex", gap: 10, alignItems: "flex-start",
    padding: "10px 12px", background: "var(--yellow)",
    borderRadius: 8, marginBottom: 12,
  },
  tinyLabel: { margin: 0, fontSize: 11, fontWeight: 700, color: "#78350f" },
  tinyText: { margin: "2px 0 0", fontSize: 13, color: "#92400e" },
  stepList: { listStyle: "none", padding: 0, margin: 0, display: "flex", flexDirection: "column", gap: 8 },
  stepItem: { display: "flex", alignItems: "flex-start", gap: 10 },
  checkbox: {
    width: 22, height: 22, borderRadius: 6,
    border: "2px solid", cursor: "pointer",
    display: "flex", alignItems: "center", justifyContent: "center",
    flexShrink: 0, fontSize: 12, fontWeight: 700, color: "#fff",
  },
  stepText: { fontSize: 13, lineHeight: 1.4, flex: 1 },
  allDone: {
    marginTop: 12, padding: "10px", background: "var(--green)",
    borderRadius: 8, textAlign: "center",
    fontSize: 13, fontWeight: 600, color: "#fff",
  },
};
