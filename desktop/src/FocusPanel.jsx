/**
 * FocusPanel — Pomodoro / focus timer
 *
 * Phase 3 fix: now connected to the backend FocusSession API.
 * - On session start  → POST /api/tasks/focus-session/start  → stores session in DB
 * - On session end    → POST /api/tasks/focus-session/<id>/complete → awards XP, updates focus time
 * - On early stop     → POST /api/tasks/focus-session/<id>/abandon  → no XP
 *
 * The Electron IPC layer (window.beacon.focusStart/Stop) still controls the
 * OS-level app-blocking feature; the backend records what actually happened.
 * If the app is not running inside Electron, OS focus mode is unavailable but
 * the timer and backend persistence still work.
 */

import { useEffect, useRef, useState } from "react";
import {
  abandonFocusSession,
  completeFocusSession,
  startFocusSession,
} from "./api";
import "./focus.css";

const DURATIONS = [1, 15, 25, 45, 60];
const STORAGE_KEY = "beacon_focus_apps";
const MAX_MINUTES = 720;

const POMODORO_WORK  = 25;
const POMODORO_BREAK = 5;

function loadSaved() {
  try {
    const v = JSON.parse(localStorage.getItem(STORAGE_KEY));
    return Array.isArray(v) ? v : [];
  } catch {
    return [];
  }
}

function saveApps(list) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(list));
  } catch {}
}

function mmss(ms) {
  const total = Math.max(0, Math.ceil(ms / 1000));
  const h  = Math.floor(total / 3600);
  const m  = Math.floor((total % 3600) / 60);
  const s  = total % 60;
  const mm = String(m).padStart(2, "0");
  const ss = String(s).padStart(2, "0");
  return h > 0 ? `${h}:${mm}:${ss}` : `${mm}:${ss}`;
}

