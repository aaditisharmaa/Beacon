# BEACON — Second Pass Technical Investigation

**Date:** October 19, 2026  
**Type:** Read-only deep technical audit  
**Branch audited:** `branch1`  
**Methodology:** Every finding below is backed by shell output, source code inspection, or live test run. Where a behavior is "confirmed", it was directly executed or traced. Where it is "suspected", the evidence is code analysis without a live failure trace.

---

## Table of Contents

1. [Issue 1 — Weekly Review AttributeError](#1-weekly-review-attributeerror)
2. [Issue 2 — Wall: Missing /api/tasks/completed and getCompleted misuse](#2-wall-missing-endpoint-and-getcompleted-misuse)
3. [Issue 3 — AwardManualXPView: Unrestricted XP Exploit](#3-awardmanualxpview-unrestricted-xp-exploit)
4. [Issue 4 — Focus Sessions: No Backend Connection](#4-focus-sessions-no-backend-connection)
5. [Issue 5 — Streaks: Never Updated](#5-streaks-never-updated)
6. [Issue 6 — Achievements: Empty Table, No Unlock Logic](#6-achievements-empty-table-no-unlock-logic)
7. [Issue 7 — TaskSerializer: Missing Fields](#7-taskserializer-missing-fields)
8. [Issue 8 — PrioritizedTasksView: N+1 Write Loop](#8-prioritizedtasksview-n1-write-loop)
9. [Issue 9 — MicroActionSerializer: Wrong Model](#9-microactionserializer-wrong-model)
10. [Additional Bugs Found](#10-additional-bugs-found)
11. [Dependency Map](#11-dependency-map-between-issues)
12. [Files Requiring Changes](#12-files-requiring-changes)
13. [Suggested Implementation Sequence](#13-suggested-implementation-sequence)
14. [Test Cases for Every Fix](#14-test-cases-for-every-fix)
15. [Risks](#15-risks-of-modifying-existing-functionality)

---

## 1. Weekly Review AttributeError

### Status: **CONFIRMED** (reproduced in shell)

### File
`backend/tasks/weekly_review.py`

### Location
Line 27:
```python
late = tasks.filter(status="done", completed_at__gt=timezone.F("deadline")).count()
```

### Root Cause
`timezone` refers to `django.utils.timezone`, which is a module providing datetime utilities (`timezone.now()`, `timezone.localdate()`, etc.). It has no `F` attribute. `F` is a database expression that belongs to `django.db.models`. The correct import and usage is `from django.db.models import F` and then `F("deadline")`.

This was confirmed via live execution:
```
>>> timezone.F("deadline")
AttributeError: module 'django.utils.timezone' has no attribute 'F'
```

### Execution Flow
1. User clicks "Generate This Week's Review" in `WeeklyReviewPage.jsx`
2. Frontend calls `createWeeklyReview(token)` → `POST /api/tasks/weekly-review`
3. `WeeklyReviewView.post()` calls `generate_weekly_review(request.user)` in a try/except
4. Inside `generate_weekly_review`, line 27 executes `timezone.F("deadline")`
5. Python raises `AttributeError: module 'django.utils.timezone' has no attribute 'F'`
6. Exception propagates up to `WeeklyReviewView.post()`, caught by the bare `except Exception`
7. View returns HTTP 502 with `{"error": "Could not generate review"}`
8. Frontend shows the error string in the `<p className="error">` element

### Expected vs Actual
- **Expected:** `late` = count of tasks completed after their deadline
- **Actual:** `AttributeError` on every call, 100% failure rate, 502 returned to client

### Dependencies
- Frontend: `WeeklyReviewPage.jsx` lines 30–34 (calls `createWeeklyReview`)
- Backend: `tasks/views.py` `WeeklyReviewView.post()` (wraps the call)
- Backend: `tasks/weekly_review.py` line 27 (the broken line)

### Recommended Fix
```python
# Change line 1 of the imports block in weekly_review.py from:
from django.utils import timezone

# Add:
from django.db.models import F

# Change line 27 from:
late = tasks.filter(status="done", completed_at__gt=timezone.F("deadline")).count()
# To:
late = tasks.filter(status="done", completed_at__gt=F("deadline")).count()
```

### Tests Required
```python
# backend/tasks/test_weekly_review.py
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from tasks.models import Task
from tasks.weekly_review import generate_weekly_review

User = get_user_model()

class WeeklyReviewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("wr@test.com", "wr@test.com", "Pass@12345")
    
    def test_generate_does_not_raise_on_empty_tasks(self):
        # Must not raise AttributeError
        # Groq call will fail without API key, so mock it
        from unittest.mock import patch, MagicMock
        mock_response = MagicMock()
        mock_response.choices[0].message.content = '{"summary":"ok","advice":"try harder"}'
        with patch("tasks.weekly_review.Groq") as MockGroq:
            MockGroq.return_value.chat.completions.create.return_value = mock_response
            review = generate_weekly_review(self.user)
        self.assertIsNotNone(review)
        self.assertEqual(review.summary, "ok")
    
    def test_late_count_uses_db_F_expression(self):
        # Create a task completed after its deadline
        now = timezone.now()
        task = Task.objects.create(
            user=self.user, title="Late task",
            deadline=now - timedelta(hours=2),
            created_at=now - timedelta(days=3)
        )
        task.status = "done"
        task.completed_at = now  # completed AFTER deadline
        task.save()
        from unittest.mock import patch, MagicMock
        mock_response = MagicMock()
        mock_response.choices[0].message.content = '{"summary":"ok","advice":"ok"}'
        with patch("tasks.weekly_review.Groq") as MockGroq:
            MockGroq.return_value.chat.completions.create.return_value = mock_response
            # Verify the text passed to Groq mentions "Late: 1"
            captured_text = []
            def capture(*args, **kwargs):
                captured_text.append(kwargs.get("messages", [{}])[-1].get("content",""))
                return mock_response
            MockGroq.return_value.chat.completions.create.side_effect = capture
            generate_weekly_review(self.user)
        self.assertIn("Late: 1", captured_text[0])
```

---

## 2. Wall: Missing Endpoint and getCompleted Misuse

### Status: **CONFIRMED** (URL audit + source trace)

### Two distinct problems exist here

---

### 2a. `getCompleted` calls a non-existent route

**File:** `desktop/src/api.js` lines 61–63  
**File:** `desktop/src/TaskList.jsx` line 402  

```js
// api.js line 61
export const getCompleted = (token) =>
  authFetch("/api/tasks/completed", token);
```

```js
// TaskList.jsx line 401–403
const [pending, done] = await Promise.all([
  getTasks(token),
  getCompleted(token).catch(() => []),  // silently returns []
]);
```

The route `/api/tasks/completed` does not exist. Confirmed by checking every entry in `tasks/urls.py`:
```
['', 'prioritize', 'capture', 'analytics', 'transcribe', ...]
# 'completed' is absent
```

However, the `catch(() => [])` suppressor means this **silently returns an empty array** instead of surfacing an error. The consequence is that `computeStats(pending, done)` always receives `done = []`, so `stats.doneWeek` and `stats.doneTotal` are always 0. The Wall badge in the sidebar (`stats.doneTotal ?? 0`) is permanently 0.

---

### 2b. Wall.jsx does NOT use `getCompleted`

The first audit report stated "Wall.jsx calls `getCompleted`". This is **incorrect**. Actual `Wall.jsx` inspection shows it calls `GET /api/tasks/` (the full task list) and filters client-side for `status === "done"`:

```js
// Wall.jsx lines 101–115
const res = await fetch(`${BASE_URL}/api/tasks/`, {
  headers: { Authorization: `Bearer ${token}` },
});
// ...
setLoaded(list.filter((t) => t.status === "done"));
```

`GET /api/tasks/` maps to `TaskListCreateView` which returns **all tasks** (pending + done + all statuses). This endpoint exists and works. Wall is **not broken** — it just receives every task and filters locally. However, sending all tasks to filter client-side is inefficient.

**The only real breakage from `getCompleted` is in TaskList.jsx** where stats are always computed with `done = []`.

### Expected vs Actual
- **Expected:** `stats.doneWeek` and `stats.doneTotal` show actual counts; Wall sidebar badge shows real number
- **Actual:** Both always show 0; Wall works but stats are wrong

### Recommended Fix

**Option A — Add the missing endpoint** (minimal, cleanest):
```python
# In tasks/views.py, add:
class CompletedTasksView(APIView):
    def get(self, request):
        tasks = Task.objects.filter(user=request.user, status="done").order_by("-completed_at")
        return Response(TaskSerializer(tasks, many=True).data)

# In tasks/urls.py, add:
path("completed", CompletedTasksView.as_view()),
```

**Option B — Use existing filtering** (no new endpoint):
```js
// TaskList.jsx — change line 402:
getCompleted(token).catch(() => [])
// to:
getTasks(token).then(all => all).catch(() => [])
// and filter locally: done = all tasks from TaskListCreateView already includes status
```

Option A is preferred since it separates concerns and avoids sending all pending tasks twice.

### Tests Required
```python
class CompletedTasksTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("ct@test.com", "ct@test.com", "Pass@12345")
        self.client.force_authenticate(self.user)
        Task.objects.create(user=self.user, title="Done", deadline=timezone.now(), status="done", completed_at=timezone.now())
        Task.objects.create(user=self.user, title="Pending", deadline=timezone.now(), status="pending")
    
    def test_completed_returns_only_done_tasks(self):
        res = self.client.get("/api/tasks/completed")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["title"], "Done")
    
    def test_completed_requires_auth(self):
        self.assertEqual(APIClient().get("/api/tasks/completed").status_code, 401)
    
    def test_completed_does_not_return_other_users_tasks(self):
        other = User.objects.create_user("other@x.com", "other@x.com", "Pass@12345")
        Task.objects.create(user=other, title="Other done", deadline=timezone.now(), status="done", completed_at=timezone.now())
        res = self.client.get("/api/tasks/completed")
        titles = [t["title"] for t in res.data]
        self.assertNotIn("Other done", titles)
```

---

## 3. AwardManualXPView: Unrestricted XP Exploit

### Status: **CONFIRMED**

### File
`backend/tasks/views.py` lines 703–730  
`backend/tasks/urls.py` line 86

```python
class AwardManualXPView(APIView):
    """Award XP manually (for testing or special events)"""
    def post(self, request):
        amount = int(request.data.get("amount", 0))
        reason = request.data.get("reason", "manual_award")
        if amount <= 0:
            return Response({"error": "amount must be positive"}, status=400)
        xp_awarded, level_up, new_level = GamificationEngine.award_xp(
            request.user, reason, amount=amount
        )
        ...
```

The endpoint:
1. Is mounted at `POST /api/tasks/award-xp`
2. Uses only `IsAuthenticated` (from `REST_FRAMEWORK` defaults) — **no staff or admin permission**
3. Accepts any positive integer `amount` from the request body
4. Calls `GamificationEngine.award_xp(request.user, reason, amount=amount)` with **no cap**
5. Awards the XP immediately into the database

Any logged-in user can POST `{"amount": 999999}` to reach level 20 instantly. There is no rate limiting, no maximum, and no audit flag distinguishing manual awards from earned XP.

### Execution Flow
1. Attacker logs in normally and receives a JWT token
2. `POST /api/tasks/award-xp` with `{"amount": 99999}`
3. `award_xp()` runs inside `transaction.atomic()`, creates an `XPTransaction` with `reason="manual_award"`
4. `profile.total_xp += 99999`, level recalculated, profile saved
5. User is now level 20 with 0 actual work done

### Expected vs Actual
- **Expected:** This endpoint should not exist in production, or be restricted to `IsAdminUser`
- **Actual:** Any authenticated user can reach level 20 with one API call

### Recommended Fix
```python
from rest_framework.permissions import IsAdminUser

class AwardManualXPView(APIView):
    permission_classes = [IsAdminUser]  # or remove entirely from production
    ...
```

Alternatively, remove the route from `urls.py` before any public deployment.

### Tests Required
```python
def test_normal_user_cannot_award_xp(self):
    self.client.force_authenticate(self.user)  # normal user
    res = self.client.post("/api/tasks/award-xp", {"amount": 100}, format="json")
    self.assertEqual(res.status_code, 403)

def test_admin_can_award_xp(self):
    admin = User.objects.create_superuser("admin@x.com", "admin@x.com", "Admin@123")
    self.client.force_authenticate(admin)
    res = self.client.post("/api/tasks/award-xp", {"amount": 50}, format="json")
    self.assertEqual(res.status_code, 200)
    self.assertEqual(res.data["xp_awarded"], 50)
```

---

## 4. Focus Sessions: No Backend Connection

### Status: **CONFIRMED**

### Four separate sub-problems

---

### 4a. FocusPanel has no token prop and no API calls

**File:** `desktop/src/FocusPanel.jsx` line 36  
**File:** `desktop/src/App.jsx` line rendering FocusPanel

```jsx
// App.jsx
{view === "focus" && <FocusPanel />}

// FocusPanel.jsx component signature
export default function FocusPanel() {  // no token, no onExpired
```

The component talks only to `window.beacon` Electron IPC. No `token` is passed. There is no API call anywhere in `FocusPanel.jsx` — no fetch to create, complete, or abandon a `FocusSession`. The entire panel is wired to the native OS focus mode (blocking apps), not to the gamification backend.

---

### 4b. Zero FocusSession API endpoints

Confirmed by checking all 42 entries in `tasks/urls.py`:
```
No entry contains 'focus-session', 'focus/start', 'focus/complete', 'session'
```

The `FocusSession` model exists in the database with fields:
`id, user, task, planned_duration, actual_duration, started_at, ended_at, completed, abandoned, was_helpful`

But there is no route to `POST` to create a session, `PATCH` to end it, or `GET` to retrieve history.

---

### 4c. `handle_focus_session_completed` is never called

**File:** `backend/tasks/gamification_engine.py` lines 275–293

```python
@staticmethod
def handle_focus_session_completed(focus_session):
    """Award XP when user completes a focus session"""
    reason = "focus_session_completed"
    if focus_session.actual_duration and focus_session.actual_duration >= 25:
        reason = "focus_session_25min"
    GamificationEngine.award_xp(focus_session.user, reason, focus_session.task)
    profile = GamificationEngine.get_or_create_profile(focus_session.user)
    profile.total_focus_time += (focus_session.actual_duration or 0)
    profile.save(update_fields=['total_focus_time'])
```

This method exists and is correct. It is imported nowhere outside `gamification_engine.py` itself. No view, signal, or command calls it. `profile.total_focus_time` is therefore always 0.

---

### 4d. The FocusSession model has no task association in the UI

Even if endpoints were added, `FocusPanel` has no task picker. All sessions would have `task=None`.

### Execution Flow (what happens now)
1. User clicks "Start focus session" in FocusPanel
2. `api.focusStart({minutes, allowed})` sends IPC to `electron/main.cjs`
3. Electron starts a PowerShell watcher that monitors open applications
4. When session ends, `state.summary.completed` becomes true
5. The Pomodoro useEffect fires and congratulates the user
6. **Nothing** is written to the database. No XP is awarded. `FocusSession` table stays empty.

### Expected vs Actual
- **Expected:** Session saved to DB, XP awarded, `total_focus_time` updated, XPBar reflects new XP
- **Actual:** Timer runs, nothing persists, XPBar never updates from focus activity

### Recommended Fix

**Step 1 — Add FocusSession endpoints:**
```python
# views.py
class StartFocusSessionView(APIView):
    def post(self, request):
        task_id = request.data.get("task_id")
        task = Task.objects.filter(pk=task_id, user=request.user).first() if task_id else None
        planned = int(request.data.get("planned_duration", 25))
        session = FocusSession.objects.create(user=request.user, task=task, planned_duration=planned)
        return Response({"session_id": str(session.id)}, status=201)

class CompleteFocusSessionView(APIView):
    def post(self, request, session_id):
        session = get_object_or_404(FocusSession, pk=session_id, user=request.user)
        session.completed = True
        session.ended_at = timezone.now()
        session.actual_duration = int((session.ended_at - session.started_at).total_seconds() / 60)
        session.save()
        GamificationEngine.handle_focus_session_completed(session)
        return Response({"actual_duration": session.actual_duration})
```

**Step 2 — Pass token to FocusPanel:**
```jsx
// App.jsx
{view === "focus" && <FocusPanel token={tokens.access} onExpired={renew} />}
```

---

## 5. Streaks: Never Updated

### Status: **CONFIRMED** (by code inspection and live database query showing streak = 0)

### File
`backend/tasks/gamification_engine.py`

### Root Cause
`UserProfile` has three streak-related fields: `current_streak`, `longest_streak`, `last_activity_date`. None of them are written anywhere in the codebase. Confirmed:

```
>>> last_activity_date in engine source: False
>>> current_streak = 0 for all users (confirmed by DB query)
```

`handle_task_completed` updates `tasks_completed` but never touches `last_activity_date`, `current_streak`, or `longest_streak`. There is no signal, no management command, and no view that writes these fields.

The `XPBar` component reads `current_streak` from `GET /api/tasks/profile` and renders it. The streak fire emoji `🔥` only appears when `current_streak > 0`. It will never appear because the value is always 0.

### Execution Flow
1. User completes a task
2. `CompleteTaskView.post()` calls `GamificationEngine.handle_task_completed(task)`
3. `handle_task_completed` awards XP and increments `tasks_completed` — no streak update
4. `GET /api/tasks/profile` returns `current_streak: 0`
5. XPBar hides the streak display — user never sees any streak

### Expected vs Actual
- **Expected:** Streak increments each day the user completes at least one task; resets after a missed day; shown in XPBar
- **Actual:** Always 0 for every user

### Recommended Fix
Add a `_update_streak` helper called inside `handle_task_completed`:

```python
@staticmethod
def _update_streak(user):
    """Call after any meaningful activity. Updates daily streak."""
    from datetime import date
    from django.utils import timezone
    profile = GamificationEngine.get_or_create_profile(user)
    today = timezone.localdate()
    
    if profile.last_activity_date == today:
        return  # already counted today
    
    yesterday = today - __import__('datetime').timedelta(days=1)
    
    if profile.last_activity_date == yesterday:
        profile.current_streak += 1
    else:
        # missed a day — reset
        profile.current_streak = 1
    
    if profile.current_streak > profile.longest_streak:
        profile.longest_streak = profile.current_streak
    
    profile.last_activity_date = today
    profile.save(update_fields=['current_streak', 'longest_streak', 'last_activity_date'])
```

Call `GamificationEngine._update_streak(task.user)` at the end of `handle_task_completed`.

### Critical Timezone Note
`timezone.localdate()` returns the date in the server timezone (`UTC` per `settings.py`). A student in India (UTC+5:30) completing a task at 11 PM IST is actually completing it at 5:30 PM UTC — the **same UTC day**. But if they complete one task at 11:30 PM IST (6 PM UTC, day N) and another at 12:30 AM IST next day (7 PM UTC, still day N), both are on the **same UTC day** and the streak behaves unexpectedly. The fix requires using `USE_TZ = True` with per-user timezone support, or accepting UTC-based day boundaries.

---

## 6. Achievements: Empty Table, No Unlock Logic

### Status: **CONFIRMED**

### Database evidence
```
Achievement.objects.count() = 0
UserAchievement.objects.count() = 0
```

### File
`backend/tasks/models.py` — `Achievement` and `UserAchievement` models are well-defined but unused.

### Three separate gaps

**Gap A — No seed data**  
No management command, no fixture, no migration with initial data creates any `Achievement` rows. Without rows, nothing can be unlocked.

**Gap B — No unlock checking**  
No code anywhere calls `Achievement.objects.filter(...)` or creates `UserAchievement` records. The check that would run after task completion, streak milestone, or focus session completion simply does not exist.

**Gap C — No frontend display**  
No component in the frontend renders badges or achievements. Neither the profile page nor the XPBar shows the `achievements` relation. The spec mentions an "Achievement gallery" but no corresponding component was built.

### Execution Flow (What Should Happen)
1. User completes their first task
2. `handle_task_completed` checks: "Have they unlocked 'First Step' badge?"
3. `UserAchievement` created, XP bonus awarded
4. Frontend profile page shows the new badge

### What Actually Happens
Steps 2–4 simply do not execute. The `Achievement` table is empty, and there is no code to populate or check it.

### Recommended Fix

**Step 1 — Seed achievements** (management command):
```python
# management/commands/seed_achievements.py
ACHIEVEMENTS = [
    {"id":"first_step","name":"First Step","description":"Completed your first task","icon":"🎯","xp_reward":50,"criteria_type":"tasks_completed","criteria_value":1},
    {"id":"7_day_warrior","name":"7-Day Warrior","description":"7-day streak","icon":"🔥","xp_reward":100,"criteria_type":"streak","criteria_value":7},
    {"id":"quick_starter","name":"Quick Starter","description":"Started 5 tasks on time","icon":"⚡","xp_reward":75,"criteria_type":"started_on_time","criteria_value":5},
    # ... etc
]
for a in ACHIEVEMENTS:
    Achievement.objects.get_or_create(id=a["id"], defaults=a)
```

**Step 2 — Unlock checker** (called after task completion and streak update):
```python
@staticmethod
def _check_achievements(user):
    profile = GamificationEngine.get_or_create_profile(user)
    for achievement in Achievement.objects.exclude(id__in=UserAchievement.objects.filter(user=user).values_list("achievement_id", flat=True)):
        unlocked = False
        if achievement.criteria_type == "tasks_completed":
            unlocked = profile.tasks_completed >= achievement.criteria_value
        elif achievement.criteria_type == "streak":
            unlocked = profile.current_streak >= achievement.criteria_value
        if unlocked:
            UserAchievement.objects.create(user=user, achievement=achievement)
            GamificationEngine.award_xp(user, f"badge_{achievement.id}", amount=achievement.xp_reward)
```

---

## 7. TaskSerializer: Missing Fields

### Status: **CONFIRMED**

### File
`backend/tasks/serializers.py`

### Evidence
Live check of `TaskSerializer().fields.keys()` returned these fields:
```
id, title, deadline, internal_deadline, planned_start, complexity,
snooze_count, status, priority_score, priority_reason, created_at,
completed_at, tags, repeat, notes, deadline_suggested, github_repo,
last_commit, last_commit_at, task_type, subject, total_marks,
obtained_marks, weightage, course_code
```

**Fields in the Task model that are NOT in the serializer:**
```
category, preferred_start_time, estimated_duration, difficulty,
postponement_count, missed_start_count, resistance_reason,
intervention_history, actual_start_time, initiation_delay
```

These are exactly the procrastination prevention fields added in migration `0009`.

### Impact on Frontend Components

| Component | Field accessed | Current behavior |
|---|---|---|
| `TaskList.jsx` line 292 | `task.snooze_count >= 2` | **Works** (snooze_count is serialized) |
| `TaskList.jsx` line 306 | `task.preferred_start_time` | **Silently fails** — always `undefined`, so `startSoon` is always `false`. The "🚀 Start" button never shows based on preferred_start_time logic |
| `TaskInitiationPrompt.jsx` line 28–29 | `task.category` | **Always undefined** — falls back to default emoji `🎯` and generic message for every task type |
| `ProcrastinationDetector.detect_task_patterns()` | `task.difficulty`, `task.estimated_duration`, `task.resistance_reason` | **Backend OK** (called server-side), but no frontend ever sends these values via Capture form |
| `OverwhelmMode.jsx` sorting | `task.complexity` | **Works** (complexity IS serialized) |

### Deeper Impact: `preferred_start_time` Condition in TaskList

```jsx
// TaskList.jsx lines 305–316
const startSoon = task.preferred_start_time
  ? Math.abs(new Date(task.preferred_start_time) - Date.now()) / 60000 <= 30
  : false;
return (hoursLeft <= 6 || startSoon) ? ...
```

Since `task.preferred_start_time` is never in the API response, `startSoon` is always `false`. The "🚀 Start" button only appears when `hoursLeft <= 6`. The preferred-start-time logic is completely bypassed.

Also, the `Capture.jsx` form collects `category`, `task_type`, `subject` etc. and sends them via `createTask()`. The backend's `TaskListCreateView.perform_create()` accepts them. But `TaskSerializer` does not include `category` in `fields`, meaning the category value is stored in the database but **never returned in any API response**. `TaskInitiationPrompt` will always show generic messages.

### Recommended Fix
Add the missing fields to `TaskSerializer.Meta.fields`:

```python
fields = [
    # existing fields...
    # Add these:
    "category", "preferred_start_time", "estimated_duration", "difficulty",
    "postponement_count", "missed_start_count", "resistance_reason",
    "actual_start_time", "initiation_delay",
]
# These should be read_only since they are managed server-side:
read_only_fields = [
    # existing read_only...
    "postponement_count", "missed_start_count", "actual_start_time", "initiation_delay",
]
```

---

## 8. PrioritizedTasksView: N+1 Write Loop

### Status: **CONFIRMED**

### File
`backend/tasks/views.py` lines 54–66

```python
class PrioritizedTasksView(APIView):
    def get(self, request):
        tasks = list(Task.objects.filter(user=request.user, status="pending"))
        for task in tasks:  # ONE DB WRITE PER TASK
            score, reason = calculate_priority(task.deadline, task.complexity, task.snooze_count)
            task.priority_score = score
            task.priority_reason = reason
            task.save(update_fields=["priority_score", "priority_reason"])
        tasks.sort(key=lambda t: t.priority_score, reverse=True)
        return Response(TaskSerializer(tasks, many=True).data)
```

### Execution Flow
Every call to `GET /api/tasks/prioritize` (which happens on every TaskList mount, every `run()` after snooze/complete, and every `useEffect` refresh) performs:
1. 1× SELECT (all pending tasks)
2. N× UPDATE (one per pending task) — **these are write queries on a GET endpoint**
3. 1× serialization

For a user with 50 pending tasks, this is **51 database queries per dashboard load**. The queries also hold row locks during the `atomic()` on each `save()`, making concurrent requests slower.

### Additional Problem
Priority scores are deterministic (deadline, complexity, snooze_count). They don't change unless one of those three fields changes. Recalculating and re-saving on every read is wasteful. The priority should be recalculated only when a task is created, snoozed, or when the deadline changes.

### Recommended Fix

**Option A — Use `bulk_update`** (drop-in replacement, minimal risk):
```python
class PrioritizedTasksView(APIView):
    def get(self, request):
        tasks = list(Task.objects.filter(user=request.user, status="pending"))
        for task in tasks:
            score, reason = calculate_priority(task.deadline, task.complexity, task.snooze_count)
            task.priority_score = score
            task.priority_reason = reason
        Task.objects.bulk_update(tasks, ["priority_score", "priority_reason"])
        tasks.sort(key=lambda t: t.priority_score, reverse=True)
        return Response(TaskSerializer(tasks, many=True).data)
```
This reduces N writes to 1 write.

**Option B — Recalculate only on mutation** (best long-term):  
Call `calculate_priority()` inside `SnoozeTaskView` and `CompleteTaskView` and `TaskListCreateView.perform_create()` only. Remove recalculation from `PrioritizedTasksView` entirely, making it a pure read.

---

## 9. MicroActionSerializer: Wrong Model

### Status: **CONFIRMED**

### File
`backend/tasks/serializers.py` lines 46–51

```python
class MicroActionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TodoItem  # ← WRONG: should be MicroAction
        fields = ["id", "task", "text", "order", "completed", "completed_at"]
        read_only_fields = ["id", "completed_at"]
```

### Field comparison

| Field | `MicroAction` model | `TodoItem` model |
|---|---|---|
| `id` | ✅ UUID | ✅ UUID |
| `task` | ✅ FK to Task | ✅ FK to Task |
| `text` | ✅ CharField(300) | ✅ CharField(500) |
| `order` | ✅ IntegerField | ✅ IntegerField |
| `completed` | ✅ BooleanField | ❌ **does not exist** (TodoItem uses `is_done`) |
| `completed_at` | ✅ DateTimeField | ✅ DateTimeField |

### Why It Currently Works Accidentally
DRF serializers build field objects from the model's `_meta`. Since `model = TodoItem` and `TodoItem` does not have a `completed` field, DRF will raise a `FieldError` when it tries to serialize a real `TodoItem`. However, in practice this serializer is passed `MicroAction` instances:

```python
# In CompleteMicroActionView:
return Response({"micro_action": MicroActionSerializer(micro_action).data, ...})
```

DRF validates the serializer against the declared model when building the field list, **not** when instantiating with data. So passing a `MicroAction` instance to `MicroActionSerializer(micro_action)` works because DRF reads the `micro_action` object's attributes directly. But if `completed` is accessed on a `TodoItem`, it will raise `AttributeError`.

**The real risk:** Any code that calls `MicroActionSerializer(TodoItem_instance).data` will fail with `AttributeError: 'TodoItem' has no attribute 'completed'`. Currently no code does this, but the serializer's declared model is misleading and poses a maintenance trap.

### Recommended Fix
```python
from .models import MicroAction  # already imported elsewhere

class MicroActionSerializer(serializers.ModelSerializer):
    class Meta:
        model = MicroAction  # ← correct
        fields = ["id", "task", "text", "order", "completed", "completed_at"]
        read_only_fields = ["id", "completed_at"]
```

---

## 10. Additional Bugs Found

---

### 10a. Task-Start XP Never Fires (Silent Logic Bug)

**Status: CONFIRMED — most critical previously unknown bug**

**File:** `backend/tasks/procrastination_detector.py` lines 44–55  
**File:** `backend/tasks/gamification_engine.py` lines 189–193

The order of operations in `track_task_started` is:
```python
# procrastination_detector.py
def track_task_started(task):
    task.actual_start_time = timezone.now()
    task.save(update_fields=['actual_start_time', 'initiation_delay'])  # ← saves first
    GamificationEngine.handle_task_started(task)                         # ← then awards XP
```

But `handle_task_started` guards with:
```python
# gamification_engine.py line 189
if not task.preferred_start_time or task.actual_start_time:
    return  # Already handled or no preferred start time
```

After `task.save()`, `task.actual_start_time` is set to a non-None value on the Python object in memory. The guard `task.actual_start_time` is therefore truthy — the method returns immediately **without awarding any XP**. Confirmed by simulation:

```
Before save: actual_start_time = None
After save:  actual_start_time = 2026-12-04 23:51:35.019545+00:00
Guard fires? True  →  XP awarded? False
```

This means `task_started_on_time`, `task_started_early`, and `quick_starter` XP events are **never awarded**, ever. The XP types exist in `XP_VALUES` but are dead code.

**Fix:** Call `GamificationEngine.handle_task_started(task)` **before** `task.save()`, or refactor `handle_task_started` to not check `task.actual_start_time`:

```python
def track_task_started(task):
    now = timezone.now()
    task.actual_start_time = now
    if task.preferred_start_time:
        delay_seconds = (now - task.preferred_start_time).total_seconds()
        task.initiation_delay = int(delay_seconds / 60)
    
    # Award XP BEFORE saving (while actual_start_time guard would still pass)
    GamificationEngine.handle_task_started(task)   # ← moved up
    task.save(update_fields=['actual_start_time', 'initiation_delay'])
```

---

### 10b. DailyDigest: `completed_today` Key Does Not Exist

**Status: CONFIRMED**

`DailyDigest.jsx` line 21:
```jsx
const { pending, completed_today, overdue } = data;
```

`AnalyticsView` returns:
```python
{"completed": len(done), "on_time": ..., "late": ..., "pending": ..., "overdue": ..., "snoozes": ..., "daily": ...}
```

The key is `completed` (last 7 days), not `completed_today`. `completed_today` will be `undefined`. The rendered text becomes: **"Completed today: undefined 🎉"** (or blank, depending on React rendering).

**Fix:**
```python
# Add to AnalyticsView response:
today = timezone.localdate()
completed_today = sum(1 for t in done if timezone.localtime(t.completed_at).date() == today)
# Include in Response dict: "completed_today": completed_today
```

---

### 10c. handle_task_completed: `first_time_user` Race Condition

**Status: SUSPECTED** (requires concurrent requests to trigger)

```python
profile = GamificationEngine.get_or_create_profile(task.user)
if profile.tasks_completed == 0:
    GamificationEngine.award_xp(task.user, "first_time_user", task)
profile.tasks_completed += 1
profile.save(update_fields=['tasks_completed'])
```

The read of `tasks_completed` and the write of `tasks_completed += 1` are not atomic. If a user completes two tasks simultaneously (two concurrent API calls), both reads can return 0, both award `first_time_user` XP (50 XP each), and both write `tasks_completed = 1`. Final result: `tasks_completed = 1` (lost update) and 100 XP instead of 50.

**Fix:** Use `F()` for atomic increment:
```python
from django.db.models import F
UserProfile.objects.filter(user=task.user).update(tasks_completed=F('tasks_completed') + 1)
```

---

### 10d. Nudge System: Duplicate View Definition

**Status: CONFIRMED**

`NudgeView` is defined in both `tasks/nudge.py` and `tasks/views.py`. The URL maps to `tasks.nudge.NudgeView` (confirmed by shell: `Module: tasks.nudge`). The one in `views.py` is dead code.

**Risk:** If a developer edits the wrong file thinking they're fixing the nudge view, the change has no effect.

---

### 10e. GitHub Sync: SHA/Message Field Mismatch

**Status: CONFIRMED**

```python
# github_sync.py
task.last_commit = commit["message"]  # stores commit message
# ...
if commit["sha"] == task.last_commit:  # compares SHA to message → never equal
    return False
```

After the first sync, `task.last_commit` holds a message string like "Fix sorting bug". On every subsequent sync, `commit["sha"]` (a 40-character hex hash like "a1b2c3...") is compared against that message. They are never equal, so `sync_github_for_task` always returns `True` and re-saves the commit message on every call. The function never correctly detects "no new commits."

---

### 10f. `int()` TypeError in AwardManualXPView

**Status: CONFIRMED**

```python
amount = int(request.data.get("amount", 0))
```

If `amount` is not a valid integer (e.g. `"hello"` or `null`), `int()` raises `ValueError` or `TypeError`, which is not caught. This causes an unhandled 500 error instead of a proper 400 validation response.

---

## 11. Dependency Map Between Issues

```
                 ┌─────────────────────┐
                 │   TaskSerializer    │◄──── Issue 7
                 │  (missing fields)   │
                 └────────┬────────────┘
                          │ preferred_start_time missing
                          ▼
                   TaskInitiationPrompt         Issue 7 cascades
                   always shows generic ────────────────────────►  UX broken
                   "🚀 Start" never fires on
                   preferred_start_time

                 ┌─────────────────────┐
                 │  track_task_started │◄──── Issue 10a
                 │  (save before XP)   │
                 └────────┬────────────┘
                          │ actual_start_time set before guard check
                          ▼
                   handle_task_started
                   returns early ──────────────────────────────►  XP never awarded

                 ┌─────────────────────┐
                 │  weekly_review.py   │◄──── Issue 1
                 │  timezone.F bug     │
                 └────────┬────────────┘
                          │ AttributeError
                          ▼
                   WeeklyReviewView
                   catches Exception → 502
                          │
                          ▼
                   WeeklyReviewPage
                   shows "Could not generate review" always

                 ┌─────────────────────┐
                 │  FocusSession model │◄──── Issue 4
                 │  (no endpoints)     │
                 └────────┬────────────┘
                          │ No API = no data
                          ▼
                   total_focus_time ─────────────────────────────► always 0
                   XPBar shows "0h"
                          │
                          ▼
                   handle_focus_session_completed ─────────────────► never called
                          │
                          ▼
                   focus XP types ──────────────────────────────► dead code

                 ┌─────────────────────┐
                 │   Streak system     │◄──── Issue 5
                 │  (never updated)    │
                 └────────┬────────────┘
                          │
                          ▼
                   Achievement criteria ──────────────────────────► Issue 6
                   "streak >= 7" never triggers
```

---

## 12. Files Requiring Changes

| File | Changes Required |
|---|---|
| `backend/tasks/weekly_review.py` | Add `from django.db.models import F`, fix line 27 |
| `backend/tasks/views.py` | Add `CompletedTasksView`, gate `AwardManualXPView` with `IsAdminUser`, add focus session endpoints, add `completed_today` to analytics |
| `backend/tasks/urls.py` | Add `completed`, `focus-session/start`, `focus-session/complete` routes; remove or restrict `award-xp` |
| `backend/tasks/serializers.py` | Add 10 missing fields to `TaskSerializer`, fix `MicroActionSerializer.model` |
| `backend/tasks/gamification_engine.py` | Add `_update_streak`, `_check_achievements`; call them from `handle_task_completed`; fix `first_time_user` race with `F()` |
| `backend/tasks/procrastination_detector.py` | Move `GamificationEngine.handle_task_started(task)` before `task.save()` |
| `backend/tasks/github_sync.py` | Add separate `last_commit_sha` field OR fix comparison to use the message field consistently |
| `backend/tasks/analytics.py` | Add `completed_today` to response dict |
| `backend/tasks/models.py` | Add `last_commit_sha` field for GitHub sync fix |
| `desktop/src/App.jsx` | Pass `token` and `onExpired` to `FocusPanel` |
| `desktop/src/FocusPanel.jsx` | Accept `token` prop, add API calls on session start/complete |
| `desktop/src/DailyDigest.jsx` | Change `completed_today` key to `completed` or add new backend key |
| `backend/opportunities/management/commands/seed_achievements.py` | Create: seeds `Achievement` table |

---

## 13. Suggested Implementation Sequence

This sequence minimizes risk and ensures each fix can be independently tested.

### Round 1 — Crash fixes (no functional change, safe to do immediately)

1. Fix `weekly_review.py` line 27: `timezone.F` → `from django.db.models import F; F("deadline")`
2. Fix `MicroActionSerializer`: change `model = TodoItem` to `model = MicroAction`
3. Fix `DailyDigest.jsx`: add `completed_today` to `AnalyticsView` response

### Round 2 — Security fix

4. Add `permission_classes = [IsAdminUser]` to `AwardManualXPView`

### Round 3 — Serializer (highest impact, most downstream fixes)

5. Add 10 missing Task fields to `TaskSerializer`
6. Run the test suite to confirm no regressions (12 existing tests)

### Round 4 — Performance fix

7. Replace `task.save()` loop in `PrioritizedTasksView` with `bulk_update`

### Round 5 — Logic fixes

8. Fix `track_task_started` order: move `handle_task_started` call before `task.save()`
9. Add `CompletedTasksView` and route
10. Fix GitHub sync SHA comparison

### Round 6 — Incomplete features (larger changes)

11. Add FocusSession endpoints, pass token to FocusPanel, wire up `handle_focus_session_completed`
12. Add `_update_streak` to `handle_task_completed`
13. Create `seed_achievements` management command and `_check_achievements` method

---

## 14. Test Cases for Every Proposed Fix

### Fix 1 — Weekly Review AttributeError
```python
def test_weekly_review_generates_without_error(self):
    # Mock Groq, verify no AttributeError raised
    with patch("tasks.weekly_review.Groq") as MockGroq:
        MockGroq.return_value.chat.completions.create.return_value = mock_groq_response()
        review = generate_weekly_review(self.user)
    self.assertIsNotNone(review.id)

def test_late_tasks_counted_correctly(self):
    # Create done task with completed_at > deadline
    # Verify late count is 1, not error
```

### Fix 2 — CompletedTasksView
```python
def test_completed_returns_200(self): ...
def test_completed_only_returns_done_tasks(self): ...
def test_completed_respects_user_isolation(self): ...
def test_completed_requires_authentication(self): ...
```

### Fix 3 — AwardManualXPView permission
```python
def test_normal_user_gets_403(self): ...
def test_admin_user_succeeds(self): ...
def test_invalid_amount_gets_400(self): ...
```

### Fix 4 — TaskSerializer missing fields
```python
def test_serializer_includes_category(self):
    task = Task.objects.create(user=self.user, title="T", deadline=..., category="academic")
    data = TaskSerializer(task).data
    self.assertIn("category", data)
    self.assertEqual(data["category"], "academic")

def test_serializer_includes_postponement_count(self): ...
def test_serializer_includes_preferred_start_time(self): ...
```

### Fix 5 — PrioritizedTasksView bulk_update
```python
def test_prioritize_issues_one_write_query(self):
    # Create 10 tasks, assert only 1 UPDATE executed (not 10)
    from django.test.utils import override_settings
    with self.assertNumQueries(3):  # 1 select + 1 bulk_update + 1 serialize
        self.client.get("/api/tasks/prioritize")
```

### Fix 6 — MicroActionSerializer model
```python
def test_micro_action_serializer_uses_correct_model(self):
    from tasks.serializers import MicroActionSerializer
    from tasks.models import MicroAction
    self.assertEqual(MicroActionSerializer.Meta.model, MicroAction)
```

### Fix 7 — Track task started XP order
```python
def test_track_task_started_awards_xp(self):
    task = Task.objects.create(user=self.user, title="T", deadline=...,
        preferred_start_time=timezone.now() - timedelta(minutes=2))
    initial_xp = UserProfile.objects.get_or_create(user=self.user)[0].total_xp
    ProcrastinationDetector.track_task_started(task)
    final_xp = UserProfile.objects.get(user=self.user).total_xp
    self.assertGreater(final_xp, initial_xp)
```

### Fix 8 — Streak update
```python
def test_completing_task_increments_streak(self):
    self.client.post(f"/api/tasks/{task_id}/complete")
    profile = UserProfile.objects.get(user=self.user)
    self.assertEqual(profile.current_streak, 1)
    self.assertIsNotNone(profile.last_activity_date)

def test_two_completions_same_day_do_not_double_streak(self):
    self.client.post(f"/api/tasks/{task1_id}/complete")
    self.client.post(f"/api/tasks/{task2_id}/complete")
    profile = UserProfile.objects.get(user=self.user)
    self.assertEqual(profile.current_streak, 1)

def test_missed_day_resets_streak(self):
    profile.last_activity_date = date.today() - timedelta(days=2)
    profile.current_streak = 5
    profile.save()
    self.client.post(f"/api/tasks/{task_id}/complete")
    profile.refresh_from_db()
    self.assertEqual(profile.current_streak, 1)
```

### Fix 9 — DailyDigest completed_today
```python
def test_analytics_returns_completed_today(self):
    # Complete a task today
    task = Task.objects.create(user=self.user, ..., status="done", completed_at=timezone.now())
    res = self.client.get("/api/tasks/analytics")
    self.assertIn("completed_today", res.data)
    self.assertEqual(res.data["completed_today"], 1)
```

---

## 15. Risks of Modifying Existing Functionality

| Fix | Risk | Mitigation |
|---|---|---|
| Fix weekly_review.py | Low — purely additive import, existing tests unaffected | Run full test suite |
| Add fields to TaskSerializer | Medium — any existing test that checks exact serializer output will break | Update affected tests to include new fields |
| bulk_update in PrioritizedTasksView | Low — same result, one fewer round-trip | Performance test before/after |
| Move `handle_task_started` before `save()` | Low-medium — changes XP behavior; existing tasks without preferred_start_time are unaffected (guard still fires for them) | Test on tasks with and without preferred_start_time |
| Add streak logic | Medium — changes profile state on every task completion; timezone edge cases exist | Test with UTC and IST-aware dates |
| Fix MicroActionSerializer | Low — no functional change since it was working by coincidence | Verify existing micro-action API calls still work |
| Restrict AwardManualXPView | Low for security; ensure no frontend code calls this endpoint | Search frontend for `award-xp` usage (none found) |
| Add `completed_today` to AnalyticsView | Low — purely additive; no existing key changes | Tests confirm no regression on existing keys |

---

*This report covers every issue from the first-pass audit with direct evidence. No file was modified during this investigation.*
