import { useEffect, useState, useRef } from "react";
import Calendar from "./Calendar";
import Capture from "./Capture";
import Countdown from "./Countdown";
import Roadmap from "./Roadmap";
import TodoList from "./TodoList";
import OverwhelmMode from "./OverwhelmMode";
import ResistanceModal from "./ResistanceModal";
import MicroActionsPanel from "./MicroActionsPanel";
import XPBar from "./XPBar";
import TaskInitiationPrompt from "./TaskInitiationPrompt";
import { completeTask, getCompleted, getFirstStep, getNudge, getRecovery, getTasks, snoozeTask, shareTask, syncGitHub, trackPostponement, trackTaskStarted, applyIntervention, getSavedOpportunities } from "./api";
import { computeAvatarState, dueText, taskTone } from "./avatarState";

function greeting() {
  const h = new Date().getHours();
  if (h < 5) return "Still up?";
  if (h < 12) return "Good morning";
  if (h < 17) return "Good afternoon";
  return "Good evening";
}

function startOfWeek() {
  const d = new Date();
  d.setHours(0, 0, 0, 0);
  d.setDate(d.getDate() - ((d.getDay() + 6) % 7)); // Monday se
  return d;
}

function computeStats(pending, done) {
  const today = new Date().toDateString();
  const weekStart = startOfWeek();
  return {
    dueToday: pending.filter(
      (t) => new Date(t.deadline).toDateString() === today
    ).length,
    next: pending.length ? dueText(pending[0]).replace("due in ", "") : "None",
    snoozes: [...pending, ...done].reduce((s, t) => s + t.snooze_count, 0),
    doneWeek: done.filter(
      (t) => t.completed_at && new Date(t.completed_at) >= weekStart
    ).length,
    doneTotal: done.length,
  };
}

function FirstStep({ token, taskId, onExpired }) {
  const [step, setStep] = useState("");
  const [left, setLeft] = useState(0);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  useEffect(() => {
    if (left <= 0) return undefined;
    const t = setTimeout(() => setLeft((s) => s - 1), 1000);
    return () => clearTimeout(t);
  }, [left]);

  async function start() {
    setBusy(true);
    setErr("");
    try {
      const r = await getFirstStep(token, taskId);
      setStep(r.step);
      setLeft(300);
    } catch (e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
      else setErr("Could not get a first step, try again.");
    } finally {
      setBusy(false);
    }
  }

  const mm = String(Math.floor(left / 60)).padStart(2, "0");
  const ss = String(left % 60).padStart(2, "0");

  return (
    <div>
      {!step && (
        <button className="ghost" onClick={start} disabled={busy}>
          {busy ? "Thinking..." : "Start in 5 min"}
        </button>
      )}
      {step && <p><strong>{step}</strong></p>}
      {step && left > 0 && <p className="muted">Timer: {mm}:{ss}</p>}
      {step && left === 0 && <p className="muted">Time's up. Keep going if you're in flow!</p>}
      {err && <p className="error">{err}</p>}
    </div>
  );
}

function Recovery({ task, token, onExpired }) {
  const [plan, setPlan] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [copied, setCopied] = useState(false);

  const hoursLeft = (new Date(task.deadline) - Date.now()) / 36e5;
  if (hoursLeft > 24) return null;

  async function load() {
    setBusy(true);
    setErr("");
    try {
      setPlan(await getRecovery(token, task.id));
    } catch (e) {
      if (e.message === "SESSION_EXPIRED") onExpired();
      else setErr("Could not build a recovery plan, try again.");
    } finally {
      setBusy(false);
    }
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(plan.message);
      setCopied(true);
    } catch {
      setErr("Could not copy, select the text manually.");
    }
  }

  return (
    <div>
      {!plan && (
        <button className="ghost" onClick={load} disabled={busy}>
          {busy ? "Thinking..." : hoursLeft <= 0 ? "Recovery plan" : "Backup plan"}
        </button>
      )}
      {plan && (
        <div>
          <p><strong>What you can still save:</strong></p>
          <ol>
            {plan.salvage.map((s, i) => (
              <li key={i}>{s}</li>
            ))}
          </ol>
          <p><strong>Extension request draft:</strong></p>
          <textarea rows={7} readOnly value={plan.message} />
          <div className="actions">
            <button className="ghost" onClick={copy}>
              {copied ? "Copied" : "Copy message"}
            </button>
          </div>
        </div>
      )}
      {err && <p className="error">{err}</p>}
    </div>
  );
}

