import { useEffect, useState } from "react";
import { getRoadmap } from "./api";

// Feature 5: localStorage key for roadmap step checkboxes
function getStepKey(taskId, stepIndex) {
  return `roadmap_step_${taskId}_${stepIndex}`;
}

function isStepDone(taskId, stepIndex) {
  try {
    return localStorage.getItem(getStepKey(taskId, stepIndex)) === "1";
  } catch {
    return false;
  }
}

function toggleStep(taskId, stepIndex) {
  try {
    const key = getStepKey(taskId, stepIndex);
    const current = localStorage.getItem(key) === "1";
    localStorage.setItem(key, current ? "0" : "1");
  } catch {
    // ignore
  }
}

export default function Roadmap({ token, taskId, onExpired }) {
  const [roadmap, setRoadmap] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [checks, setChecks] = useState({});

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const data = await getRoadmap(token, taskId);
        if (!cancelled) {
          setRoadmap(data);
          // load checkbox states
          const initial = {};
          data.steps.forEach((_, i) => {
            initial[i] = isStepDone(taskId, i);
          });
          setChecks(initial);
        }
      } catch (err) {
        if (cancelled) return;
        if (err.message === "SESSION_EXPIRED") onExpired();
        else if (err instanceof TypeError)
          setError("Cannot reach the server. Is Django running?");
        else setError(err.message);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, [taskId]);

  function handleCheck(index) {
    toggleStep(taskId, index);
    setChecks((prev) => ({ ...prev, [index]: !prev[index] }));
  }

  if (loading) return <p className="muted">BEACON is planning...</p>;
  if (error) return <p className="error">{error}</p>;
  if (!roadmap) return null;

  const survival = roadmap.plan_type === "survival";

  return (
    <div className="roadmap">
      {roadmap.replaced && survival && (
        <p className="banner">
          Deadline is close, so the old plan was scrapped. Here is a quick
          survival plan.
        </p>
      )}
      <span className={survival ? "badge badge-hot" : "badge"}>
        {survival ? "Survival plan" : "Full plan"}
      </span>
      <div>
        {roadmap.steps.map((step, i) => (
          <div key={i} className={checks[i] ? "roadmap-step done" : "roadmap-step"}>
            <input
              type="checkbox"
              checked={checks[i] || false}
              onChange={() => handleCheck(i)}
            />
            <span>{step}</span>
          </div>
        ))}
      </div>
      {roadmap.resources.length > 0 && (
        <div className="links">
          {roadmap.resources.map((r) => (
            <a key={r.url} href={r.url} target="_blank" rel="noreferrer">
              ▶ {r.label}
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
