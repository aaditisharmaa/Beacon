const BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8001";

export async function login(email, password) {
  const res = await fetch(`${BASE_URL}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: email, password }),
  });
  if (!res.ok) {
    let msg = "Wrong email or password";
    try { const d = await res.json(); if (d.detail) msg = d.detail; } catch {}
    throw new Error(msg);
  }
  const tokens = await res.json(); // { access, refresh }
  // Attach the email so saveTokens can key per-user storage correctly
  return { ...tokens, _email: email.trim().toLowerCase() };
}

export async function register(email, password, fullName, username) {
  const res = await fetch(`${BASE_URL}/api/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      email,
      password,
      full_name: fullName,
      username,
    }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Registration failed");
  return data; // { message }
}

async function authFetch(path, token, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers: {
      // FormData pe browser khud boundary lagata hai, JSON header nahi lagana
      ...(options.body instanceof FormData
        ? {}
        : { "Content-Type": "application/json" }),
      Authorization: `Bearer ${token}`,
    },
  });
  if (res.status === 401) throw new Error("SESSION_EXPIRED");
  if (!res.ok) {
    let message = "Something went wrong";
    try {
      const data = await res.json();
      if (typeof data.error === "string") message = data.error;
    } catch {
      // response mein JSON nahi tha, default message rehne do
    }
    throw new Error(message);
  }
  return res.json();
}

export const getTasks = (token) => authFetch("/api/tasks/prioritize", token);

export const snoozeTask = (token, id) =>
  authFetch(`/api/tasks/${id}/snooze`, token, { method: "POST" });

export const completeTask = (token, id) =>
  authFetch(`/api/tasks/${id}/complete`, token, { method: "POST" });

export const captureText = (token, text) =>
  authFetch("/api/tasks/capture", token, {
    method: "POST",
    body: JSON.stringify({ text }),
  });

export const createTask = (token, task) =>
  authFetch("/api/tasks/", token, {
    method: "POST",
    body: JSON.stringify(task),
  });

export const getRoadmap = (token, id) =>
  authFetch(`/api/tasks/${id}/roadmap`, token, { method: "POST" });

export const getCompleted = (token) =>
  authFetch("/api/tasks/completed", token);

const STORAGE_KEY = "beacon_tokens";

// ── Per-user token storage ────────────────────────────────────────────────
// beacon_tokens_all  = { "a@x.com": {access,refresh,_email}, ... }
// beacon_tokens      = { access, refresh, _email }  ← active user (legacy compat)
//
// Multiple accounts can be remembered simultaneously.
// Switching accounts: call saveTokens() with the new user's tokens.
// Their old tokens remain in beacon_tokens_all under their email key.

function _getAllSaved() {
  try { return JSON.parse(localStorage.getItem("beacon_tokens_all") || "{}"); } catch { return {}; }
}
function _setAllSaved(map) {
  try { localStorage.setItem("beacon_tokens_all", JSON.stringify(map)); } catch {}
}

export function saveTokens(tokens) {
  // tokens must have { access, refresh, _email }
  const email = tokens._email || "default";
  // Save in per-user map
  const all = _getAllSaved();
  all[email] = tokens;
  _setAllSaved(all);
  // Also save as the active user
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(tokens)); } catch {}
}

export function loadTokens() {
  // Load the active user's tokens
  try {
    const d = JSON.parse(localStorage.getItem(STORAGE_KEY));
    if (d?.access && d?.refresh) return d;
  } catch {}
  // Fall back: return any saved user
  const all = _getAllSaved();
  const entries = Object.values(all);
  return entries.length ? entries[0] : null;
}

export function clearTokens() {
  try {
    // Remove active user from both stores
    const active = JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
    const email = active?._email;
    if (email) {
      const all = _getAllSaved();
      delete all[email];
      _setAllSaved(all);
    }
    localStorage.removeItem(STORAGE_KEY);
  } catch {
    try { localStorage.removeItem(STORAGE_KEY); } catch {}
  }
}