export default function FocusPanel({ token, onExpired }) {
  const api = window.beacon;
  const electronSupported = Boolean(api?.focusStart);

  // Electron OS-level state
  const [osState,     setOsState]     = useState({ active: false });
  const [apps,        setApps]        = useState([]);
  const [selected,    setSelected]    = useState(loadSaved);
  const [loadingApps, setLoadingApps] = useState(false);

  // Timer config
  const [minutes,     setMinutes]     = useState(25);
  const [custom,      setCustom]      = useState("");
  const [pomodoro,    setPomodoro]    = useState(false);
  const [pomodoroPhase,  setPomodoroPhase]  = useState("work");
  const [pomodoroCount,  setPomodoroCount]  = useState(0);

  // Backend session tracking
  const [sessionId,   setSessionId]   = useState(null);  // active DB session ID
  const [sessionStart, setSessionStart] = useState(null); // Date when started
  const [timerActive, setTimerActive] = useState(false);
  const [endsAt,      setEndsAt]      = useState(null);  // Date the session should end
  const [violations,  setViolations]  = useState(0);

  // UI feedback
  const [error,       setError]       = useState("");
  const [lastSummary, setLastSummary] = useState(null);
  const [now,         setNow]         = useState(Date.now());

  // Keep session ID in a ref so async callbacks always see the latest value
  const sessionIdRef = useRef(null);
  sessionIdRef.current = sessionId;

  // ── Electron app-list ───────────────────────────────────────────────
  async function refreshApps() {
    if (!api?.focusApps) return;
    setLoadingApps(true);
    try { setApps(await api.focusApps()); }
    catch { setApps([]); }
    finally { setLoadingApps(false); }
  }

  useEffect(() => {
    if (!electronSupported) return undefined;
    api.focusGetState?.().then((s) => s && setOsState(s)).catch(() => {});
    refreshApps();
    return api.onFocusState?.((s) => {
      setOsState(s);
      if (s.violations !== undefined) setViolations(s.violations);
    });
  }, []);

  // ── 1-second tick ───────────────────────────────────────────────────
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, []);

  // ── Auto-complete when timer reaches zero ───────────────────────────
  useEffect(() => {
    if (!timerActive || !endsAt) return;
    if (Date.now() >= endsAt.getTime()) {
      handleSessionEnd("complete");
    }
  }, [now, timerActive, endsAt]);

  // ── Pomodoro phase transition ───────────────────────────────────────
  useEffect(() => {
    if (!pomodoro || timerActive) return;
    if (lastSummary?.completed) {
      if (pomodoroPhase === "work") {
        setPomodoroPhase("break");
        setPomodoroCount((c) => c + 1);
        setTimeout(() => startSession(), 2000);
      } else {
        setPomodoroPhase("work");
        api?.sendAvatarState?.({
          tone: "friendly",
          message: `Pomodoro ${pomodoroCount + 1} done! Ready for another round? 🎉`,
        });
      }
    }
  }, [lastSummary, timerActive, pomodoro, pomodoroPhase]);

  // ── Core: start a session ───────────────────────────────────────────
  async function startSession() {
    setError("");
    const mins = pomodoro
      ? (pomodoroPhase === "work" ? POMODORO_WORK : POMODORO_BREAK)
      : minutes;

    // 1. Create DB session
    let dbSessionId = null;
    if (token) {
      try {
        const res = await startFocusSession(token, mins, null);
        dbSessionId = res.session_id;
        setSessionId(dbSessionId);
      } catch (e) {
        if (e.message === "SESSION_EXPIRED") { onExpired?.(); return; }
        // Don't block the timer if the backend is unreachable
        console.warn("Could not start backend session:", e.message);
      }
    }

    // 2. Start Electron OS focus mode (optional)
    if (electronSupported) {
      try {
        const res = await api.focusStart({ minutes: mins, allowed: selected });
        if (!res?.ok) setError(res?.error || "Could not start OS focus mode");
        else if (res.state) setOsState(res.state);
      } catch (e) {
        setError(e.message);
      }
    }

    // 3. Activate in-app timer regardless
    const start = new Date();
    const end   = new Date(start.getTime() + mins * 60000);
    setSessionStart(start);
    setEndsAt(end);
    setTimerActive(true);
    setViolations(0);
    setLastSummary(null);
  }

  // ── Core: end a session (complete or stop early) ────────────────────
  async function handleSessionEnd(outcome) {
    // "complete" = finished naturally or manually marked done
    // "stop"     = user clicked End session early

    setTimerActive(false);
    const id = sessionIdRef.current;

    // Stop OS focus mode
    if (electronSupported) {
      try {
        const s = await api.focusStop?.();
        if (s) setOsState(s);
      } catch {}
    }

    // Record in DB
    if (token && id) {
      try {
        if (outcome === "complete") {
          await completeFocusSession(token, id);
        } else {
          await abandonFocusSession(token, id);
        }
      } catch (e) {
        if (e.message === "SESSION_EXPIRED") onExpired?.();
        // Don't block UI feedback even if API call fails
      }
    }

    setSessionId(null);
    setLastSummary({
      completed: outcome === "complete",
      minutes: minutes,
      violations,
    });
  }

  // ── Helpers ─────────────────────────────────────────────────────────
  function toggle(name) {
    setSelected((prev) => {
      const next = prev.includes(name)
        ? prev.filter((n) => n !== name)
        : [...prev, name];
      saveApps(next);
      return next;
    });
  }

  function pickPreset(d) { setMinutes(d); setCustom(""); }

  function onCustomChange(e) {
    const raw = e.target.value;
    if (raw === "") { setCustom(""); setMinutes(25); return; }
    const v = Math.min(MAX_MINUTES, Math.max(1, Math.floor(Number(raw) || 1)));
    setCustom(String(v));
    setMinutes(v);
  }

  const msLeft    = endsAt ? endsAt.getTime() - now : 0;
  const shownApps = [...new Set([...apps, ...selected])].sort();

  // ── Render ───────────────────────────────────────────────────────────
  return (
    <div className="fm-page">
      <div className="hero">
        <h1>Focus mode</h1>
        <p className="muted">
          Start a session and stay on task. Your progress is saved automatically.
        </p>
      </div>

      {timerActive ? (
        // ── Active session ─────────────────────────────────────────────
        <div className="fm-card fm-active">
          <p className="fm-label">Time left</p>
          <p className="fm-clock">{mmss(msLeft)}</p>
          <p className="muted">
            {minutes} min session · strayed {violations}{" "}
            {violations === 1 ? "time" : "times"}
          </p>
          {electronSupported && (
            <p className="muted">
              Allowed: {selected.join(", ") || "none"} (BEACON is always allowed)
            </p>
          )}
          <div className="actions" style={{ marginTop: 16, gap: 8 }}>
            <button onClick={() => handleSessionEnd("complete")}>
              ✅ Mark complete
            </button>
            <button className="ghost" onClick={() => handleSessionEnd("stop")}>
              Stop early
            </button>
          </div>
        </div>
      ) : (
        // ── Setup ──────────────────────────────────────────────────────
        <div className="fm-card">
          {lastSummary && (
            <p className="fm-summary">
              {lastSummary.completed
                ? `Session complete: ${lastSummary.minutes} min · strayed ${lastSummary.violations} ${lastSummary.violations === 1 ? "time" : "times"}. XP awarded! 🎉`
                : "Session stopped early. Keep going next time!"}
            </p>
          )}
          {error && <p className="error">{error}</p>}

          <p className="fm-label">How long?</p>

          <label style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12 }}>
            <input
              type="checkbox"
              checked={pomodoro}
              onChange={(e) => setPomodoro(e.target.checked)}
            />
            <span>🍅 Pomodoro mode (25 min work + 5 min break cycles)</span>
          </label>

          {!pomodoro && (
            <div className="fm-row">
              {DURATIONS.map((d) => (
                <button
                  key={d}
                  className={"fm-chip" + (minutes === d && !custom ? " on" : "")}
                  onClick={() => pickPreset(d)}
                >
                  {d === 1 ? "1 min (test)" : `${d} min`}
                </button>
              ))}
              <input
                className={"fm-custom" + (custom ? " on" : "")}
                type="number"
                min="1"
                max={MAX_MINUTES}
                placeholder="Custom (min)"
                value={custom}
                onChange={onCustomChange}
              />
            </div>
          )}

          {electronSupported && (
            <>
              <div className="fm-row fm-between">
                <p className="fm-label">Which apps are allowed?</p>
                <button className="ghost small" onClick={refreshApps} disabled={loadingApps}>
                  {loadingApps ? "Searching…" : "Refresh list"}
                </button>
              </div>
              <p className="muted">
                Tick only the apps you need for work. You will get a warning if anything else opens.
              </p>
              <div className="fm-apps">
                {shownApps.length === 0 && (
                  <p className="muted">
                    No apps found. Open the apps you work in and hit Refresh.
                  </p>
                )}
                {shownApps.map((name) => (
                  <label key={name} className="fm-app">
                    <input
                      type="checkbox"
                      checked={selected.includes(name)}
                      onChange={() => toggle(name)}
                    />
                    <span>{name}</span>
                  </label>
                ))}
              </div>
            </>
          )}

          <button
            onClick={startSession}
            disabled={electronSupported && selected.length === 0}
            style={{ marginTop: 12 }}
          >
            Start focus session
          </button>

          <p className="muted fm-privacy" style={{ marginTop: 12 }}>
            Privacy: only the app name is checked, on your computer, in memory.
            Window titles are never read, saved or sent.
          </p>
        </div>
      )}
    </div>
  );
}
