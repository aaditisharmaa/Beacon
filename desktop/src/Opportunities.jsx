import { useCallback, useEffect, useRef, useState } from "react";
import {
  applyToOpportunity,
  getMyApplications,
  getOpportunitySummary,
  getSavedOpportunities,
  refreshMyMatches,
  removeApplication,
  saveOpportunity,
  searchOpportunities,
  submitOpportunityURL,
  triggerOpportunityCollection,
  unsaveOpportunity,
} from "./api";

// ─────────────────────────────────────────────
// Constants
// ─────────────────────────────────────────────

const CATEGORIES = [
  { id: "all",               label: "For You" },
  { id: "internship",        label: "Internships" },
  { id: "job",               label: "Jobs" },
  { id: "hackathon",         label: "Hackathons" },
  { id: "coding_competition",label: "Competitions" },
  { id: "ai_ml_challenge",   label: "AI / ML" },
  { id: "research",          label: "Research" },
  { id: "scholarship",       label: "Scholarships" },
  { id: "workshop",          label: "Workshops" },
  { id: "other",             label: "Other" },
];

const SORT_OPTIONS = [
  { id: "match",    label: "Best Match" },
  { id: "deadline", label: "Closing Soon" },
  { id: "recent",   label: "Recently Added" },
];

const MODE_OPTIONS = [
  { id: "",        label: "Any Mode" },
  { id: "online",  label: "Online" },
  { id: "offline", label: "Offline" },
  { id: "hybrid",  label: "Hybrid" },
];

const STATUS_COLORS = {
  open:     { bg: "#d1fae5", text: "#065f46" },
  closing:  { bg: "#fef3c7", text: "#92400e" },
  upcoming: { bg: "#dbeafe", text: "#1e40af" },
  closed:   { bg: "#fee2e2", text: "#991b1b" },
  expired:  { bg: "#f3f4f6", text: "#6b7280" },
  unknown:  { bg: "#f3f4f6", text: "#6b7280" },
};

const VERIFY_ICONS = {
  verified:      "✅",
  partial:       "🔍",
  needs_review:  "⚠️",
  expired:       "❌",
  closed:        "🔒",
  unavailable:   "❓",
};

const APP_STATUSES = [
  "interested","applying","applied","registered","shortlisted","selected","completed","rejected","not_interested"
];

// ─────────────────────────────────────────────
// Sub-components
// ─────────────────────────────────────────────

function ScoreBadge({ score }) {
  if (!score && score !== 0) return null;
  const color =
    score >= 70 ? "#059669" :
    score >= 45 ? "#d97706" :
    "#6b7280";
  return (
    <span style={{
      display: "inline-block",
      padding: "2px 10px",
      borderRadius: 999,
      fontSize: 12,
      fontWeight: 700,
      background: color + "22",
      color,
      border: `1px solid ${color}44`,
    }}>
      {score}% match
    </span>
  );
}

function MatchReasons({ reasons, matchedSkills }) {
  if (!reasons?.length && !matchedSkills?.length) return null;
  return (
    <div style={{ marginTop: 8 }}>
      {matchedSkills?.length > 0 && (
        <div style={{ display: "flex", flexWrap: "wrap", gap: 4, marginBottom: 6 }}>
          {matchedSkills.slice(0, 4).map(s => (
            <span key={s} style={{ padding: "2px 8px", borderRadius: 999, fontSize: 11, background: "#fef08a", color: "#713f12" }}>
              {s}
            </span>
          ))}
        </div>
      )}
      {reasons?.slice(0, 2).map((r, i) => (
        <p key={i} style={{ margin: "2px 0", fontSize: 12, color: "var(--muted)" }}>
          • {r}
        </p>
      ))}
    </div>
  );
}

function DeadlineChip({ opp }) {
  const dl  = opp.registration_deadline || opp.event_start_date;
  const st  = opp.registration_status || "unknown";
  const col = STATUS_COLORS[st] || STATUS_COLORS.unknown;

  return (
    <span style={{
      display: "inline-block", padding: "2px 10px",
      borderRadius: 999, fontSize: 11, fontWeight: 600,
      background: col.bg, color: col.text,
    }}>
      {st === "closing" && "⚡ "}
      {st === "open"    && "🟢 "}
      {dl ? new Date(dl).toLocaleDateString("en-IN", { day:"numeric", month:"short" }) : "Date unknown"}
      {" · "}
      {st.replace("_", " ").replace(/^./, c => c.toUpperCase())}
    </span>
  );
}

