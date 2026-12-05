/**
 * StudyPlan component
 * Shows a topic-by-topic AI study plan generated from the task's syllabus.
 * Each topic has three YouTube links: one-shot video, full playlist, practice problems.
 */
import { useState } from "react";
import { generateStudyPlan, updateSyllabus } from "./api";

const PRIORITY_COLOR = {
  high:   { bg: "#fee2e2", text: "#991b1b", label: "High priority" },
  medium: { bg: "#fef3c7", text: "#92400e", label: "Medium priority" },
  low:    { bg: "#d1fae5", text: "#065f46", label: "Low priority"   },
};

export default function StudyPlan({ task, token, onExpired }) {
  const [plan,       setPlan]       = useState(null);
  const [loading,    setLoading]    = useState(false);
  const [error,      setError]      = useState("");
  const [syllabus,   setSyllabus]   = useState(task.syllabus || "");
  const [editing,    setEditing]    = useState(!task.syllabus);
  const [savingText, setSavingText] = useState("");

  async function handleGenerate() {
    if (!syllabus.trim()) {
      setError("Please enter your syllabus first.");
      return;
    }
    setLoading(true);
    setError("");
    setPlan(null);
    try {
      // Save syllabus first if changed
      if (syllabus.trim() !== (task.syllabus || "").trim()) {
        await updateSyllabus(token, task.id, syllabus.trim());
        task.syllabus = syllabus.trim();
      }
      const data = await generateStudyPlan(token, task.id, syllabus.trim());
      setPlan(data);
      setEditing(false);
    } catch (e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
      else setError(e.message || "Could not generate study plan. Try again.");
    } finally {
      setLoading(false);
    }
  }

  async function handleSaveSyllabus() {
    setSavingText("Saving...");
    try {
      await updateSyllabus(token, task.id, syllabus.trim());
      task.syllabus = syllabus.trim();
      setSavingText("Saved ✓");
      setTimeout(() => setSavingText(""), 2000);
    } catch (e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
      setSavingText("Error saving");
    }
  }

  return (
    <div style={S.container}>
      <div style={S.header}>
        <span style={S.title}>📖 Study Plan</span>
        {plan && (
          <button style={S.ghostBtn} onClick={() => { setEditing(true); setPlan(null); }}>
            ✏️ Edit syllabus
          </button>
        )}
      </div>

      {/* Syllabus input */}
      {(editing || !task.syllabus) && !plan && (
        <div style={{ marginBottom: 12 }}>
          <p style={S.hint}>
            Paste your syllabus or list the topics. BEACON will create a topic-by-topic
            study plan with YouTube playlists, one-shot videos and practice resources.
          </p>
          <textarea
            rows={6}
            value={syllabus}
            onChange={(e) => setSyllabus(e.target.value)}
            placeholder={
              "Unit 1: Arrays, Linked Lists, Stacks, Queues\n" +
              "Unit 2: Trees, Binary Search Tree, Heaps\n" +
              "Unit 3: Graphs — BFS, DFS, Dijkstra\n" +
              "Unit 4: Sorting — Merge, Quick, Heap\n" +
              "Unit 5: Dynamic Programming basics"
            }
            style={S.textarea}
          />
          <div style={{ display: "flex", gap: 8, marginTop: 8, alignItems: "center" }}>
            <button style={S.primaryBtn} onClick={handleGenerate} disabled={loading || !syllabus.trim()}>
              {loading ? "Generating plan…" : "✨ Generate Study Plan"}
            </button>
            {syllabus.trim() && (
              <button style={S.ghostBtn} onClick={handleSaveSyllabus}>
                💾 Save syllabus
              </button>
            )}
            {savingText && <span style={{ fontSize: 12, color: "var(--green)" }}>{savingText}</span>}
          </div>
        </div>
      )}

      {/* Regenerate button when syllabus exists but no plan shown */}
      {!editing && task.syllabus && !plan && !loading && (
        <div style={{ marginBottom: 12 }}>
          <p style={S.hint}>Syllabus saved. Generate your AI study plan:</p>
          <button style={S.primaryBtn} onClick={handleGenerate}>
            ✨ Generate Study Plan
          </button>
        </div>
      )}

      {error && <p style={S.error}>{error}</p>}

      {loading && (
        <div style={S.loadingBox}>
          <span style={{ fontSize: 24 }}>🧠</span>
          <p style={{ margin: "8px 0 0", fontSize: 13 }}>Analysing your syllabus…</p>
        </div>
      )}

      {/* Plan results */}
      {plan && (
        <div>
          <p style={S.summary}>
            {plan.summary} &nbsp;·&nbsp;
            <strong>{plan.topic_count} topics</strong> &nbsp;·&nbsp;
            {plan.hours_left}h available
          </p>

          {plan.topics.map((topic, i) => {
            const pc = PRIORITY_COLOR[topic.priority] || PRIORITY_COLOR.medium;
            return (
              <div key={i} style={S.topicCard}>
                <div style={S.topicHeader}>
                  <span style={{ ...S.priorityBadge, background: pc.bg, color: pc.text }}>
                    {pc.label}
                  </span>
                  <span style={S.topicName}>{topic.name}</span>
                  <span style={S.hours}>~{topic.estimated_hours}h</span>
                </div>

                {topic.tip && (
                  <p style={S.tip}>💡 {topic.tip}</p>
                )}

                <div style={S.links}>
                  {topic.one_shot && (
                    <a href={topic.one_shot} target="_blank" rel="noreferrer" style={{ ...S.link, background: "#fee2e2" }}>
                      🎯 One-shot video
                    </a>
                  )}
                  {topic.playlist && (
                    <a href={topic.playlist} target="_blank" rel="noreferrer" style={{ ...S.link, background: "#dbeafe" }}>
                      📋 Full playlist
                    </a>
                  )}
                  {topic.practice && (
                    <a href={topic.practice} target="_blank" rel="noreferrer" style={{ ...S.link, background: "#d1fae5" }}>
                      ✏️ Practice problems
                    </a>
                  )}
                </div>
              </div>
            );
          })}

          <button style={{ ...S.ghostBtn, marginTop: 8 }} onClick={handleGenerate}>
            🔄 Regenerate plan
          </button>
        </div>
      )}
    </div>
  );
}