function TaskCard({ task, token, run, openId, setOpenId, onExpired, front, setResistanceTask, setInitiationTask }) {
  const [shareEmail, setShareEmail] = useState("");
  const [shareMsg, setShareMsg] = useState("");
  const [showNotes, setShowNotes] = useState(false);  // Feature 6: notes toggle

  async function handleShare() {
    if (!shareEmail.trim()) return;
    try {
      await shareTask(token, task.id, shareEmail);
      setShareMsg(`Shared with ${shareEmail}`);
      setShareEmail("");
    } catch (e) {
      setShareMsg(e.message);
    }
  }

  async function handleGitHubSync() {
    try {
      await syncGitHub(token, task.id);
      await run(() => Promise.resolve());
    } catch (e) {
      // silent fail
    }
  }

  return (
    <div className={`task toned tone-${taskTone(task)}${front ? " front" : ""}`}>
      <div className="task-top">
        <strong>{task.title}</strong>
        <span className="score">{task.priority_score}</span>
      </div>
      <p className="muted">{task.priority_reason}</p>
      {/* Feature 3: Live countdown — BIGGER and more visible */}
      <div style={{ marginTop: 8, marginBottom: 8 }}>
        <Countdown deadline={task.deadline} />
      </div>
      {task.planned_start && (
        <p className="muted">
          You will start: {new Date(task.planned_start).toLocaleString()}
        </p>
      )}
      {task.internal_deadline && (
        <p className="muted">
          Aim to finish by: {new Date(task.internal_deadline).toLocaleString()}
        </p>
      )}

      {/* Feature 1: Tags */}
      {task.tags && task.tags.length > 0 && (
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 8 }}>
          {task.tags.map((tag) => (
            <span
              key={tag}
              style={{
                fontSize: 11,
                padding: "2px 8px",
                borderRadius: 999,
                background: "var(--yellow)",
                color: "var(--ink)",
              }}
            >
              {tag}
            </span>
          ))}
        </div>
      )}

      {/* Feature 12: Notes */}
      {task.notes && (
        <div style={{ marginTop: 10 }}>
          <button
            className="ghost small"
            onClick={() => setShowNotes(!showNotes)}
          >
            {showNotes ? "Hide" : "Show"} Notes
          </button>
          {showNotes && (
            <div
              style={{
                marginTop: 8,
                padding: 12,
                background: "#fff1c9",
                borderRadius: 12,
                fontSize: 13,
                whiteSpace: "pre-wrap",
              }}
            >
              {task.notes}
            </div>
          )}
        </div>
      )}

      {/* Feature 18: GitHub commit */}
      {task.github_repo && (
        <div style={{ marginTop: 10, padding: 10, background: "#f0f0f0", borderRadius: 8 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
            <span style={{ fontSize: 12, fontWeight: 600 }}>📦 {task.github_repo}</span>
            <button className="ghost small" onClick={handleGitHubSync}>
              Refresh
            </button>
          </div>
          {task.last_commit ? (
            <p className="muted" style={{ fontSize: 12, margin: 0 }}>
              Last commit: {task.last_commit.slice(0, 60)}...
            </p>
          ) : (
            <p className="muted" style={{ fontSize: 12, margin: 0 }}>
              No commits yet
            </p>
          )}
        </div>
      )}

      {/* Todo List feature */}
      {openId === task.id && (
        <TodoList token={token} taskId={task.id} onExpired={onExpired} />
      )}

      {/* Micro-Actions Panel */}
      {openId === task.id && (
        <MicroActionsPanel token={token} task={task} onExpired={onExpired} />
      )}

      <FirstStep token={token} taskId={task.id} onExpired={onExpired} />
      <Recovery task={task} token={token} onExpired={onExpired} />

      <div className="actions">
        <button
          className="ghost"
          onClick={() => setOpenId(openId === task.id ? null : task.id)}
        >
          {openId === task.id ? "Hide roadmap" : "Roadmap"}
        </button>
        <button onClick={() => run(() => snoozeTask(token, task.id))}>
          Snooze
        </button>
        <button onClick={() => run(() => completeTask(token, task.id))}>
          Done
        </button>

        {/* Show "Struggling?" only if snoozed 2+ times OR deadline within 48h */}
        {(task.snooze_count >= 2 || (new Date(task.deadline) - Date.now()) / 36e5 <= 48) && (
          <button
            className="ghost small"
            style={{ color: "var(--coral)" }}
            onClick={() => setResistanceTask(task)}
          >
            😓 Struggling?
          </button>
        )}

        {/* Show "Start" only if preferred_start_time is within 30 min OR deadline within 6h */}
        {(() => {
          const hoursLeft = (new Date(task.deadline) - Date.now()) / 36e5;
          const startSoon = task.preferred_start_time
            ? Math.abs(new Date(task.preferred_start_time) - Date.now()) / 60000 <= 30
            : false;
          return (hoursLeft <= 6 || startSoon) ? (
            <button
              className="ghost small"
              onClick={() => setInitiationTask(task)}
            >
              🚀 Start
            </button>
          ) : null;
        })()}
      </div>

      {/* Feature 16: Share task - cleaner UI */}
      <details style={{ marginTop: 12 }}>
        <summary style={{ cursor: "pointer", fontSize: 13, color: "var(--muted)" }}>
          Share this task
        </summary>
        <div style={{ marginTop: 8, display: "flex", gap: 8 }}>
          <input
            type="email"
            placeholder="Enter email"
            value={shareEmail}
            onChange={(e) => setShareEmail(e.target.value)}
            style={{ flex: 1, fontSize: 13, padding: "6px 10px" }}
          />
          <button className="ghost small" onClick={handleShare}>
            Share
          </button>
        </div>
        {shareMsg && <p className="muted" style={{ marginTop: 6 }}>{shareMsg}</p>}
      </details>

      {openId === task.id && (
        <Roadmap token={token} taskId={task.id} onExpired={onExpired} />
      )}
    </div>
  );
}

