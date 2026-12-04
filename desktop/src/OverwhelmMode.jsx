import { useState, useEffect } from "react";

export default function OverwhelmMode({ tasks, token, onTaskSelect, onExit }) {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [microSteps, setMicroSteps] = useState([]);
  const [showMicroSteps, setShowMicroSteps] = useState(false);

  // Find the easiest task to start with
  const sortedTasks = [...tasks].sort((a, b) => {
    // Priority: low complexity first, then by deadline proximity
    if (a.complexity !== b.complexity) return a.complexity - b.complexity;
    return new Date(a.deadline) - new Date(b.deadline);
  });

  const currentTask = sortedTasks[currentIndex];

  // Break task into micro-steps (baby steps)
  const generateMicroSteps = (task) => {
    const steps = [
      `📂 Open the folder/file for "${task.title}"`,
      `📖 Read the requirements once (just 2 min)`,
      `✍️ Write down what you already know`,
      `🎯 Identify ONE thing you can do in 5 min`,
      `⏱️ Set a timer for 5 minutes and start`,
    ];
    setMicroSteps(steps);
  };

  useEffect(() => {
    if (currentTask) {
      generateMicroSteps(currentTask);
    }
  }, [currentTask]);

  if (!currentTask) {
    return (
      <div style={styles.container}>
        <div style={styles.card}>
          <h2 style={styles.title}>🎉 You did it!</h2>
          <p style={styles.message}>
            No more tasks right now. Take a deep breath. You're doing great! 💪
          </p>
          <button onClick={onExit} style={styles.exitButton}>
            Exit Calm Mode
          </button>
        </div>
      </div>
    );
  }

  const hoursLeft = ((new Date(currentTask.deadline) - Date.now()) / 3600000).toFixed(1);

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <button onClick={onExit} style={styles.exitButton}>
          ← Exit Calm Mode
        </button>
        <span style={styles.counter}>
          {currentIndex + 1} of {sortedTasks.length} tasks
        </span>
      </div>

      <div style={styles.card}>
        <div style={styles.breathe}>
          <div style={styles.breatheCircle}>
            <span style={styles.breatheText}>Breathe</span>
          </div>
        </div>

        <h1 style={styles.calmMessage}>
          Bas ek kaam karo. Baaki sab bhool jao.
        </h1>

        <div style={styles.taskCard}>
          <div style={styles.taskHeader}>
            <span style={styles.complexityBadge}>
              {currentTask.complexity === 1 && "😊 Super Easy"}
              {currentTask.complexity === 2 && "😌 Easy"}
              {currentTask.complexity === 3 && "🙂 Moderate"}
              {currentTask.complexity === 4 && "😅 Tricky"}
              {currentTask.complexity === 5 && "😰 Hard"}
            </span>
            <span style={styles.timeBadge}>
              ⏰ {hoursLeft}h left
            </span>
          </div>

          <h2 style={styles.taskTitle}>{currentTask.title}</h2>

          {currentTask.subject && (
            <p style={styles.subject}>📚 {currentTask.subject}</p>
          )}

          <div style={styles.encouragement}>
            {currentTask.complexity <= 2 && (
              <p>💡 This one is easy! Just {Math.ceil(currentTask.complexity * 30)} minutes ka kaam hai.</p>
            )}
            {currentTask.complexity === 3 && (
              <p>💡 Chalo, isko kar lete hain. Break leke karo, bas start karo.</p>
            )}
            {currentTask.complexity >= 4 && (
              <p>💡 Bada kaam hai, but you can do it. Choti choti steps mein sochte hain 👇</p>
            )}
          </div>
        </div>

        {/* Micro-steps breakdown */}
        <div style={styles.microStepsSection}>
          <button
            onClick={() => setShowMicroSteps(!showMicroSteps)}
            style={styles.microStepsToggle}
          >
            {showMicroSteps ? "▼" : "▶"} Kaise start karein? (Baby steps)
          </button>

          {showMicroSteps && (
            <ul style={styles.microStepsList}>
              {microSteps.map((step, i) => (
                <li key={i} style={styles.microStepItem}>
                  <span style={styles.stepNumber}>{i + 1}</span>
                  {step}
                </li>
              ))}
              <li style={{ ...styles.microStepItem, fontWeight: 600, color: "var(--green)" }}>
                <span style={styles.stepNumber}>✓</span>
                You got this! Bas 5 min ka commitment karo.
              </li>
            </ul>
          )}
        </div>

        {/* Action buttons */}
        <div style={styles.actions}>
          <button
            onClick={() => onTaskSelect(currentTask)}
            style={styles.startButton}
          >
            🚀 Start this task
          </button>

          {currentIndex < sortedTasks.length - 1 && (
            <button
              onClick={() => setCurrentIndex(currentIndex + 1)}
              style={styles.skipButton}
            >
              Skip for now →
            </button>
          )}
        </div>

        <p style={styles.reminder}>
          Remember: Progress &gt; Perfection. Bas shuru kar do, baaki apne aap ho jayega! 💪
        </p>
      </div>
    </div>
  );
}

