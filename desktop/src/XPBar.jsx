/**
 * XP Bar & Level Display
 * Shows user's current level, XP progress, and recent gains
 */
import { useEffect, useState } from "react";
import { getUserProfile } from "./api";

export default function XPBar({ token, onExpired }) {
  const [profile, setProfile] = useState(null);
  const [showDetails, setShowDetails] = useState(false);

  useEffect(() => {
    if (!token) return;
    getUserProfile(token)
      .then(setProfile)
      .catch((e) => { if (e.message === "SESSION_EXPIRED") onExpired(); });
  }, [token]);

  if (!profile) return null;

  const { level, level_name, level_progress, current_streak, total_xp } = profile;
  const pct = level_progress?.progress_percentage ?? 0;
  const xpNeeded = level_progress?.xp_needed ?? 0;
  const xpProgress = level_progress?.xp_progress ?? 0;

  const levelColor = level <= 3 ? "#6b7280"
    : level <= 6 ? "#3b82f6"
    : level <= 10 ? "#8b5cf6"
    : level <= 15 ? "#f59e0b"
    : "#ef4444";

  return (
    <div style={styles.container} onClick={() => setShowDetails(!showDetails)}>
      <div style={styles.row}>
        {/* Level badge */}
        <div style={{ ...styles.levelBadge, background: levelColor }}>
          <span style={styles.levelNum}>{level}</span>
        </div>

        <div style={styles.barSection}>
          <div style={styles.topRow}>
            <span style={styles.levelName}>{level_name}</span>
            <span style={styles.xpText}>{xpProgress}/{xpNeeded} XP</span>
          </div>
          <div style={styles.barBg}>
            <div style={{ ...styles.barFill, width: `${pct}%`, background: levelColor }} />
          </div>
        </div>

        {/* Streak */}
        {current_streak > 0 && (
          <div style={styles.streak}>
            <span style={styles.streakFire}>🔥</span>
            <span style={styles.streakNum}>{current_streak}</span>
          </div>
        )}
      </div>

      {/* Expanded details */}
      {showDetails && (
        <div style={styles.details}>
          <div style={styles.statRow}>
            <StatItem label="Total XP" value={total_xp} emoji="⭐" />
            <StatItem label="Tasks Done" value={profile.tasks_completed} emoji="✅" />
            <StatItem label="Focus Time" value={`${Math.round(profile.total_focus_time / 60)}h`} emoji="⏱️" />
            <StatItem label="Best Streak" value={profile.longest_streak} emoji="🏆" />
          </div>
        </div>
      )}
    </div>
  );
}

function StatItem({ label, value, emoji }) {
  return (
    <div style={{ textAlign: "center", flex: 1 }}>
      <div style={{ fontSize: 20 }}>{emoji}</div>
      <div style={{ fontSize: 16, fontWeight: 700, color: "var(--ink)" }}>{value}</div>
      <div style={{ fontSize: 11, color: "var(--muted)" }}>{label}</div>
    </div>
  );
}

const styles = {
  container: {
    background: "var(--card)",
    borderRadius: 16,
    padding: "12px 16px",
    margin: "0 0 16px",
    border: "1px solid var(--line)",
    cursor: "pointer",
    userSelect: "none",
  },
  row: { display: "flex", alignItems: "center", gap: 12 },
  levelBadge: {
    width: 40, height: 40, borderRadius: 10,
    display: "flex", alignItems: "center", justifyContent: "center",
    flexShrink: 0,
  },
  levelNum: { color: "#fff", fontWeight: 800, fontSize: 16 },
  barSection: { flex: 1 },
  topRow: { display: "flex", justifyContent: "space-between", marginBottom: 4 },
  levelName: { fontSize: 12, fontWeight: 600, color: "var(--ink)" },
  xpText: { fontSize: 11, color: "var(--muted)" },
  barBg: {
    height: 8, background: "var(--line)",
    borderRadius: 999, overflow: "hidden",
  },
  barFill: {
    height: "100%", borderRadius: 999,
    transition: "width 0.5s ease",
  },
  streak: { display: "flex", flexDirection: "column", alignItems: "center" },
  streakFire: { fontSize: 18 },
  streakNum: { fontSize: 12, fontWeight: 700, color: "var(--coral)" },
  details: { marginTop: 14, paddingTop: 14, borderTop: "1px solid var(--line)" },
  statRow: { display: "flex", gap: 8 },
};
