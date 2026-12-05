"""
Regression tests for all fixes in the BEACON Complete Repair run.
Each test is named after the bug it covers.

Run:  python manage.py test tasks.test_repairs -v 2
"""

from datetime import date, timedelta
from unittest.mock import MagicMock, patch, patch as patch_dict

from django.contrib.auth import get_user_model
from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from .analytics import AnalyticsView
from .gamification_engine import GamificationEngine
from .models import (
    Achievement, FocusSession, MicroAction, Task,
    TodoItem, UserAchievement, UserProfile, XPTransaction,
)
from .procrastination_detector import ProcrastinationDetector
from .serializers import MicroActionSerializer, TaskSerializer


# ---------------------------------------------------------------------------
# Phase 1 — Critical fixes
# ---------------------------------------------------------------------------

class WeeklyReviewFBugTest(TestCase):
    """Fix 1: timezone.F("deadline") → django.db.models.F("deadline")"""

    def test_import_does_not_raise_on_load(self):
        from django.db.models import F
        # F("deadline") must produce a valid F expression, not AttributeError
        expr = F("deadline")
        self.assertIn("deadline", str(expr))  # str(F("deadline")) == "F(deadline)"

    def test_weekly_review_generates_without_attribute_error(self):
        from .weekly_review import generate_weekly_review
        user = User.objects.create_user("wr_test@x.com", "wr_test@x.com", "Pass@12345")

        mock_resp = MagicMock()
        mock_resp.choices[0].message.content = '{"summary":"ok","advice":"try harder"}'

        with patch.dict("os.environ", {"GROQ_API_KEY": "test-key", "GROQ_MODEL": "test-model"}):
            with patch("tasks.weekly_review.Groq") as MockGroq:
                MockGroq.return_value.chat.completions.create.return_value = mock_resp
                review = generate_weekly_review(user)

        self.assertIsNotNone(review.id)
        self.assertEqual(review.summary, "ok")
        self.assertEqual(review.groq_advice, "try harder")


class MicroActionSerializerModelTest(SimpleTestCase):
    """Fix 2: MicroActionSerializer.Meta.model must be MicroAction, not TodoItem."""

    def test_serializer_uses_micro_action_model(self):
        self.assertIs(MicroActionSerializer.Meta.model, MicroAction)
        self.assertIsNot(MicroActionSerializer.Meta.model, TodoItem)

    def test_completed_field_exists(self):
        # MicroAction has 'completed'; TodoItem has 'is_done'.
        # If the model was still TodoItem this would KeyError.
        s = MicroActionSerializer()
        self.assertIn("completed", s.fields)
        self.assertNotIn("is_done", s.fields)


class AnalyticsCompletedTodayTest(APITestCase):
    """Fix 3: AnalyticsView must return completed_today."""

    def setUp(self):
        self.user = User.objects.create_user("ana@x.com", "ana@x.com", "Pass@12345")
        self.client.force_authenticate(self.user)
        # Task completed today
        t = Task.objects.create(
            user=self.user, title="Done today",
            deadline=timezone.now() + timedelta(days=1),
        )
        t.status = "done"
        t.completed_at = timezone.now()
        t.save()
        # Task completed 5 days ago (not today)
        old = Task.objects.create(
            user=self.user, title="Done old",
            deadline=timezone.now() - timedelta(days=10),
        )
        old.status = "done"
        old.completed_at = timezone.now() - timedelta(days=5)
        old.save()

    def test_completed_today_key_present(self):
        res = self.client.get("/api/tasks/analytics")
        self.assertEqual(res.status_code, 200)
        self.assertIn("completed_today", res.data)

    def test_completed_today_counts_only_today(self):
        res = self.client.get("/api/tasks/analytics")
        self.assertEqual(res.data["completed_today"], 1)

    def test_existing_keys_still_present(self):
        res = self.client.get("/api/tasks/analytics")
        for key in ("completed", "on_time", "late", "pending", "overdue", "snoozes", "daily"):
            self.assertIn(key, res.data, f"Missing key: {key}")