const styles = {
  container: {
    minHeight: "100vh",
    background: "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    padding: "20px",
    color: "white",
  },
  header: {
    width: "100%",
    maxWidth: "600px",
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 20,
  },
  counter: {
    fontSize: 14,
    opacity: 0.9,
  },
  exitButton: {
    background: "rgba(255,255,255,0.2)",
    border: "none",
    borderRadius: 8,
    padding: "8px 16px",
    color: "white",
    cursor: "pointer",
    fontSize: 14,
  },
  card: {
    background: "white",
    borderRadius: 24,
    padding: "40px 32px",
    maxWidth: "600px",
    width: "100%",
    boxShadow: "0 20px 60px rgba(0,0,0,0.3)",
    color: "#333",
  },
  breathe: {
    display: "flex",
    justifyContent: "center",
    marginBottom: 24,
  },
  breatheCircle: {
    width: 80,
    height: 80,
    borderRadius: "50%",
    background: "linear-gradient(135deg, #a8edea 0%, #fed6e3 100%)",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    animation: "breathe 4s ease-in-out infinite",
  },
  breatheText: {
    fontSize: 14,
    fontWeight: 600,
    color: "#555",
  },
  calmMessage: {
    fontSize: 24,
    fontWeight: 700,
    textAlign: "center",
    marginBottom: 32,
    color: "#667eea",
  },
  taskCard: {
    background: "#f8f9ff",
    borderRadius: 16,
    padding: 20,
    marginBottom: 24,
  },
  taskHeader: {
    display: "flex",
    justifyContent: "space-between",
    marginBottom: 12,
    gap: 8,
  },
  complexityBadge: {
    fontSize: 13,
    padding: "4px 12px",
    borderRadius: 999,
    background: "#e0e7ff",
    color: "#667eea",
    fontWeight: 600,
  },
  timeBadge: {
    fontSize: 13,
    padding: "4px 12px",
    borderRadius: 999,
    background: "#fef3c7",
    color: "#d97706",
    fontWeight: 600,
  },
  taskTitle: {
    fontSize: 20,
    fontWeight: 700,
    marginBottom: 8,
    color: "#1f2937",
  },
  subject: {
    fontSize: 14,
    color: "#6b7280",
    marginBottom: 12,
  },
  encouragement: {
    fontSize: 14,
    color: "#059669",
    background: "#d1fae5",
    padding: 12,
    borderRadius: 8,
    marginTop: 12,
  },
  microStepsSection: {
    marginBottom: 24,
  },
  microStepsToggle: {
    background: "transparent",
    border: "2px solid #667eea",
    borderRadius: 8,
    padding: "12px 16px",
    color: "#667eea",
    cursor: "pointer",
    fontSize: 14,
    fontWeight: 600,
    width: "100%",
    textAlign: "left",
  },
  microStepsList: {
    listStyle: "none",
    padding: 0,
    marginTop: 16,
  },
  microStepItem: {
    padding: "12px 16px",
    background: "#f1f5f9",
    borderRadius: 8,
    marginBottom: 8,
    fontSize: 14,
    display: "flex",
    alignItems: "center",
    gap: 12,
  },
  stepNumber: {
    display: "inline-flex",
    alignItems: "center",
    justifyContent: "center",
    width: 24,
    height: 24,
    borderRadius: "50%",
    background: "#667eea",
    color: "white",
    fontSize: 12,
    fontWeight: 700,
    flexShrink: 0,
  },
  actions: {
    display: "flex",
    flexDirection: "column",
    gap: 12,
    marginBottom: 16,
  },
  startButton: {
    background: "#667eea",
    border: "none",
    borderRadius: 12,
    padding: "16px 24px",
    color: "white",
    cursor: "pointer",
    fontSize: 16,
    fontWeight: 700,
    boxShadow: "0 4px 12px rgba(102, 126, 234, 0.4)",
  },
  skipButton: {
    background: "transparent",
    border: "2px solid #cbd5e1",
    borderRadius: 12,
    padding: "12px 24px",
    color: "#64748b",
    cursor: "pointer",
    fontSize: 14,
    fontWeight: 600,
  },
  reminder: {
    fontSize: 13,
    textAlign: "center",
    color: "#6b7280",
    fontStyle: "italic",
  },
};
