import { useEffect, useRef, useState } from "react";
import { captureText, createTask, transcribeAudio } from "./api";

// ISO time ko <input type="datetime-local"> ke format mein badalta hai
function toLocalInput(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  if (isNaN(d)) return "";
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16);
}

const MAX_RECORD_MS = 60000;

function micErrorMessage(err) {
  if (err?.name === "NotAllowedError")
    return "Mic access is blocked. Check Windows Settings > Privacy > Microphone.";
  if (err?.name === "NotFoundError") return "No microphone found.";
  return "Could not start the microphone.";
}

export default function Capture({ token, onSaved, onExpired, incoming }) {
  const [text, setText] = useState("");
  const [draft, setDraft] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [voice, setVoice] = useState("idle"); // idle | recording | transcribing
  const [tagInput, setTagInput] = useState("");  // Feature 1: tags

  const tokenRef = useRef(token);
  tokenRef.current = token;

  const recorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);
  const timerRef = useRef(null);
  const cancelledRef = useRef(false);
  const startingRef = useRef(false);

  // avatar pe click se aaya clipboard ya screenshot text
  useEffect(() => {
    if (!incoming?.text) return;
    setText(incoming.text);
    setDraft(null);
    setError("");
  }, [incoming]);

  function handleError(err) {
    if (err.message === "SESSION_EXPIRED") onExpired();
    else if (err instanceof TypeError)
      setError("Cannot reach the server. Is Django running?");
    else setError(err.message);
  }

  // override: voice se aaya text seedha bhejne ke liye
  async function extract(override) {
    const source = typeof override === "string" ? override : text;
    setError("");
    setBusy(true);
    try {
      const r = await captureText(tokenRef.current, source);
      setDraft({
        title: r.title,
        deadline: toLocalInput(r.deadline),
        complexity: r.complexity,
        planned_start: toLocalInput(new Date(Date.now() + 2 * 3600 * 1000).toISOString()),
        tags: [],  // Feature 1: initialize empty tags
        // Student fields
        task_type: "other",
        subject: "",
        total_marks: null,
        weightage: null,
        course_code: "",
        syllabus: "",
      });
    } catch (err) {
      handleError(err);
    } finally {
      setBusy(false);
    }
  }

  // ---------- Voice ----------
  function releaseMic() {
    clearTimeout(timerRef.current);
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    recorderRef.current = null;
  }

  async function handleStopped(mimeType) {
    const chunks = chunksRef.current;
    chunksRef.current = [];
    releaseMic();

    if (cancelledRef.current || chunks.length === 0) {
      setVoice("idle");
      return;
    }

    const blob = new Blob(chunks, { type: mimeType || "audio/webm" });
    setVoice("transcribing");
    try {
      const r = await transcribeAudio(tokenRef.current, blob);
      const heard = (r.text || "").trim();
      if (!heard) {
        setError("Could not hear anything, try again closer to the mic.");
        return;
      }
      setText(heard);
      await extract(heard);
    } catch (err) {
      handleError(err);
    } finally {
      setVoice("idle");
    }
  }

  async function startRecording() {
    if (recorderRef.current || startingRef.current) return;
    startingRef.current = true;
    setError("");
    setDraft(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
        ? "audio/webm;codecs=opus"
        : "";
      const rec = mime
        ? new MediaRecorder(stream, { mimeType: mime })
        : new MediaRecorder(stream);

      chunksRef.current = [];
      cancelledRef.current = false;
      rec.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };
      rec.onstop = () => {
        handleStopped(rec.mimeType);
      };
      rec.start();

      recorderRef.current = rec;
      streamRef.current = stream;
      setVoice("recording");
      timerRef.current = setTimeout(stopRecording, MAX_RECORD_MS);
    } catch (err) {
      setError(micErrorMessage(err));
    } finally {
      startingRef.current = false;
    }
  }

  function stopRecording() {
    clearTimeout(timerRef.current);
    const rec = recorderRef.current;
    if (rec && rec.state === "recording") rec.stop();
  }

  function cancelRecording() {
    cancelledRef.current = true;
    stopRecording();
  }

  // avatar menu ke "Speak" se recording shuru
  const startRef = useRef(null);
  startRef.current = startRecording;
  useEffect(() => window.beacon?.onVoiceStart(() => startRef.current?.()), []);

  // component hatne par mic band
  useEffect(
    () => () => {
      cancelledRef.current = true;
      const rec = recorderRef.current;
      if (rec && rec.state === "recording") rec.stop();
      releaseMic();
    },
    []
  );

  async function save() {
    if (!draft.title.trim() || !draft.deadline) {
      setError("Title and deadline are required");
      return;
    }
    setError("");
    setBusy(true);
    try {
      await createTask(token, {
        title: draft.title.trim(),
        deadline: new Date(draft.deadline).toISOString(),
        complexity: Number(draft.complexity),
        planned_start: draft.planned_start ? new Date(draft.planned_start).toISOString() : null,
        tags: draft.tags || [],  // Feature 1: send tags
        // Student fields
        task_type: draft.task_type || "other",
        subject: draft.subject?.trim() || "",
        total_marks: draft.total_marks ? Number(draft.total_marks) : null,
        weightage: draft.weightage ? Number(draft.weightage) : null,
        course_code: draft.course_code?.trim() || "",
        syllabus: draft.syllabus?.trim() || "",
      });
      setText("");
      setDraft(null);
      setTagInput("");
      await onSaved();
    } catch (err) {
      handleError(err);
    } finally {
      setBusy(false);
    }
  }

  function addTag() {
    const tag = tagInput.trim().toLowerCase();
    if (!tag || draft.tags.includes(tag)) return;
    setDraft({ ...draft, tags: [...draft.tags, tag] });
    setTagInput("");
  }

  function removeTag(tag) {
    setDraft({ ...draft, tags: draft.tags.filter((t) => t !== tag) });
  }

  if (draft) {
    return (
      <div className="task">
        <strong>Confirm task</strong>
        <input
          value={draft.title}
          onChange={(e) => setDraft({ ...draft, title: e.target.value })}
          placeholder="Title"
        />
        <input
          type="datetime-local"
          value={draft.deadline}
          onChange={(e) => setDraft({ ...draft, deadline: e.target.value })}
        />
        {!draft.deadline && (
          <p className="muted">No deadline found, please pick one.</p>
        )}
        <label className="muted">
          Complexity (1 easy, 5 hard):{" "}
          <input
            type="number"
            min="1"
            max="5"
            value={draft.complexity}
            onChange={(e) =>
              setDraft({ ...draft, complexity: e.target.value })
            }
          />
        </label>
        <label className="muted">
          When will you start?{" "}
          <input
            type="datetime-local"
            value={draft.planned_start || ""}
            onChange={(e) =>
              setDraft({ ...draft, planned_start: e.target.value })
            }
          />
        </label>

        {/* STUDENT-CENTRIC FIELDS */}
        <div style={{ marginTop: 12, padding: 12, background: "var(--line)", borderRadius: 8 }}>
          <strong style={{ fontSize: 13 }}>📚 Student Info (Optional)</strong>
          
          <label className="muted" style={{ marginTop: 8, display: "block" }}>
            Type:
            <select
              value={draft.task_type || "other"}
              onChange={(e) => setDraft({ ...draft, task_type: e.target.value })}
              style={{ marginLeft: 8, padding: "4px 8px", fontSize: 13 }}
            >
              <option value="other">Other</option>
              <option value="assignment">📝 Assignment</option>
              <option value="exam">📖 Exam</option>
              <option value="project">🚀 Project</option>
              <option value="lab">🧪 Lab Work</option>
              <option value="quiz">❓ Quiz</option>
              <option value="homework">✏️ Homework</option>
            </select>
          </label>

          <label className="muted" style={{ marginTop: 8, display: "block" }}>
            Subject/Course:
            <input
              value={draft.subject || ""}
              onChange={(e) => setDraft({ ...draft, subject: e.target.value })}
              placeholder="e.g. Data Structures, Web Dev"
              style={{ marginLeft: 8, flex: 1, fontSize: 13, width: "60%" }}
            />
          </label>

          <label className="muted" style={{ marginTop: 8, display: "block" }}>
            Course Code:
            <input
              value={draft.course_code || ""}
              onChange={(e) => setDraft({ ...draft, course_code: e.target.value })}
              placeholder="e.g. CS201, DBMS-301"
              style={{ marginLeft: 8, fontSize: 13, width: "40%" }}
            />
          </label>

          <div style={{ display: "flex", gap: 12, marginTop: 8 }}>
            <label className="muted" style={{ flex: 1 }}>
              Total Marks:
              <input
                type="number"
                value={draft.total_marks || ""}
                onChange={(e) => setDraft({ ...draft, total_marks: e.target.value })}
                placeholder="e.g. 100"
                style={{ marginLeft: 8, fontSize: 13, width: "60px" }}
              />
            </label>

            <label className="muted" style={{ flex: 1 }}>
              Weightage (%):
              <input
                type="number"
                step="0.1"
                value={draft.weightage || ""}
                onChange={(e) => setDraft({ ...draft, weightage: e.target.value })}
                placeholder="e.g. 20"
                style={{ marginLeft: 8, fontSize: 13, width: "60px" }}
              />
            </label>
          </div>

          {/* Syllabus — optional, triggers AI study plan in Roadmap */}
          <label className="muted" style={{ marginTop: 10, display: "block" }}>
            Syllabus (optional):
          </label>
          <textarea
            rows={4}
            value={draft.syllabus || ""}
            onChange={(e) => setDraft({ ...draft, syllabus: e.target.value })}
            placeholder={"Paste your syllabus or list topics here.\nBEACON will generate a full study plan with YouTube playlists.\n\nExample:\nUnit 1: SQL, Normalization, ER Diagrams\nUnit 2: Transactions, ACID, Concurrency"}
            style={{
              width: "100%",
              marginTop: 6,
              fontSize: 12,
              padding: "8px 10px",
              borderRadius: 8,
              border: "1px solid var(--line)",
              background: "var(--bg)",
              color: "var(--ink)",
              resize: "vertical",
              boxSizing: "border-box",
            }}
          />
          {draft.syllabus?.trim() && (
            <p style={{ fontSize: 11, color: "var(--green)", marginTop: 4 }}>
              ✓ Syllabus saved — click "Roadmap" after creating the task to get your AI study plan.
            </p>
          )}
        </div>

        {/* Feature 1: Tags input */}
        <div>
          <label className="muted">Tags (e.g. exam, lab, assignment)</label>
          <div style={{ display: "flex", gap: 8, marginTop: 6 }}>
            <input
              value={tagInput}
              onChange={(e) => setTagInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && (e.preventDefault(), addTag())}
              placeholder="Type tag and press Enter"
              style={{ flex: 1 }}
            />
            <button type="button" className="ghost small" onClick={addTag}>
              Add
            </button>
          </div>
          {draft.tags && draft.tags.length > 0 && (
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 8 }}>
              {draft.tags.map((tag) => (
                <span
                  key={tag}
                  style={{
                    fontSize: 12,
                    padding: "4px 10px",
                    borderRadius: 999,
                    background: "#f4d35e",
                    color: "#121212",
                    cursor: "pointer",
                  }}
                  onClick={() => removeTag(tag)}
                  title="Click to remove"
                >
                  {tag} ×
                </span>
              ))}
            </div>
          )}
        </div>

        {error && <p className="error">{error}</p>}
        <div className="actions">
          <button onClick={save} disabled={busy}>
            {busy ? "Saving..." : "Save"}
          </button>
          <button className="ghost" onClick={() => setDraft(null)}>
            Cancel
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="task">
      <textarea
        rows={3}
        placeholder="Paste a message or notice, or press Speak, BEACON will find the task..."
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      {voice === "recording" && (
        <p className="muted">Listening... say your task, then press Stop.</p>
      )}
      {voice === "transcribing" && <p className="muted">Transcribing...</p>}
      {error && <p className="error">{error}</p>}
      <div className="actions">
        {voice === "recording" ? (
          <>
            <button onClick={stopRecording}>Stop and send</button>
            <button className="ghost" onClick={cancelRecording}>
              Cancel
            </button>
          </>
        ) : (
          <>
            <button
              onClick={() => extract()}
              disabled={busy || voice !== "idle" || !text.trim()}
            >
              {busy ? "Reading..." : "Extract task"}
            </button>
            <button
              className="ghost"
              onClick={startRecording}
              disabled={busy || voice !== "idle"}
            >
              Speak
            </button>
          </>
        )}
      </div>
    </div>
  );
}