export default function TaskList({ token, onExpired, onStats, incoming }) {
  const [tasks, setTasks] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [openId, setOpenId] = useState(null);
  const [focusId, setFocusId] = useState(null);
  const [expanded, setExpanded] = useState(false);
  const [draggedId, setDraggedId] = useState(null);
  const [filterTag, setFilterTag] = useState("");
  const [overwhelmMode, setOverwhelmMode] = useState(false);
  const [resistanceTask, setResistanceTask] = useState(null);
  const [initiationTask, setInitiationTask] = useState(null);
  const [oppDeadlines, setOppDeadlines] = useState([]); // saved opportunity deadlines

  const captureRef = useRef(null);

  // Feature 10: custom order from localStorage
  function loadCustomOrder() {
    try {
      const stored = localStorage.getItem("beacon_task_order");
      return stored ? JSON.parse(stored) : [];
    } catch {
      return [];
    }
  }

  function saveCustomOrder(order) {
    try {
      localStorage.setItem("beacon_task_order", JSON.stringify(order));
    } catch {
      // ignore
    }
  }

  function applyCustomOrder(taskList) {
    const order = loadCustomOrder();
    if (order.length === 0) return taskList;
    const map = new Map(taskList.map((t) => [t.id, t]));
    const sorted = [];
    order.forEach((id) => {
      if (map.has(id)) sorted.push(map.get(id));
    });
    // append tasks not in custom order
    taskList.forEach((t) => {
      if (!order.includes(t.id)) sorted.push(t);
    });
    return sorted;
  }

  async function run(action) {
    try {
      setError("");
      await action();
      const [pending, done] = await Promise.all([
        getTasks(token),
        getCompleted(token).catch(() => []),
      ]);
      // Feature 10: apply custom drag order
      setTasks(applyCustomOrder(pending));
      onStats?.(computeStats(pending, done));
    } catch (err) {
      if (err.message === "SESSION_EXPIRED") onExpired();
      else if (err instanceof TypeError)
        setError("Cannot reach the server. Is Django running?");
      else setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  // Feature 10: drag handlers
  function handleDragStart(e, taskId) {
    setDraggedId(taskId);
    e.dataTransfer.effectAllowed = "move";
  }

  function handleDragOver(e) {
    e.preventDefault();
    e.dataTransfer.dropEffect = "move";
  }

  function handleDrop(e, targetId) {
    e.preventDefault();
    if (!draggedId || draggedId === targetId) return;

    const newOrder = [...tasks];
    const dragIdx = newOrder.findIndex((t) => t.id === draggedId);
    const targetIdx = newOrder.findIndex((t) => t.id === targetId);

    if (dragIdx === -1 || targetIdx === -1) return;

    const [removed] = newOrder.splice(dragIdx, 1);
    newOrder.splice(targetIdx, 0, removed);

    setTasks(newOrder);
    saveCustomOrder(newOrder.map((t) => t.id));
    setDraggedId(null);
  }

  useEffect(() => {
    run(() => Promise.resolve());
    // Fetch saved opportunities for deadline panel (no tasks created)
    getSavedOpportunities(token)
      .then((saved) => {
        const deadlines = saved
          .map((s) => s.opportunity)
          .filter((o) => o.registration_deadline || o.deadline)
          .map((o) => ({
            id: o.id,
            title: o.title,
            deadline: o.registration_deadline || o.deadline,
          }));
        setOppDeadlines(deadlines);
      })
      .catch(() => {}); // silent — panel still works without opp deadlines
  }, []);

  useEffect(() => {
    if (loading) return;
    window.beacon?.sendAvatarState(computeAvatarState(tasks));
  }, [tasks, loading]);

  useEffect(() => {
    if (loading || !tasks[0]) return undefined;
    const top = tasks[0];
    const base = computeAvatarState(tasks);
    let cancelled = false;
    getNudge(token, top.id, base.tone)
      .then((r) => {
        if (!cancelled && r?.message) {
          window.beacon?.sendAvatarState({ tone: base.tone, message: r.message });
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [tasks, loading]);

  useEffect(() => () => window.beacon?.sendAvatarState(null), []);

  // Feature 6: Keyboard shortcuts
  useEffect(() => {
    function handleKey(e) {
      if (e.ctrlKey && e.key === "n") {
        e.preventDefault();
        captureRef.current?.querySelector("textarea")?.focus();
      }
      if (e.key === "Escape") {
        setOpenId(null);
      }
    }
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, []);

  const focused = tasks.find((t) => t.id === focusId) ?? tasks[0];
  const others = tasks.filter((t) => t !== focused);
  const shared = { token, run, openId, setOpenId, onExpired, setResistanceTask, setInitiationTask };

  // Feature 1: filter by tag
  const filteredTasks = filterTag
    ? tasks.filter((t) => t.tags && t.tags.includes(filterTag))
    : tasks;

  const displayFocused = filteredTasks.find((t) => t.id === focusId) ?? filteredTasks[0];
  const displayOthers = filteredTasks.filter((t) => t !== displayFocused);

  // Feature 1: collect all unique tags
  const allTags = [...new Set(tasks.flatMap((t) => t.tags || []))].sort();

  // Feature 10: drag props
  const dragProps = (taskId) => ({
    draggable: expanded,  // only draggable in expanded view
    onDragStart: (e) => handleDragStart(e, taskId),
    onDragOver: handleDragOver,
    onDrop: (e) => handleDrop(e, taskId),
    className: draggedId === taskId ? "task toned dragging" : undefined,
  });

  // If Overwhelm Mode is active, show only that view
  if (overwhelmMode) {
    return (
      <OverwhelmMode
        tasks={tasks}
        token={token}
        onTaskSelect={(task) => {
          setOverwhelmMode(false);
          setFocusId(task.id);
          setOpenId(task.id);
        }}
        onExit={() => setOverwhelmMode(false)}
      />
    );
  }

  return (
    <>
      <div className="tasks">
        <div className="hero hero-row">
          <div>
            <h1>{greeting()}</h1>
            <p className="muted">
              {loading ? "" : `${tasks.length} pending task(s)`}
            </p>
          </div>
          {!loading && tasks.length > 2 && (
            <button
              onClick={() => setOverwhelmMode(true)}
              style={{ background: "linear-gradient(135deg, #667eea 0%, #764ba2 100%)", border: "none", borderRadius: 12, padding: "12px 20px", color: "white", cursor: "pointer", fontSize: 14, fontWeight: 600, boxShadow: "0 4px 12px rgba(102,126,234,0.3)" }}
            >
              😰 Overwhelmed?
            </button>
          )}
        </div>

        {/* XP Bar - always visible */}
        <XPBar token={token} onExpired={onExpired} />

        {/* Task Initiation Prompt */}
        {initiationTask && (
          <TaskInitiationPrompt
            task={initiationTask}
            onStart={async () => {
              await trackTaskStarted(token, initiationTask.id).catch(() => {});
              setInitiationTask(null);
              setOpenId(initiationTask.id);
            }}
            onPostpone={async () => {
              await trackPostponement(token, initiationTask.id).catch(() => {});
              setInitiationTask(null);
            }}
            onDismiss={() => setInitiationTask(null)}
          />
        )}

        {/* Resistance Diagnosis Modal */}
        {resistanceTask && (
          <ResistanceModal
            task={resistanceTask}
            onAction={async (reason) => {
              await applyIntervention(token, resistanceTask.id, reason).catch(() => {});
              setOpenId(resistanceTask.id);
              setResistanceTask(null);
            }}
            onReschedule={() => setResistanceTask(null)}
            onDismiss={() => setResistanceTask(null)}
          />
        )}


        {allTags.length > 0 && (
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 16 }}>
            <button
              className={filterTag === "" ? "small" : "ghost small"}
              onClick={() => setFilterTag("")}
            >
              All ({tasks.length})
            </button>
            {allTags.map((tag) => (
              <button
                key={tag}
                className={filterTag === tag ? "small" : "ghost small"}
                onClick={() => setFilterTag(tag)}
              >
                {tag} ({tasks.filter((t) => t.tags?.includes(tag)).length})
              </button>
            ))}
          </div>
        )}

        <div ref={captureRef}>
          <Capture
            token={token}
            onSaved={() => run(() => Promise.resolve())}
            onExpired={onExpired}
            incoming={incoming}
          />
        </div>

        {error && <p className="error">{error}</p>}
        {loading && <p className="muted">Loading...</p>}
        {!loading && !error && filteredTasks.length === 0 && (
          <div className="empty">
            <p className="muted">
              {filterTag ? `No tasks with tag "${filterTag}"` : "No pending tasks. Check your wall 🎉"}
            </p>
          </div>
        )}

        {filteredTasks.length > 1 && (
          <div className="stack-bar">
            <span className="muted">
              {expanded ? "All tasks" : "Top priority on top"}
            </span>
            <div className="actions">
              {!expanded && focused !== tasks[0] && (
                <button className="ghost small" onClick={() => setFocusId(null)}>
                  Back to top
                </button>
              )}
              <button
                className="ghost small"
                onClick={() => setExpanded((e) => !e)}
              >
                {expanded ? "Collapse" : `Show all ${tasks.length}`}
              </button>
            </div>
          </div>
        )}

        {filteredTasks.length > 0 &&
          (expanded ? (
            <div className="list">
              {filteredTasks.map((t) => (
                <div key={t.id} {...dragProps(t.id)}>
                  <TaskCard task={t} {...shared} />
                </div>
              ))}
            </div>
          ) : (
            <div className="deck">
              <TaskCard task={displayFocused} {...shared} front />
              {displayOthers.length > 0 && (
                <div className="peeks">
                  {displayOthers.slice(0, 3).map((t, i) => (
                    <div
                      key={t.id}
                      role="button"
                      tabIndex={0}
                      className={`peek tone-${taskTone(t)}`}
                      style={{ "--i": i }}
                      onClick={() => setFocusId(t.id)}
                      onKeyDown={(e) => e.key === "Enter" && setFocusId(t.id)}
                    >
                      <span className="peek-title">{t.title}</span>
                      <span className="peek-meta">{dueText(t)}</span>
                    </div>
                  ))}
                </div>
              )}
              {displayOthers.length > 3 && (
                <p className="muted more">+{displayOthers.length - 3} more in the stack</p>
              )}
            </div>
          ))}
      </div>

      <aside className="right">
        <Calendar tasks={tasks} oppDeadlines={oppDeadlines} />
      </aside>
    </>
  );
}
