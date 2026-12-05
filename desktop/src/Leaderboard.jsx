/**
 * Leaderboard — real data from /api/auth/leaderboard
 * Shows global and weekly rankings using actual registered users + XP.
 * No fake data. Empty state shown when <2 users have XP.
 */
import { useEffect, useState } from "react";
import { getLeaderboard } from "./api";

const LEVEL_NAMES = {
  1:"Beginner",2:"Getting Started",3:"Task Tackler",4:"Focus Builder",
  5:"Consistency Seeker",6:"Momentum Master",7:"Discipline Developer",8:"Productive Pro",
  9:"Goal Getter",10:"Habit Hero",11:"Procrastination Crusher",12:"Time Warrior",
  13:"Achievement Hunter",14:"Execution Expert",15:"Unstoppable",
};

function levelColor(level) {
  if (level <= 3) return "#6b7280";
  if (level <= 6) return "#3b82f6";
  if (level <= 10) return "#8b5cf6";
  if (level <= 15) return "#f59e0b";
  return "#ef4444";
}

function medalEmoji(rank) {
  if (rank === 1) return "🥇";
  if (rank === 2) return "🥈";
  if (rank === 3) return "🥉";
  return null;
}

function Avatar({ name, size = 36 }) {
  const letter = (name || "?")[0].toUpperCase();
  const colors = ["#f5b8d9","#f4d35e","#a3b57a","#b5c7ec","#e0566b","#c7b8f5"];
  const bg = colors[(letter.charCodeAt(0) || 0) % colors.length];
  return (
    <div style={{
      width: size, height: size, borderRadius: "50%",
      background: bg, display: "flex", alignItems: "center",
      justifyContent: "center", fontWeight: 800,
      fontSize: size * 0.4, color: "#121212", flexShrink: 0,
    }}>
      {letter}
    </div>
  );
}

function PodiumCard({ entry, pos }) {
  const heights = { 1: 90, 2: 70, 3: 55 };
  const lc = levelColor(entry.level);
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 8 }}>
      <Avatar name={entry.display_name} size={pos === 1 ? 52 : 42} />
      <div style={{ textAlign: "center" }}>
        <div style={{ fontSize: 13, fontWeight: 700, color: "var(--ink)" }}>
          {medalEmoji(pos)} {entry.display_name}
        </div>
        <div style={{ fontSize: 11, color: lc, fontWeight: 600 }}>
          Lv.{entry.level} · {entry.total_xp.toLocaleString()} XP
        </div>
      </div>
      <div style={{
        height: heights[pos] || 50,
        width: 70,
        borderRadius: "10px 10px 0 0",
        background: pos === 1 ? "#f4d35e" : pos === 2 ? "#e6dbc3" : "#b5c7ec",
        display: "flex", alignItems: "center", justifyContent: "center",
        fontSize: 22,
      }}>
        {pos}
      </div>
    </div>
  );
}

function EntryRow({ entry, lbType }) {
  const lc = levelColor(entry.level);
  const medal = medalEmoji(entry.rank);
  return (
    <div style={{
      display: "flex", alignItems: "center", gap: 12,
      padding: "12px 16px",
      background: entry.is_me ? "rgba(245,184,217,0.15)" : "var(--card)",
      borderRadius: 12,
      border: entry.is_me ? "1.5px solid #f5b8d9" : "1px solid var(--line)",
    }}>
      <span style={{ fontSize: 15, minWidth: 28, textAlign: "center", color: "var(--muted)", fontWeight: 700 }}>
        {medal || `#${entry.rank}`}
      </span>
      <Avatar name={entry.display_name} size={34} />
      <div style={{ flex: 1 }}>
        <div style={{ fontSize: 14, fontWeight: entry.is_me ? 700 : 500, color: "var(--ink)" }}>
          {entry.display_name}
          {entry.is_me && <span style={{ fontSize: 11, background: "#f5b8d9", color: "#121212", borderRadius: 6, padding: "1px 6px", marginLeft: 6, fontWeight: 600 }}>You</span>}
        </div>
        <div style={{ fontSize: 12, color: lc }}>
          {LEVEL_NAMES[entry.level] || `Level ${entry.level}`}
        </div>
      </div>
      <div style={{ textAlign: "right" }}>
        <div style={{ fontSize: 14, fontWeight: 700, color: "var(--ink)" }}>
          {lbType === "weekly"
            ? (entry.week_xp ?? 0).toLocaleString()
            : entry.total_xp.toLocaleString()} XP
        </div>
        <div style={{ fontSize: 11, color: "var(--muted)" }}>
          {entry.current_streak > 0 && `🔥 ${entry.current_streak}d streak`}
        </div>
      </div>
    </div>
  );
}