const S = {
  container: {
    marginTop: 16,
    padding: "14px 16px",
    background: "var(--bg)",
    borderRadius: 12,
    border: "1px solid var(--line)",
  },
  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 10,
  },
  title:     { fontSize: 14, fontWeight: 700, color: "var(--ink)" },
  hint:      { fontSize: 12, color: "var(--muted)", margin: "0 0 8px" },
  summary:   { fontSize: 13, color: "var(--muted)", margin: "0 0 12px", lineHeight: 1.5 },
  error:     { fontSize: 12, color: "var(--coral)", margin: "6px 0" },
  textarea:  {
    width: "100%", fontSize: 12, padding: "8px 10px",
    borderRadius: 8, border: "1px solid var(--line)",
    background: "var(--card)", color: "var(--ink)",
    resize: "vertical", boxSizing: "border-box", fontFamily: "inherit",
  },
  primaryBtn: {
    background: "var(--blue)", border: "none",
    borderRadius: 8, padding: "9px 18px",
    color: "#fff", fontSize: 13, fontWeight: 600, cursor: "pointer",
  },
  ghostBtn: {
    background: "transparent", border: "1px solid var(--line)",
    borderRadius: 8, padding: "7px 12px",
    color: "var(--muted)", fontSize: 12, cursor: "pointer",
  },
  loadingBox: {
    textAlign: "center", padding: "20px",
    color: "var(--muted)",
  },
  topicCard: {
    padding: "12px 14px",
    background: "var(--card)",
    borderRadius: 10,
    border: "1px solid var(--line)",
    marginBottom: 8,
  },
  topicHeader: {
    display: "flex",
    alignItems: "center",
    gap: 8,
    marginBottom: 6,
    flexWrap: "wrap",
  },
  priorityBadge: {
    fontSize: 10,
    padding: "2px 8px",
    borderRadius: 999,
    fontWeight: 600,
    flexShrink: 0,
  },
  topicName: {
    fontSize: 14,
    fontWeight: 700,
    color: "var(--ink)",
    flex: 1,
  },
  hours: {
    fontSize: 12,
    color: "var(--muted)",
    flexShrink: 0,
  },
  tip: {
    fontSize: 12,
    color: "var(--muted)",
    margin: "0 0 8px",
    lineHeight: 1.4,
  },
  links: {
    display: "flex",
    gap: 6,
    flexWrap: "wrap",
  },
  link: {
    display: "inline-block",
    fontSize: 11,
    fontWeight: 600,
    padding: "4px 10px",
    borderRadius: 6,
    textDecoration: "none",
    color: "#1f2937",
  },
};