function OpportunityCard({ opp, token, onExpired, onSaveChange, onApplyChange }) {
  const [saved,       setSaved]       = useState(opp.is_saved || false);
  const [appStatus,   setAppStatus]   = useState(opp.application_status || null);
  const [expanded,    setExpanded]    = useState(false);
  const [generating,  setGenerating]  = useState(false);
  const [taskMsg,     setTaskMsg]     = useState("");
  const [showApply,   setShowApply]   = useState(false);
  const [submitting,  setSubmitting]  = useState(false);

  async function toggleSave() {
    try {
      if (saved) {
        await unsaveOpportunity(token, opp.id);
        setSaved(false);
      } else {
        await saveOpportunity(token, opp.id);
        setSaved(true);
      }
      onSaveChange?.();
    } catch(e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
    }
  }

  async function handleApply(newStatus) {
    setSubmitting(true);
    try {
      await applyToOpportunity(token, opp.id, { status: newStatus });
      setAppStatus(newStatus);
      setShowApply(false);
      onApplyChange?.();
    } catch(e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
    } finally {
      setSubmitting(false);
    }
  }

  async function handleGenerateTasks() {
    // Instead of creating tasks, just save the opportunity so its deadline
    // appears in the Calendar "Upcoming deadlines" panel.
    setGenerating(true);
    setTaskMsg("");
    try {
      if (!saved) {
        await saveOpportunity(token, opp.id);
        setSaved(true);
        onSaveChange?.();
      }
      setTaskMsg("🔔 Deadline added to your calendar panel!");
    } catch(e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
      setTaskMsg("Could not track deadline.");
    } finally {
      setGenerating(false);
    }
  }

  const catLabel = CATEGORIES.find(c => c.id === opp.category)?.label || opp.category;
  const verifyIcon = VERIFY_ICONS[opp.verification_status] || "⚠️";

  return (
    <div style={S.card}>
      {/* Header row */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12 }}>
        <div style={{ flex: 1 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", marginBottom: 6 }}>
            <span style={S.catBadge}>{catLabel}</span>
            {opp.total_score > 0 && <ScoreBadge score={opp.total_score} />}
            {opp.is_growth_match && (
              <span style={{ ...S.catBadge, background: "#ede9fe", color: "#6d28d9" }}>📈 Growth</span>
            )}
            <span title={opp.verification_status} style={{ fontSize: 14 }}>{verifyIcon}</span>
          </div>
          <h3 style={{ margin: "0 0 4px", fontSize: 15, fontWeight: 700, color: "var(--ink)" }}>
            {opp.title}
          </h3>
          {opp.organizer && (
            <p style={{ margin: 0, fontSize: 13, color: "var(--muted)" }}>by {opp.organizer}</p>
          )}
        </div>
        <button onClick={toggleSave} style={S.saveBtn} title={saved ? "Unsave" : "Save"}>
          {saved ? "🔖" : "🏷️"}
        </button>
      </div>

      {/* Deadline + mode */}
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 10 }}>
        <DeadlineChip opp={opp} />
        {opp.mode && opp.mode !== "unknown" && (
          <span style={S.modeBadge}>{opp.mode === "online" ? "🌐" : opp.mode === "offline" ? "📍" : "🔀"} {opp.mode}</span>
        )}
        {opp.is_paid && <span style={S.modeBadge}>💰 Paid</span>}
        {opp.prize_details && <span style={S.modeBadge}>🏆 {opp.prize_details.slice(0, 40)}</span>}
      </div>

      {/* Match reasons */}
      <MatchReasons reasons={opp.match_reasons} matchedSkills={opp.matched_skills} />

      {/* Short description */}
      {opp.short_desc && (
        <p style={{ margin: "10px 0 0", fontSize: 13, color: "var(--muted)", lineHeight: 1.5 }}>
          {opp.short_desc.slice(0, 160)}{opp.short_desc.length > 160 ? "…" : ""}
        </p>
      )}

      {/* Expand/collapse */}
      <button onClick={() => setExpanded(!expanded)} style={S.expandBtn}>
        {expanded ? "▲ Less" : "▼ More details"}
      </button>

      {expanded && (
        <div style={S.expandedSection}>
          {opp.description && (
            <p style={{ fontSize: 13, color: "var(--muted)", marginBottom: 10 }}>
              {opp.description.slice(0, 500)}
            </p>
          )}
          {opp.eligibility_text && (
            <p style={{ fontSize: 12, color: "var(--muted)" }}>
              <strong>Eligibility:</strong> {opp.eligibility_text.slice(0, 200)}
            </p>
          )}
          {opp.location && (
            <p style={{ fontSize: 12, color: "var(--muted)" }}>📍 {opp.location}</p>
          )}
          {opp.stipend && (
            <p style={{ fontSize: 12, color: "var(--muted)" }}>💵 {opp.stipend}</p>
          )}
        </div>
      )}

      {/* Action buttons */}
      <div style={S.actions}>
        {opp.official_registration_url && (
          <a href={opp.official_registration_url} target="_blank" rel="noreferrer" style={S.applyLink}>
            Apply →
          </a>
        )}

        <button
          style={{ ...S.ghostBtn, color: appStatus ? "var(--blue)" : "var(--muted)" }}
          onClick={() => setShowApply(!showApply)}
        >
          {appStatus ? `Status: ${appStatus}` : "Track Application"}
        </button>

        <button
          style={S.ghostBtn}
          onClick={handleGenerateTasks}
          disabled={generating || saved}
          title="Track this deadline in your calendar panel"
        >
          {generating ? "Tracking…" : saved ? "🔔 Deadline tracked" : "🔔 Track Deadline"}
        </button>
      </div>

      {taskMsg && (
        <p style={{ fontSize: 12, margin: "8px 0 0", color: taskMsg.startsWith("✅") ? "#059669" : "var(--coral)" }}>
          {taskMsg}
        </p>
      )}

      {showApply && (
        <div style={S.applyPanel}>
          <p style={{ margin: "0 0 8px", fontSize: 13, fontWeight: 600 }}>Update application status:</p>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            {APP_STATUSES.map(s => (
              <button
                key={s}
                disabled={submitting}
                onClick={() => handleApply(s)}
                style={{
                  ...S.statusChip,
                  background: appStatus === s ? "var(--blue)" : "var(--line)",
                  color:      appStatus === s ? "#fff"       : "var(--ink)",
                }}
              >
                {s.replace("_", " ")}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function SummaryCard({ emoji, label, value, color = "var(--blue)" }) {
  return (
    <div style={{ ...S.summaryCard, borderColor: color }}>
      <span style={{ fontSize: 24 }}>{emoji}</span>
      <div style={{ marginTop: 6 }}>
        <div style={{ fontSize: 22, fontWeight: 800, color }}>{value}</div>
        <div style={{ fontSize: 12, color: "var(--muted)" }}>{label}</div>
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────
// Main Page
// ─────────────────────────────────────────────

export default function Opportunities({ token, onExpired }) {
  const [items,    setItems]    = useState([]);
  const [summary,  setSummary]  = useState(null);
  const [loading,  setLoading]  = useState(true);
  const [error,    setError]    = useState("");

  // Filters
  const [search,   setSearch]   = useState("");
  const [category, setCategory] = useState("all");
  const [mode,     setMode]     = useState("");
  const [sort,     setSort]     = useState("match");
  const [page,     setPage]     = useState(1);
  const [hasNext,  setHasNext]  = useState(false);
  const [total,    setTotal]    = useState(0);

  // Sub-views
  const [view,     setView]     = useState("feed");   // feed | saved | applications
  const [saved,    setSaved]    = useState([]);
  const [apps,     setApps]     = useState([]);

  // Submit URL
  const [urlInput, setUrlInput] = useState("");
  const [urlMsg,   setUrlMsg]   = useState("");
  const [urlBusy,  setUrlBusy]  = useState(false);

  // Collecting
  const [collecting, setCollecting] = useState(false);
  const [collectMsg, setCollectMsg] = useState("");

  const searchTimer = useRef(null);

  // ── Fetch feed ──────────────────────────────
  const fetchFeed = useCallback(async (pg = 1, reset = false) => {
    setLoading(true);
    setError("");
    try {
      const res = await searchOpportunities(token, {
        q:        search,
        category: category === "all" ? "" : category,
        mode,
        sort,
        page:     pg,
        per_page: 20,
      });
      if (reset || pg === 1) {
        setItems(res.results || []);
      } else {
        setItems(prev => [...prev, ...(res.results || [])]);
      }
      setTotal(res.total || 0);
      setHasNext(res.has_next || false);
      setPage(pg);
    } catch (e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
      else setError(e.message || "Could not load opportunities.");
    } finally {
      setLoading(false);
    }
  }, [token, search, category, mode, sort]);

  // ── Fetch summary ────────────────────────────
  const fetchSummary = useCallback(async () => {
    try {
      const s = await getOpportunitySummary(token);
      setSummary(s);
    } catch {/* silent */}
  }, [token]);

  // ── Fetch saved + apps ───────────────────────
  const fetchSaved = useCallback(async () => {
    try {
      const s = await getSavedOpportunities(token);
      setSaved(s);
    } catch {/* silent */}
  }, [token]);

  const fetchApps = useCallback(async () => {
    try {
      const a = await getMyApplications(token);
      setApps(a);
    } catch {/* silent */}
  }, [token]);

  // Initial load
  useEffect(() => {
    fetchFeed(1, true);
    fetchSummary();
    fetchSaved();
    fetchApps();
  }, []);

  // Debounced search
  useEffect(() => {
    clearTimeout(searchTimer.current);
    searchTimer.current = setTimeout(() => fetchFeed(1, true), 400);
    return () => clearTimeout(searchTimer.current);
  }, [search, category, mode, sort]);

  async function handleCollect() {
    setCollecting(true);
    setCollectMsg("");
    try {
      const res = await triggerOpportunityCollection(token);
      setCollectMsg(`✅ Collected ${res.total_new} new opportunities!`);
      fetchFeed(1, true);
      fetchSummary();
    } catch (e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
      setCollectMsg("Collection failed.");
    } finally {
      setCollecting(false);
    }
  }

  async function handleSubmitURL() {
    if (!urlInput.trim()) return;
    setUrlBusy(true);
    setUrlMsg("");
    try {
      const res = await submitOpportunityURL(token, urlInput.trim());
      if (res.status === "added") {
        setUrlMsg("✅ Opportunity added!");
        setUrlInput("");
        fetchFeed(1, true);
      } else if (res.status === "duplicate") {
        setUrlMsg("Already in our database.");
      } else {
        setUrlMsg(res.message || "Could not process that URL.");
      }
    } catch (e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
      setUrlMsg("Error submitting URL.");
    } finally {
      setUrlBusy(false);
    }
  }

  async function handleRefreshMatches() {
    try {
      await refreshMyMatches(token);
      fetchFeed(1, true);
    } catch {/* silent */}
  }

  // ─────────────────────────────────────────────
  // Render
  // ─────────────────────────────────────────────

  return (
    <div className="tasks">
      {/* Header */}
      <div style={S.header}>
        <div>
          <h1 style={{ margin: 0, fontSize: 24 }}>🎯 Opportunity Hub</h1>
          <p style={{ margin: "4px 0 0", color: "var(--muted)", fontSize: 14 }}>
            Discover opportunities. Build skills. Don't miss out.
          </p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button
            style={S.iconBtn}
            onClick={handleCollect}
            disabled={collecting}
            title="Refresh opportunities from sources"
          >
            {collecting ? "⏳" : "🔄"} Refresh
          </button>
          <button style={S.iconBtn} onClick={handleRefreshMatches} title="Recalculate match scores">
            ✨ Update Matches
          </button>
        </div>
      </div>

      {collectMsg && <p style={{ fontSize: 13, color: "#059669", marginBottom: 8 }}>{collectMsg}</p>}

      {/* Summary cards */}
      {summary && (
        <div style={S.summaryRow}>
          <SummaryCard emoji="🎯" label="Recommended"   value={summary.recommended}  color="#3b82f6" />
          <SummaryCard emoji="⚡" label="Closing Soon"  value={summary.closing_soon} color="#d97706" />
          <SummaryCard emoji="🔖" label="Saved"         value={summary.saved}        color="#8b5cf6" />
          <SummaryCard emoji="📝" label="In Progress"   value={summary.in_progress}  color="#059669" />
        </div>
      )}

      {/* Sub-view tabs */}
      <div style={S.tabs}>
        {[["feed","Browse"], ["saved","Saved"], ["applications","Applications"]].map(([v, l]) => (
          <button
            key={v}
            style={{ ...S.tab, ...(view === v ? S.tabActive : {}) }}
            onClick={() => setView(v)}
          >
            {l}
          </button>
        ))}
      </div>

      {/* ─── FEED VIEW ─── */}
      {view === "feed" && (
        <>
          {/* Search */}
          <div style={S.searchRow}>
            <input
              style={S.searchInput}
              placeholder="Search by title, skill, organizer…"
              value={search}
              onChange={e => setSearch(e.target.value)}
            />
          </div>

          {/* Category filters */}
          <div style={S.catRow}>
            {CATEGORIES.map(c => (
              <button
                key={c.id}
                onClick={() => setCategory(c.id)}
                style={{ ...S.catBtn, ...(category === c.id ? S.catBtnActive : {}) }}
              >
                {c.label}
              </button>
            ))}
          </div>

          {/* Mode + Sort */}
          <div style={{ display: "flex", gap: 10, marginBottom: 16, flexWrap: "wrap" }}>
            <select
              value={mode}
              onChange={e => setMode(e.target.value)}
              style={S.select}
            >
              {MODE_OPTIONS.map(o => <option key={o.id} value={o.id}>{o.label}</option>)}
            </select>
            <select
              value={sort}
              onChange={e => setSort(e.target.value)}
              style={S.select}
            >
              {SORT_OPTIONS.map(o => <option key={o.id} value={o.id}>{o.label}</option>)}
            </select>
            <span style={{ fontSize: 13, color: "var(--muted)", alignSelf: "center" }}>
              {total} opportunities
            </span>
          </div>

          {/* Results */}
          {error && <p className="error">{error}</p>}
          {loading && items.length === 0 && (
            <div style={S.emptyState}>
              <div style={{ fontSize: 32 }}>🔍</div>
              <p>Loading opportunities…</p>
            </div>
          )}
          {!loading && items.length === 0 && !error && (
            <div style={S.emptyState}>
              <div style={{ fontSize: 48 }}>🎯</div>
              <p style={{ fontWeight: 600 }}>No opportunities found</p>
              <p style={{ color: "var(--muted)", fontSize: 13 }}>Try different filters or refresh to fetch new ones.</p>
            </div>
          )}

          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            {items.map(opp => (
              <OpportunityCard
                key={opp.id}
                opp={opp}
                token={token}
                onExpired={onExpired}
                onSaveChange={fetchSummary}
                onApplyChange={fetchApps}
              />
            ))}
          </div>

          {hasNext && (
            <button
              style={{ ...S.iconBtn, width: "100%", marginTop: 12, padding: "12px" }}
              onClick={() => fetchFeed(page + 1)}
              disabled={loading}
            >
              {loading ? "Loading…" : "Load more"}
            </button>
          )}
        </>
      )}

      {/* ─── SAVED VIEW ─── */}
      {view === "saved" && (
        <>
          <h2 style={S.sectionTitle}>Saved Opportunities</h2>
          {saved.length === 0 ? (
            <div style={S.emptyState}>
              <div style={{ fontSize: 48 }}>🔖</div>
              <p>No saved opportunities yet.</p>
              <p style={{ color: "var(--muted)", fontSize: 13 }}>Tap the 🏷️ icon on any card to save it.</p>
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              {saved.map(item => (
                <OpportunityCard
                  key={item.id}
                  opp={{ ...item.opportunity, is_saved: true }}
                  token={token}
                  onExpired={onExpired}
                  onSaveChange={() => { fetchSaved(); fetchSummary(); }}
                  onApplyChange={fetchApps}
                />
              ))}
            </div>
          )}
        </>
      )}

      {/* ─── APPLICATIONS VIEW ─── */}
      {view === "applications" && (
        <>
          <h2 style={S.sectionTitle}>My Applications</h2>
          {apps.length === 0 ? (
            <div style={S.emptyState}>
              <div style={{ fontSize: 48 }}>📝</div>
              <p>No applications tracked yet.</p>
              <p style={{ color: "var(--muted)", fontSize: 13 }}>
                Click "Track Application" on any opportunity to start tracking.
              </p>
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              {apps.map(app => (
                <ApplicationCard
                  key={app.id}
                  app={app}
                  token={token}
                  onExpired={onExpired}
                  onUpdate={fetchApps}
                />
              ))}
            </div>
          )}
        </>
      )}

      {/* ─── Submit URL ─── */}
      <div style={S.submitBox}>
        <h3 style={{ margin: "0 0 10px", fontSize: 15 }}>📎 Know a great opportunity?</h3>
        <div style={{ display: "flex", gap: 8 }}>
          <input
            style={{ ...S.searchInput, flex: 1 }}
            placeholder="Paste URL here…"
            value={urlInput}
            onChange={e => setUrlInput(e.target.value)}
            onKeyDown={e => e.key === "Enter" && handleSubmitURL()}
          />
          <button style={S.iconBtn} onClick={handleSubmitURL} disabled={urlBusy || !urlInput.trim()}>
            {urlBusy ? "Adding…" : "Add"}
          </button>
        </div>
        {urlMsg && <p style={{ margin: "8px 0 0", fontSize: 13, color: urlMsg.startsWith("✅") ? "#059669" : "var(--coral)" }}>{urlMsg}</p>}
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────
// Application Card
// ─────────────────────────────────────────────

function ApplicationCard({ app, token, onExpired, onUpdate }) {
  const [status,    setStatus]    = useState(app.status);
  const [busy,      setBusy]      = useState(false);
  const [generating, setGenerating] = useState(false);
  const [taskMsg,   setTaskMsg]   = useState("");

  const statusColors = {
    interested:    "#3b82f6",
    applying:      "#8b5cf6",
    applied:       "#059669",
    registered:    "#059669",
    shortlisted:   "#d97706",
    selected:      "#10b981",
    completed:     "#6b7280",
    rejected:      "#ef4444",
    not_interested:"#9ca3af",
  };
  const color = statusColors[status] || "#6b7280";

  async function updateStatus(s) {
    setBusy(true);
    try {
      await applyToOpportunity(token, app.opportunity.id, { status: s });
      setStatus(s);
      onUpdate?.();
    } catch(e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
    } finally {
      setBusy(false);
    }
  }

  async function generateTasks() {
    // Track deadline in calendar panel instead of creating tasks
    setGenerating(true);
    try {
      setTaskMsg("🔔 Deadline already in your calendar panel.");
    } catch(e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
    } finally {
      setGenerating(false);
    }
  }

  return (
    <div style={S.card}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12 }}>
        <div>
          <h3 style={{ margin: "0 0 4px", fontSize: 15, fontWeight: 700 }}>{app.opportunity.title}</h3>
          <p style={{ margin: 0, fontSize: 13, color: "var(--muted)" }}>
            {app.opportunity.organizer || app.opportunity.source_name}
          </p>
        </div>
        <span style={{ padding: "4px 12px", borderRadius: 999, fontSize: 12, fontWeight: 700, background: color + "22", color }}>
          {status.replace("_", " ")}
        </span>
      </div>

      <div style={{ display: "flex", gap: 8, marginTop: 10, flexWrap: "wrap" }}>
        <DeadlineChip opp={app.opportunity} />
      </div>

      <div style={{ display: "flex", gap: 8, marginTop: 12, flexWrap: "wrap" }}>
        {APP_STATUSES.slice(0, 5).map(s => (
          <button
            key={s}
            disabled={busy}
            onClick={() => updateStatus(s)}
            style={{
              ...S.statusChip,
              background: status === s ? color : "var(--line)",
              color:      status === s ? "#fff"  : "var(--ink)",
            }}
          >
            {s.replace("_", " ")}
          </button>
        ))}
      </div>

      <div style={{ display: "flex", gap: 8, marginTop: 10 }}>
        {app.opportunity.official_registration_url && (
          <a href={app.opportunity.official_registration_url} target="_blank" rel="noreferrer" style={S.applyLink}>
            Open →
          </a>
        )}
        <button style={S.ghostBtn} onClick={generateTasks} disabled={generating}>
          {generating ? "…" : "🔔 Deadline tracked"}
        </button>
      </div>
      {taskMsg && <p style={{ fontSize: 12, marginTop: 6, color: taskMsg.startsWith("✅") ? "#059669" : "var(--coral)" }}>{taskMsg}</p>}
    </div>
  );
}

// ─────────────────────────────────────────────
// Styles
// ─────────────────────────────────────────────

const S = {
  header: {
    display: "flex", justifyContent: "space-between",
    alignItems: "flex-start", marginBottom: 16, flexWrap: "wrap", gap: 10,
  },
  summaryRow: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))",
    gap: 10,
    marginBottom: 16,
  },
  summaryCard: {
    background: "var(--card)",
    border: "2px solid",
    borderRadius: 12,
    padding: "12px 16px",
    textAlign: "center",
  },
  tabs: { display: "flex", gap: 4, marginBottom: 16, background: "var(--line)", borderRadius: 10, padding: 4 },
  tab: {
    flex: 1, padding: "8px", border: "none", background: "transparent",
    borderRadius: 8, cursor: "pointer", fontSize: 13, color: "var(--muted)",
  },
  tabActive: { background: "var(--card)", color: "var(--ink)", fontWeight: 700 },
  searchRow: { marginBottom: 12 },
  searchInput: {
    width: "100%", padding: "10px 14px", borderRadius: 10,
    border: "1px solid var(--line)", background: "var(--card)",
    color: "var(--ink)", fontSize: 14, boxSizing: "border-box",
  },
  catRow: { display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 12 },
  catBtn: {
    padding: "6px 14px", borderRadius: 999, border: "1px solid var(--line)",
    background: "transparent", cursor: "pointer", fontSize: 12, color: "var(--muted)",
  },
  catBtnActive: { background: "var(--blue)", color: "#fff", border: "1px solid var(--blue)", fontWeight: 600 },
  select: {
    padding: "7px 12px", borderRadius: 8, border: "1px solid var(--line)",
    background: "var(--card)", color: "var(--ink)", fontSize: 13, cursor: "pointer",
  },
  card: {
    background: "var(--card)", borderRadius: 16,
    padding: "18px 20px", border: "1px solid var(--line)",
  },
  catBadge: {
    padding: "2px 10px", borderRadius: 999, fontSize: 11,
    background: "var(--line)", color: "var(--muted)", fontWeight: 600,
  },
  modeBadge: {
    padding: "2px 10px", borderRadius: 999, fontSize: 11,
    background: "var(--line)", color: "var(--ink)",
  },
  saveBtn: {
    background: "transparent", border: "none",
    cursor: "pointer", fontSize: 20, padding: 4, flexShrink: 0,
  },
  expandBtn: {
    background: "transparent", border: "none",
    color: "var(--muted)", fontSize: 12, cursor: "pointer",
    marginTop: 8, padding: 0,
  },
  expandedSection: {
    marginTop: 10, padding: 12,
    background: "var(--bg)", borderRadius: 8,
  },
  actions: { display: "flex", gap: 8, marginTop: 14, flexWrap: "wrap", alignItems: "center" },
  applyLink: {
    display: "inline-block", padding: "8px 16px",
    background: "var(--blue)", color: "#fff",
    borderRadius: 8, fontSize: 13, fontWeight: 600,
    textDecoration: "none",
  },
  ghostBtn: {
    background: "transparent", border: "1px solid var(--line)",
    borderRadius: 8, padding: "7px 12px", cursor: "pointer",
    fontSize: 12, color: "var(--muted)",
  },
  iconBtn: {
    background: "var(--line)", border: "none",
    borderRadius: 8, padding: "8px 14px", cursor: "pointer",
    fontSize: 13, color: "var(--ink)", fontWeight: 600,
  },
  applyPanel: {
    marginTop: 12, padding: 12,
    background: "var(--bg)", borderRadius: 8,
  },
  statusChip: {
    padding: "5px 12px", borderRadius: 999,
    border: "none", cursor: "pointer", fontSize: 11, fontWeight: 600,
  },
  submitBox: {
    marginTop: 24, padding: "16px 20px",
    background: "var(--card)", borderRadius: 16,
    border: "1px dashed var(--line)",
  },
  sectionTitle: { margin: "0 0 12px", fontSize: 17, fontWeight: 700 },
  emptyState: {
    textAlign: "center", padding: "40px 20px",
    color: "var(--ink)",
  },
};