export default function Leaderboard({ token, onExpired }) {
  const [lbType, setLbType] = useState("global");
  const [data,   setData]   = useState(null);
  const [loading, setLoading] = useState(true);
  const [error,  setError]  = useState("");

  async function load(type) {
    setLoading(true);
    setError("");
    try {
      const d = await getLeaderboard(token, type);
      setData(d);
    } catch (e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
      else setError(e.message || "Could not load leaderboard.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(lbType); }, [lbType]);

  const podium = data?.entries?.slice(0, 3) ?? [];
  const rest   = data?.entries?.slice(3) ?? [];
  const myRank = data?.my_rank;
  const myInTop = data?.entries?.some(e => e.is_me);

  return (
    <div className="tasks">
      {/* Header */}
      <div style={{ marginBottom: 20 }}>
        <h1 style={{ margin: "0 0 4px" }}>🏆 Leaderboard</h1>
        <p className="muted">See how you rank against other BEACON users.</p>
      </div>

      {/* Tab switcher */}
      <div style={S.tabs}>
        {["global","weekly"].map(t => (
          <button key={t}
            style={{ ...S.tab, ...(lbType === t ? S.tabActive : {}) }}
            onClick={() => setLbType(t)}>
            {t === "global" ? "🌍 All Time" : "📅 This Week"}
          </button>
        ))}
      </div>

      {error && <p className="error">{error}</p>}
      {loading && <p className="muted">Loading…</p>}

      {!loading && !error && data && (
        <>
          {/* Empty state */}
          {data.entries.length === 0 && (
            <div style={S.empty}>
              <div style={{ fontSize: 48 }}>🌱</div>
              <p style={{ fontWeight: 600 }}>No rankings yet.</p>
              <p className="muted" style={{ fontSize: 13 }}>
                Complete tasks to earn XP and appear on the leaderboard.
              </p>
            </div>
          )}

          {/* Podium — top 3 */}
          {podium.length >= 3 && (
            <div style={S.podium}>
              <PodiumCard entry={podium[1]} pos={2} />
              <PodiumCard entry={podium[0]} pos={1} />
              <PodiumCard entry={podium[2]} pos={3} />
            </div>
          )}

          {/* Rows 4+ */}
          {rest.length > 0 && (
            <div style={S.list}>
              {rest.map(e => (
                <EntryRow key={e.user_id} entry={e} lbType={lbType} />
              ))}
            </div>
          )}

          {/* Single entry podium (< 3 users) */}
          {podium.length > 0 && podium.length < 3 && (
            <div style={S.list}>
              {podium.map(e => (
                <EntryRow key={e.user_id} entry={e} lbType={lbType} />
              ))}
            </div>
          )}

          {/* My rank when outside top 50 */}
          {myRank && !myInTop && (
            <div style={{ marginTop: 16 }}>
              <p className="muted" style={{ fontSize: 12, marginBottom: 8 }}>Your position:</p>
              <EntryRow entry={myRank} lbType={lbType} />
            </div>
          )}

          <p style={{ fontSize: 12, color: "var(--muted)", marginTop: 16, textAlign: "center" }}>
            {data.count} ranked user{data.count !== 1 ? "s" : ""} · Rankings update in real time
          </p>
        </>
      )}
    </div>
  );
}

const S = {
  tabs: {
    display: "flex", gap: 6, marginBottom: 20,
    background: "var(--line)", borderRadius: 12, padding: 4,
  },
  tab: {
    flex: 1, padding: "9px", border: "none",
    background: "transparent", borderRadius: 8,
    cursor: "pointer", fontSize: 13, color: "var(--muted)",
    fontWeight: 600, fontFamily: "inherit",
  },
  tabActive: {
    background: "var(--card)", color: "var(--ink)",
    boxShadow: "0 1px 4px rgba(0,0,0,0.08)",
  },
  podium: {
    display: "flex", gap: 12, justifyContent: "center",
    alignItems: "flex-end", padding: "16px 0 24px",
  },
  list: {
    display: "flex", flexDirection: "column", gap: 8,
    marginBottom: 8,
  },
  empty: {
    textAlign: "center", padding: "48px 24px",
    color: "var(--ink)",
  },
};