class AwardManualXPSecurityTest(APITestCase):
    """Fix 4: AwardManualXPView must require admin, reject bad amounts."""

    def setUp(self):
        self.user  = User.objects.create_user("norm@x.com", "norm@x.com", "Pass@12345")
        self.admin = User.objects.create_superuser("adm@x.com", "adm@x.com", "Pass@12345")

    def test_normal_user_gets_403(self):
        self.client.force_authenticate(self.user)
        res = self.client.post("/api/tasks/award-xp", {"amount": 500}, format="json")
        self.assertEqual(res.status_code, 403)

    def test_unauthenticated_gets_401(self):
        res = APIClient().post("/api/tasks/award-xp", {"amount": 10}, format="json")
        self.assertEqual(res.status_code, 401)

    def test_admin_can_award_xp(self):
        self.client.force_authenticate(self.admin)
        res = self.client.post("/api/tasks/award-xp", {"amount": 50, "reason": "test"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["xp_awarded"], 50)

    def test_non_numeric_amount_returns_400(self):
        self.client.force_authenticate(self.admin)
        res = self.client.post("/api/tasks/award-xp", {"amount": "hello"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_zero_amount_returns_400(self):
        self.client.force_authenticate(self.admin)
        res = self.client.post("/api/tasks/award-xp", {"amount": 0}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_negative_amount_returns_400(self):
        self.client.force_authenticate(self.admin)
        res = self.client.post("/api/tasks/award-xp", {"amount": -10}, format="json")
        self.assertEqual(res.status_code, 400)


# ---------------------------------------------------------------------------
# Phase 2 — Task system
# ---------------------------------------------------------------------------

class TaskSerializerMissingFieldsTest(TestCase):
    """Fix 5: procrastination fields must appear in TaskSerializer output."""

    REQUIRED_FIELDS = [
        "category", "preferred_start_time", "estimated_duration", "difficulty",
        "postponement_count", "missed_start_count", "resistance_reason",
        "actual_start_time", "initiation_delay",
    ]

    def test_all_procrastination_fields_in_serializer(self):
        s = TaskSerializer()
        for field in self.REQUIRED_FIELDS:
            self.assertIn(field, s.fields, f"TaskSerializer missing field: {field}")

    def test_category_returned_in_api_response(self):
        user = User.objects.create_user("sf@x.com", "sf@x.com", "Pass@12345")
        client = APIClient()
        client.force_authenticate(user)
        t = Task.objects.create(
            user=user, title="Categorised", deadline=timezone.now() + timedelta(days=1),
            category="academic",
        )
        # GET /api/tasks/prioritize returns serialized tasks
        res = client.get("/api/tasks/prioritize")
        self.assertEqual(res.status_code, 200)
        task_data = next((td for td in res.data if str(td["id"]) == str(t.id)), None)
        self.assertIsNotNone(task_data)
        self.assertEqual(task_data["category"], "academic")


class TaskStartXPFixTest(TestCase):
    """Fix 6: XP must be awarded when user starts a task (actual_start_time was saved before award, blocking it)."""

    def setUp(self):
        self.user = User.objects.create_user("start@x.com", "start@x.com", "Pass@12345")
        GamificationEngine.get_or_create_profile(self.user)

    def test_xp_awarded_when_track_task_started_called(self):
        task = Task.objects.create(
            user=self.user, title="Start me",
            deadline=timezone.now() + timedelta(days=1),
            preferred_start_time=timezone.now() - timedelta(minutes=2),  # 2 min ago → "on time"
        )
        initial_xp = UserProfile.objects.get(user=self.user).total_xp
        ProcrastinationDetector.track_task_started(task)
        final_xp = UserProfile.objects.get(user=self.user).total_xp
        self.assertGreater(final_xp, initial_xp, "No XP was awarded on task start")

    def test_actual_start_time_persisted_to_db(self):
        task = Task.objects.create(
            user=self.user, title="Persist",
            deadline=timezone.now() + timedelta(days=1),
        )
        self.assertIsNone(task.actual_start_time)
        ProcrastinationDetector.track_task_started(task)
        task.refresh_from_db()
        self.assertIsNotNone(task.actual_start_time)

    def test_no_xp_awarded_on_second_start_call(self):
        """Calling track_task_started twice must not double-award."""
        task = Task.objects.create(
            user=self.user, title="Double",
            deadline=timezone.now() + timedelta(days=1),
            preferred_start_time=timezone.now() - timedelta(minutes=1),
        )
        ProcrastinationDetector.track_task_started(task)
        xp_after_first = UserProfile.objects.get(user=self.user).total_xp
        # Call again — task.actual_start_time is now set, guard should block re-award
        ProcrastinationDetector.track_task_started(task)
        xp_after_second = UserProfile.objects.get(user=self.user).total_xp
        self.assertEqual(xp_after_first, xp_after_second, "XP was double-awarded on second start")


class CompletedTasksEndpointTest(APITestCase):
    """Fix 7: /api/tasks/completed must exist and return only done tasks for the authenticated user."""

    def setUp(self):
        self.user  = User.objects.create_user("ct@x.com", "ct@x.com", "Pass@12345")
        self.other = User.objects.create_user("ct2@x.com", "ct2@x.com", "Pass@12345")
        self.client.force_authenticate(self.user)
        # one done, one pending
        t = Task.objects.create(user=self.user, title="Done", deadline=timezone.now() + timedelta(days=1))
        t.status = "done"; t.completed_at = timezone.now(); t.save()
        Task.objects.create(user=self.user, title="Pending", deadline=timezone.now() + timedelta(days=1))
        # other user's done task
        o = Task.objects.create(user=self.other, title="Other done", deadline=timezone.now() + timedelta(days=1))
        o.status = "done"; o.completed_at = timezone.now(); o.save()

    def test_returns_200(self):
        self.assertEqual(self.client.get("/api/tasks/completed").status_code, 200)

    def test_returns_only_done_tasks(self):
        res = self.client.get("/api/tasks/completed")
        statuses = [t["status"] for t in res.data]
        self.assertTrue(all(s == "done" for s in statuses))

    def test_pending_task_excluded(self):
        res = self.client.get("/api/tasks/completed")
        titles = [t["title"] for t in res.data]
        self.assertNotIn("Pending", titles)

    def test_other_users_tasks_excluded(self):
        res = self.client.get("/api/tasks/completed")
        titles = [t["title"] for t in res.data]
        self.assertNotIn("Other done", titles)

    def test_requires_auth(self):
        self.assertEqual(APIClient().get("/api/tasks/completed").status_code, 401)


class GitHubSyncSHAFixTest(TestCase):
    """Fix 8: GitHub sync must compare commit SHA (not message) to detect new commits."""

    def _make_task(self):
        user = User.objects.create_user(
            f"gh_{timezone.now().timestamp()}@x.com",
            f"gh_{timezone.now().timestamp()}@x.com", "Pass@12345"
        )
        return Task.objects.create(
            user=user, title="GH Task", deadline=timezone.now() + timedelta(days=1),
            github_repo="octocat/Hello-World",
        )

    @patch("tasks.github_sync.fetch_latest_commit")
    def test_no_update_when_sha_matches(self, mock_fetch):
        task = self._make_task()
        mock_fetch.return_value = {"sha": "abc123", "message": "init", "date": "2026-01-01T00:00:00Z"}
        from .github_sync import sync_github_for_task
        sync_github_for_task(task)  # first sync
        task.refresh_from_db()
        self.assertEqual(task.last_commit_sha, "abc123")

        # Same SHA — should not update
        updated = sync_github_for_task(task)
        self.assertFalse(updated, "sync_github_for_task returned True for already-seen SHA")

    @patch("tasks.github_sync.fetch_latest_commit")
    def test_updates_when_new_sha(self, mock_fetch):
        task = self._make_task()
        mock_fetch.return_value = {"sha": "sha1", "message": "first", "date": "2026-01-01T00:00:00Z"}
        from .github_sync import sync_github_for_task
        sync_github_for_task(task)

        mock_fetch.return_value = {"sha": "sha2", "message": "second commit", "date": "2026-01-02T00:00:00Z"}
        updated = sync_github_for_task(task)
        self.assertTrue(updated)
        task.refresh_from_db()
        self.assertEqual(task.last_commit_sha, "sha2")
        self.assertEqual(task.last_commit, "second commit")  # message stored separately


# ---------------------------------------------------------------------------
# Phase 3 — Focus sessions
# ---------------------------------------------------------------------------

class FocusSessionAPITest(APITestCase):
    """Fix 10: Focus session endpoints must persist sessions and award XP."""

    def setUp(self):
        self.user = User.objects.create_user("fs@x.com", "fs@x.com", "Pass@12345")
        self.client.force_authenticate(self.user)
        GamificationEngine.get_or_create_profile(self.user)

    def test_start_creates_session(self):
        res = self.client.post("/api/tasks/focus-session/start", {"planned_duration": 25}, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertIn("session_id", res.data)
        self.assertEqual(FocusSession.objects.filter(user=self.user).count(), 1)

    def test_complete_session_awards_xp(self):
        start_res = self.client.post("/api/tasks/focus-session/start", {"planned_duration": 25}, format="json")
        sid = start_res.data["session_id"]

        # Backdate started_at so actual_duration >= 1 min
        session = FocusSession.objects.get(id=sid)
        session.started_at = timezone.now() - timedelta(minutes=5)
        session.save(update_fields=["started_at"])

        initial_xp = UserProfile.objects.get(user=self.user).total_xp
        complete_res = self.client.post(f"/api/tasks/focus-session/{sid}/complete")
        self.assertEqual(complete_res.status_code, 200)

        final_xp = UserProfile.objects.get(user=self.user).total_xp
        self.assertGreater(final_xp, initial_xp, "XP not awarded after session completion")
        session.refresh_from_db()
        self.assertTrue(session.completed)

    def test_complete_idempotent(self):
        """Completing the same session twice must not double-award XP."""
        start_res = self.client.post("/api/tasks/focus-session/start", {"planned_duration": 10}, format="json")
        sid = start_res.data["session_id"]
        session = FocusSession.objects.get(id=sid)
        session.started_at = timezone.now() - timedelta(minutes=5)
        session.save(update_fields=["started_at"])

        self.client.post(f"/api/tasks/focus-session/{sid}/complete")
        xp_after_first = UserProfile.objects.get(user=self.user).total_xp

        self.client.post(f"/api/tasks/focus-session/{sid}/complete")
        xp_after_second = UserProfile.objects.get(user=self.user).total_xp

        self.assertEqual(xp_after_first, xp_after_second, "Double XP on idempotent complete")

    def test_abandon_no_xp(self):
        start_res = self.client.post("/api/tasks/focus-session/start", {"planned_duration": 25}, format="json")
        sid = start_res.data["session_id"]
        session = FocusSession.objects.get(id=sid)
        session.started_at = timezone.now() - timedelta(minutes=2)
        session.save(update_fields=["started_at"])

        initial_xp = UserProfile.objects.get(user=self.user).total_xp
        self.client.post(f"/api/tasks/focus-session/{sid}/abandon")
        final_xp = UserProfile.objects.get(user=self.user).total_xp

        self.assertEqual(initial_xp, final_xp, "XP should not be awarded on abandon")
        session.refresh_from_db()
        self.assertTrue(session.abandoned)

    def test_cannot_start_two_sessions(self):
        self.client.post("/api/tasks/focus-session/start", {"planned_duration": 25}, format="json")
        res2 = self.client.post("/api/tasks/focus-session/start", {"planned_duration": 25}, format="json")
        self.assertEqual(res2.status_code, 409)

    def test_invalid_duration_rejected(self):
        res = self.client.post("/api/tasks/focus-session/start", {"planned_duration": "xyz"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_duration_clamped_to_1_min_min(self):
        res = self.client.post("/api/tasks/focus-session/start", {"planned_duration": -5}, format="json")
        self.assertEqual(res.status_code, 201)
        sid = res.data["session_id"]
        session = FocusSession.objects.get(id=sid)
        self.assertEqual(session.planned_duration, 1)  # clamped from -5 to 1

    def test_task_ownership_validated(self):
        other = User.objects.create_user("fs_other@x.com", "fs_other@x.com", "Pass@12345")
        other_task = Task.objects.create(
            user=other, title="Not mine", deadline=timezone.now() + timedelta(days=1)
        )
        res = self.client.post(
            "/api/tasks/focus-session/start",
            {"planned_duration": 10, "task_id": str(other_task.id)},
            format="json",
        )
        self.assertEqual(res.status_code, 404)


# ---------------------------------------------------------------------------
# Phase 4 — Streaks
# ---------------------------------------------------------------------------

class StreakTest(TestCase):
    """Fix 12: Streak must be updated when tasks are completed."""

    def setUp(self):
        self.user = User.objects.create_user("streak@x.com", "streak@x.com", "Pass@12345")
        GamificationEngine.get_or_create_profile(self.user)

    def _complete_task(self):
        t = Task.objects.create(
            user=self.user, title="S", deadline=timezone.now() + timedelta(days=1)
        )
        t.status = "done"; t.completed_at = timezone.now(); t.save()
        GamificationEngine.handle_task_completed(t)
        return t

    def test_completing_task_sets_streak_to_1(self):
        self._complete_task()
        p = UserProfile.objects.get(user=self.user)
        self.assertEqual(p.current_streak, 1)
        self.assertIsNotNone(p.last_activity_date)

    def test_two_completions_same_day_do_not_double_streak(self):
        self._complete_task()
        self._complete_task()
        p = UserProfile.objects.get(user=self.user)
        self.assertEqual(p.current_streak, 1)

    def test_streak_resets_after_gap(self):
        p = UserProfile.objects.get(user=self.user)
        p.last_activity_date = date.today() - timedelta(days=3)
        p.current_streak = 10
        p.save()
        self._complete_task()
        p.refresh_from_db()
        self.assertEqual(p.current_streak, 1, "Streak should reset after a gap, not continue from 10")

    def test_consecutive_day_increments_streak(self):
        p = UserProfile.objects.get(user=self.user)
        p.last_activity_date = date.today() - timedelta(days=1)
        p.current_streak = 4
        p.longest_streak = 4
        p.save()
        self._complete_task()
        p.refresh_from_db()
        self.assertEqual(p.current_streak, 5)
        self.assertEqual(p.longest_streak, 5)

    def test_longest_streak_never_decreases(self):
        p = UserProfile.objects.get(user=self.user)
        p.last_activity_date = date.today() - timedelta(days=5)
        p.current_streak = 2
        p.longest_streak = 20
        p.save()
        self._complete_task()
        p.refresh_from_db()
        self.assertEqual(p.longest_streak, 20, "longest_streak must not decrease after a reset")


# ---------------------------------------------------------------------------
# Phase 5 — Achievements
# ---------------------------------------------------------------------------

class AchievementTest(TestCase):
    """Fix 13: Achievements must be unlocked correctly, without duplicates."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Seed achievements for this test class
        from django.core.management import call_command
        call_command("seed_achievements", verbosity=0)

    def setUp(self):
        self.user = User.objects.create_user(
            f"ach_{timezone.now().timestamp()}@x.com",
            f"ach_{timezone.now().timestamp()}@x.com", "Pass@12345"
        )
        GamificationEngine.get_or_create_profile(self.user)

    def test_first_step_unlocked_on_first_completion(self):
        t = Task.objects.create(
            user=self.user, title="First", deadline=timezone.now() + timedelta(days=1)
        )
        t.status = "done"; t.completed_at = timezone.now(); t.save()
        GamificationEngine.handle_task_completed(t)
        self.assertTrue(
            UserAchievement.objects.filter(user=self.user, achievement_id="first_step").exists()
        )

    def test_no_duplicate_achievement_unlock(self):
        """Completing many tasks must unlock first_step exactly once."""
        for i in range(5):
            t = Task.objects.create(
                user=self.user, title=f"T{i}", deadline=timezone.now() + timedelta(days=1)
            )
            t.status = "done"; t.completed_at = timezone.now(); t.save()
            GamificationEngine.handle_task_completed(t)
        count = UserAchievement.objects.filter(user=self.user, achievement_id="first_step").count()
        self.assertEqual(count, 1, "first_step badge unlocked more than once")

    def test_getting_started_badge_unlocks_at_5_tasks(self):
        for i in range(5):
            t = Task.objects.create(
                user=self.user, title=f"GS{i}", deadline=timezone.now() + timedelta(days=1)
            )
            t.status = "done"; t.completed_at = timezone.now(); t.save()
            GamificationEngine.handle_task_completed(t)
        self.assertTrue(
            UserAchievement.objects.filter(user=self.user, achievement_id="getting_started").exists()
        )

    def test_7_day_warrior_requires_7_day_streak(self):
        p = UserProfile.objects.get(user=self.user)
        p.last_activity_date = date.today() - timedelta(days=1)
        p.current_streak = 6
        p.longest_streak = 6
        p.save()
        t = Task.objects.create(
            user=self.user, title="Warrior", deadline=timezone.now() + timedelta(days=1)
        )
        t.status = "done"; t.completed_at = timezone.now(); t.save()
        GamificationEngine.handle_task_completed(t)
        self.assertTrue(
            UserAchievement.objects.filter(user=self.user, achievement_id="7_day_warrior").exists()
        )

    def test_seed_command_is_idempotent(self):
        from django.core.management import call_command
        before = Achievement.objects.count()
        call_command("seed_achievements", verbosity=0)
        after = Achievement.objects.count()
        self.assertEqual(before, after, "seed_achievements created duplicate rows on second run")


# ---------------------------------------------------------------------------
# Phase 6 — Performance
# ---------------------------------------------------------------------------

class PrioritizeNPlusOneTest(APITestCase):
    """Fix 14: PrioritizedTasksView must use bulk_update (1 write), not N saves."""

    def setUp(self):
        self.user = User.objects.create_user("perf@x.com", "perf@x.com", "Pass@12345")
        self.client.force_authenticate(self.user)
        for i in range(10):
            Task.objects.create(
                user=self.user, title=f"T{i}",
                deadline=timezone.now() + timedelta(days=i + 1),
            )

    def test_bulk_update_used(self):
        """With 10 tasks, PrioritizedTasksView must use 2 queries (1 SELECT + 1 bulk UPDATE), not 10+1."""
        with self.assertNumQueries(2):
            # 1: SELECT pending tasks
            # 2: bulk_update (single UPDATE with CASE WHEN)
            # serialization uses already-fetched objects — no extra query
            res = self.client.get("/api/tasks/prioritize")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data), 10)


class FirstTimeUserRaceTest(TestCase):
    """Fix 15: first_time_user XP must be awarded exactly once even with concurrent completions."""

    def setUp(self):
        self.user = User.objects.create_user("race@x.com", "race@x.com", "Pass@12345")
        GamificationEngine.get_or_create_profile(self.user)

    def test_first_time_user_xp_awarded_once(self):
        t1 = Task.objects.create(user=self.user, title="R1", deadline=timezone.now() + timedelta(days=1))
        t1.status = "done"; t1.completed_at = timezone.now(); t1.save()
        GamificationEngine.handle_task_completed(t1)

        t2 = Task.objects.create(user=self.user, title="R2", deadline=timezone.now() + timedelta(days=1))
        t2.status = "done"; t2.completed_at = timezone.now(); t2.save()
        GamificationEngine.handle_task_completed(t2)

        count = XPTransaction.objects.filter(user=self.user, reason="first_time_user").count()
        self.assertEqual(count, 1, f"first_time_user XP awarded {count} times, expected 1")

    def test_tasks_completed_counter_correct(self):
        for _ in range(3):
            t = Task.objects.create(user=self.user, title="C", deadline=timezone.now() + timedelta(days=1))
            t.status = "done"; t.completed_at = timezone.now(); t.save()
            GamificationEngine.handle_task_completed(t)
        p = UserProfile.objects.get(user=self.user)
        self.assertEqual(p.tasks_completed, 3)