export async function refreshAccess(refresh) {
  const res = await fetch(`${BASE_URL}/api/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh }),
  });
  if (!res.ok) throw new Error("SESSION_EXPIRED");
  return res.json(); // { access }
  // Note: App.jsx spreads { ...saved, access } so _email is preserved
}

export const getNudge = (token, id, tone) =>
  authFetch(`/api/tasks/${id}/nudge`, token, {
    method: "POST",
    body: JSON.stringify({ tone }),
  });

export const getProfile = (token) => authFetch("/api/auth/profile", token);

export const saveProfile = (token, data) =>
  authFetch("/api/auth/profile", token, {
    method: "PUT",
    body: JSON.stringify(data),
  });

export const transcribeAudio = (token, blob) => {
  const form = new FormData();
  form.append("audio", blob, "voice.webm");
  return authFetch("/api/tasks/transcribe", token, {
    method: "POST",
    body: form,
  });
};

export const getFirstStep = (token, id) =>
  authFetch(`/api/tasks/${id}/first-step`, token, { method: "POST" });

export const getAnalytics = (token) => authFetch('/api/tasks/analytics', token);

export const getOpportunities = (token) => authFetch('/api/opportunities/match', token);

export const suggestSkills = (token, link, text, applyToProfile = false) =>
  authFetch('/api/auth/skills/suggest', token, {
    method: 'POST',
    body: JSON.stringify({ link, text, apply_to_profile: applyToProfile }),
  });

export const getRecovery = (token, id) =>
  authFetch(`/api/tasks/${id}/recovery`, token, { method: "POST" });

export const getCalendarStatus = (token) => authFetch('/api/calendar/status', token);

export const getCalendarEvents = (token) => authFetch('/api/calendar/events', token);

export const disconnectCalendar = (token) =>
  authFetch('/api/calendar/disconnect', token, { method: 'POST' });

export const extractMeeting = (token, title, notes) =>
  authFetch('/api/meetings/extract', token, {
    method: 'POST',
    // backend reads "text" field; title is prepended for context
    body: JSON.stringify({ text: title ? `Meeting: ${title}\n\n${notes}` : notes }),
  });

export const getRecentEvents = (token) => authFetch('/api/calendar/events?recent=1', token);

// ========== NEW ENDPOINTS (20 features) ==========

// Feature 1: filter tasks by tag
export const getTasksByTag = (token, tag) =>
  authFetch(`/api/tasks/?tag=${encodeURIComponent(tag)}`, token);

// Feature 13: smart deadline suggestion
export const suggestDeadline = (token, title, complexity) =>
  authFetch('/api/tasks/suggest-deadline', token, {
    method: 'POST',
    body: JSON.stringify({ title, complexity }),
  });

// Feature 14: weekly review
export const getWeeklyReviews = (token) => authFetch('/api/tasks/weekly-review', token);
export const createWeeklyReview = (token) =>
  authFetch('/api/tasks/weekly-review', token, { method: 'POST' });

// Feature 16: share task
export const shareTask = (token, id, email) =>
  authFetch(`/api/tasks/${id}/share`, token, {
    method: 'POST',
    body: JSON.stringify({ email }),
  });

// Feature 17: voice intent parsing
export const parseVoiceIntent = (token, text) =>
  authFetch('/api/tasks/voice-intent', token, {
    method: 'POST',
    body: JSON.stringify({ text }),
  });

// Feature 18: GitHub sync
export const syncGitHub = (token, id) =>
  authFetch(`/api/tasks/${id}/github-sync`, token, { method: 'POST' });

// ========== TODO LIST ENDPOINTS ==========

export const getTodos = (token, taskId) =>
  authFetch(`/api/tasks/${taskId}/todos`, token);

export const createTodo = (token, taskId, text, order = 0) =>
  authFetch(`/api/tasks/${taskId}/todos/create`, token, {
    method: 'POST',
    body: JSON.stringify({ text, order }),
  });

export const updateTodo = (token, taskId, todoId, updates) =>
  authFetch(`/api/tasks/${taskId}/todos/${todoId}`, token, {
    method: 'PATCH',
    body: JSON.stringify(updates),
  });

export const deleteTodo = (token, taskId, todoId) =>
  authFetch(`/api/tasks/${taskId}/todos/${todoId}/delete`, token, {
    method: 'DELETE',
  });

// ========== GAMIFICATION & PROCRASTINATION PREVENTION APIs ==========

// XP & Profile
export const getUserProfile = (token) =>
  authFetch('/api/tasks/profile', token);

export const getXPHistory = (token, limit = 20) =>
  authFetch(`/api/tasks/xp-history?limit=${limit}`, token);

export const getLevelInfo = (token) =>
  authFetch('/api/tasks/level-info', token);

// Procrastination tracking
export const trackPostponement = (token, taskId) =>
  authFetch(`/api/tasks/${taskId}/track/postponement`, token, { method: 'POST' });

export const trackMissedStart = (token, taskId) =>
  authFetch(`/api/tasks/${taskId}/track/missed-start`, token, { method: 'POST' });

export const trackTaskStarted = (token, taskId) =>
  authFetch(`/api/tasks/${taskId}/track/started`, token, { method: 'POST' });

export const checkResistance = (token, taskId) =>
  authFetch(`/api/tasks/${taskId}/check-resistance`, token);

export const getProcrastinationSummary = (token, days = 7) =>
  authFetch(`/api/tasks/procrastination-summary?days=${days}`, token);

// Resistance & Interventions
export const getResistanceReasons = (token) =>
  authFetch('/api/tasks/resistance-reasons', token);

export const applyIntervention = (token, taskId, resistanceReason) =>
  authFetch(`/api/tasks/${taskId}/apply-intervention`, token, {
    method: 'POST',
    body: JSON.stringify({ resistance_reason: resistanceReason }),
  });

export const submitInterventionFeedback = (token, interventionId, wasHelpful, userStarted) =>
  authFetch(`/api/tasks/intervention/${interventionId}/feedback`, token, {
    method: 'POST',
    body: JSON.stringify({ was_helpful: wasHelpful, user_started: userStarted }),
  });

// Micro-actions
export const getMicroActions = (token, taskId) =>
  authFetch(`/api/tasks/${taskId}/micro-actions`, token);

export const generateMicroActions = (token, taskId) =>
  authFetch(`/api/tasks/${taskId}/micro-actions/generate`, token, { method: 'POST' });

export const completeMicroAction = (token, taskId, actionId) =>
  authFetch(`/api/tasks/${taskId}/micro-actions/${actionId}/complete`, token, { method: 'POST' });

export const get2MinuteAction = (token, taskId) =>
  authFetch(`/api/tasks/${taskId}/2-minute-action`, token);

export const regenerateMicroActions = (token, taskId) =>
  authFetch(`/api/tasks/${taskId}/micro-actions/regenerate`, token, { method: 'POST' });

// ========== OPPORTUNITY DISCOVERY ENGINE APIs ==========

export const getOpportunitySummary = (token) =>
  authFetch('/api/opportunities/summary', token);

export const searchOpportunities = (token, params = {}) => {
  const qs = new URLSearchParams();
  if (params.q)        qs.set('q', params.q);
  if (params.category) qs.set('category', params.category);
  if (params.mode)     qs.set('mode', params.mode);
  if (params.status)   qs.set('status', params.status);
  if (params.sort)     qs.set('sort', params.sort);
  if (params.page)     qs.set('page', params.page);
  if (params.per_page) qs.set('per_page', params.per_page);
  return authFetch(`/api/opportunities/match?${qs.toString()}`, token);
};

export const getOpportunityDetail = (token, id) =>
  authFetch(`/api/opportunities/${id}`, token);

export const saveOpportunity = (token, id) =>
  authFetch(`/api/opportunities/${id}/save`, token, { method: 'POST' });

export const unsaveOpportunity = (token, id) =>
  authFetch(`/api/opportunities/${id}/save`, token, { method: 'DELETE' });

export const getSavedOpportunities = (token) =>
  authFetch('/api/opportunities/saved', token);

export const applyToOpportunity = (token, id, payload) =>
  authFetch(`/api/opportunities/${id}/apply`, token, {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const removeApplication = (token, id) =>
  authFetch(`/api/opportunities/${id}/apply`, token, { method: 'DELETE' });

export const getMyApplications = (token) =>
  authFetch('/api/opportunities/applications', token);

export const generateTasksFromOpportunity = (token, id) =>
  authFetch(`/api/opportunities/${id}/generate-tasks`, token, { method: 'POST' });

export const submitOpportunityURL = (token, url) =>
  authFetch('/api/opportunities/submit', token, {
    method: 'POST',
    body: JSON.stringify({ url }),
  });

export const triggerOpportunityCollection = (token) =>
  authFetch('/api/opportunities/collect', token, { method: 'POST' });

export const getOpportunitySources = (token) =>
  authFetch('/api/opportunities/sources', token);

export const refreshMyMatches = (token) =>
  authFetch('/api/opportunities/refresh-matches', token, { method: 'POST' });
 
// ========== FOCUS SESSION API (Phase 3) ==========

export const startFocusSession = (token, plannedDuration, taskId = null) =>
  authFetch('/api/tasks/focus-session/start', token, {
    method: 'POST',
    body: JSON.stringify({ planned_duration: plannedDuration, task_id: taskId }),
  });

export const completeFocusSession = (token, sessionId) =>
  authFetch(`/api/tasks/focus-session/${sessionId}/complete`, token, { method: 'POST' });

export const abandonFocusSession = (token, sessionId) =>
  authFetch(`/api/tasks/focus-session/${sessionId}/abandon`, token, { method: 'POST' });

export const getFocusSessionHistory = (token, limit = 20) =>
  authFetch(`/api/tasks/focus-session/history?limit=${limit}`, token);

// ========== SYLLABUS STUDY PLAN ==========

export const generateStudyPlan = (token, taskId, syllabus = null) =>
  authFetch(`/api/tasks/${taskId}/study-plan`, token, {
    method: 'POST',
    body: JSON.stringify(syllabus ? { syllabus } : {}),
  });

export const updateSyllabus = (token, taskId, syllabus) =>
  authFetch(`/api/tasks/${taskId}/syllabus`, token, {
    method: 'PATCH',
    body: JSON.stringify({ syllabus }),
  });

// ========== ACCOUNT & LEADERBOARD ==========

export const getAccount = (token) => authFetch('/api/auth/account', token);

export const getLeaderboard = (token, type = 'global') =>
  authFetch(`/api/auth/leaderboard?type=${type}`, token);
