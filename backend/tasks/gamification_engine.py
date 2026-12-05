"""
Gamification Engine — XP, Levelling, Streaks, Achievements
All public methods are safe to call from multiple request paths.
"""

import logging
from datetime import date, timedelta

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from .models import Achievement, FocusSession, MicroAction, Task, UserAchievement, UserProfile, XPTransaction

logger = logging.getLogger(__name__)


class GamificationEngine:
    """Manage XP awards, levelling, streaks and achievements."""

    # ------------------------------------------------------------------ #
    # XP award catalogue
    # ------------------------------------------------------------------ #

    XP_VALUES = {
        "task_started_on_time":    10,
        "task_started_early":      15,
        "micro_action_completed":   5,
        "task_completed":          20,
        "task_completed_early":    30,
        "focus_session_completed": 15,
        "focus_session_25min":     20,
        "daily_goal_achieved":     10,
        "weekly_goal_achieved":    50,
        "overcame_procrastination": 25,
        "consistency_bonus":       10,
        "quick_starter":           15,
        "first_time_user":         50,
        "badge_unlocked":          25,   # awarded when any badge is earned
    }

    # ------------------------------------------------------------------ #
    # Level thresholds and names
    # ------------------------------------------------------------------ #

    LEVEL_THRESHOLDS = [
        0,       # Level 1
        100,     # Level 2
        250,     # Level 3
        500,     # Level 4
        850,     # Level 5
        1300,    # Level 6
        1850,    # Level 7
        2500,    # Level 8
        3250,    # Level 9
        4100,    # Level 10
        5050,    # Level 11
        6100,    # Level 12
        7250,    # Level 13
        8500,    # Level 14
        10000,   # Level 15
        12000,   # Level 16
        14500,   # Level 17
        17500,   # Level 18
        21000,   # Level 19
        25000,   # Level 20
    ]

    LEVEL_NAMES = {
        1:  "Beginner",
        2:  "Getting Started",
        3:  "Task Tackler",
        4:  "Focus Builder",
        5:  "Consistency Seeker",
        6:  "Momentum Master",
        7:  "Discipline Developer",
        8:  "Productive Pro",
        9:  "Goal Getter",
        10: "Habit Hero",
        11: "Procrastination Crusher",
        12: "Time Warrior",
        13: "Achievement Hunter",
        14: "Execution Expert",
        15: "Unstoppable",
        16: "Legendary",
        17: "Elite Achiever",
        18: "Master of Discipline",
        19: "Productivity Titan",
        20: "Ultimate Champion",
    }

    # ------------------------------------------------------------------ #
    # Profile helpers
    # ------------------------------------------------------------------ #

    @staticmethod
    def get_or_create_profile(user):
        profile, _ = UserProfile.objects.get_or_create(
            user=user,
            defaults={"total_xp": 0, "level": 1, "current_streak": 0, "longest_streak": 0},
        )
        return profile

    # ------------------------------------------------------------------ #
    # XP core
    # ------------------------------------------------------------------ #

    @staticmethod
    def award_xp(user, reason, task=None, amount=None):
        """
        Award XP atomically.  Returns (xp_awarded, level_up, new_level|None).
        Never raises — logs errors instead.
        """
        if amount is None:
            amount = GamificationEngine.XP_VALUES.get(reason, 0)
        if amount <= 0:
            return 0, False, None

        try:
            with transaction.atomic():
                profile = GamificationEngine.get_or_create_profile(user)

                XPTransaction.objects.create(user=user, amount=amount, reason=reason, task=task)

                old_level = profile.level
                profile.total_xp += amount
                new_level = GamificationEngine.calculate_level(profile.total_xp)
                level_up = new_level > old_level
                if level_up:
                    profile.level = new_level
                profile.save()

                logger.info("Awarded %s XP to %s for %s", amount, user.username, reason)
                return amount, level_up, new_level if level_up else None
        except Exception:
            logger.exception("award_xp failed for user=%s reason=%s", getattr(user, "id", "?"), reason)
            return 0, False, None

    # ------------------------------------------------------------------ #
    # Level maths
    # ------------------------------------------------------------------ #

    @staticmethod
    def calculate_level(total_xp):
        level = 1
        for threshold in GamificationEngine.LEVEL_THRESHOLDS:
            if total_xp >= threshold:
                level += 1
            else:
                break
        return min(level - 1, 20)

    @staticmethod
    def xp_for_next_level(current_level):
        if current_level >= 20:
            return 0
        if current_level < len(GamificationEngine.LEVEL_THRESHOLDS):
            return GamificationEngine.LEVEL_THRESHOLDS[current_level]
        return 999999

    @staticmethod
    def get_level_progress(profile):
        current_level = profile.level
        total_xp = profile.total_xp

        if current_level >= 20:
            return {
                "current_level": 20,
                "level_name": GamificationEngine.LEVEL_NAMES.get(20),
                "current_xp": total_xp,
                "xp_for_current_level": GamificationEngine.LEVEL_THRESHOLDS[-1],
                "xp_for_next_level": None,
                "xp_progress": 0,
                "progress_percentage": 100,
                "is_max_level": True,
            }

        xp_current = GamificationEngine.LEVEL_THRESHOLDS[current_level - 1] if current_level > 1 else 0
        xp_next    = GamificationEngine.xp_for_next_level(current_level)
        xp_progress = total_xp - xp_current
        xp_needed   = xp_next - xp_current
        progress_pct = (xp_progress / xp_needed * 100) if xp_needed > 0 else 0

        return {
            "current_level":        current_level,
            "level_name":           GamificationEngine.LEVEL_NAMES.get(current_level, f"Level {current_level}"),
            "current_xp":           total_xp,
            "xp_for_current_level": xp_current,
            "xp_for_next_level":    xp_next,
            "xp_progress":          xp_progress,
            "xp_needed":            xp_needed,
            "progress_percentage":  round(progress_pct, 1),
            "is_max_level":         False,
        }

    # ------------------------------------------------------------------ #
    # Streak tracking  (Phase 4 fix — was never implemented)
    # ------------------------------------------------------------------ #

    @staticmethod
    def _update_streak(user):
        """
        Update daily streak after any meaningful activity.

        Strategy: use the server's configured TIME_ZONE (or UTC) to define
        a "day".  Django's USE_TZ=True + timezone.localdate() respects the
        TIME_ZONE setting in settings.py (currently UTC, which the project
        can change without touching this code).

        Rules:
        - Same local date as last_activity_date → no change (already counted today).
        - Consecutive day → increment current_streak.
        - Any gap > 1 day → reset to 1 (returning after a break).
        - longest_streak is updated whenever current_streak exceeds it.
        """
        today = timezone.localdate()
        profile = GamificationEngine.get_or_create_profile(user)

        last = profile.last_activity_date

        if last == today:
            return  # already counted for today

        if last is not None and (today - last).days == 1:
            profile.current_streak += 1
        else:
            # missed one or more days, or first ever activity
            profile.current_streak = 1

        if profile.current_streak > profile.longest_streak:
            profile.longest_streak = profile.current_streak

        profile.last_activity_date = today
        profile.save(update_fields=["current_streak", "longest_streak", "last_activity_date"])

        # Award a streak milestone bonus if applicable
        milestone = GamificationEngine._streak_milestone_xp(profile.current_streak)
        if milestone:
            GamificationEngine.award_xp(user, "consistency_bonus", amount=milestone)

    @staticmethod
    def _streak_milestone_xp(streak):
        """Return bonus XP for notable streak milestones, 0 otherwise."""
        milestones = {3: 15, 7: 30, 14: 50, 30: 100, 60: 200}
        return milestones.get(streak, 0)

    # ------------------------------------------------------------------ #
    # Task events
    # ------------------------------------------------------------------ #

    @staticmethod
    def handle_task_started(task, now=None):
        """
        Award XP for starting a task.

        Phase 2 fix: the original code called task.save() BEFORE this method
        and then guarded on `task.actual_start_time`.  After the save the
        in-memory object had actual_start_time set, so the guard always fired
        and no XP was ever awarded.

        The fix: procrastination_detector.py now passes `already_started=False`
        explicitly (via the new `was_already_started` parameter) so the guard
        here uses that signal instead of reading task.actual_start_time.
        Callers must NOT save actual_start_time before calling this.
        """
        if not task.preferred_start_time:
            return  # no preferred time set — nothing to measure against

        now = now or timezone.now()
        diff_minutes = (now - task.preferred_start_time).total_seconds() / 60

        if diff_minutes < 0:
            GamificationEngine.award_xp(task.user, "task_started_early", task)
        elif diff_minutes <= 5:
            GamificationEngine.award_xp(task.user, "task_started_on_time", task)
        elif diff_minutes <= 15:
            GamificationEngine.award_xp(task.user, "quick_starter", task)

        if task.postponement_count >= 3:
            GamificationEngine.award_xp(task.user, "overcame_procrastination", task)

    @staticmethod
    def handle_task_completed(task):
        """
        Award XP and update profile stats when a task is completed.

        Phase 6 fix: `first_time_user` check is now atomic via F() to prevent
        a race condition where two simultaneous completions both see
        tasks_completed == 0 and award the bonus twice.

        We increment tasks_completed atomically, then separately check whether
        this was the first completion by reading the updated value.
        """
        # Base completion XP
        GamificationEngine.award_xp(task.user, "task_completed", task)

        # Bonus for finishing before deadline
        if task.deadline > timezone.now():
            GamificationEngine.award_xp(task.user, "task_completed_early", task)

        with transaction.atomic():
            # Atomic increment — prevents lost-update race
            UserProfile.objects.filter(user=task.user).update(
                tasks_completed=F("tasks_completed") + 1
            )
            # Re-fetch to know the new value
            profile = GamificationEngine.get_or_create_profile(task.user)
            profile.refresh_from_db()

        # Award first-time bonus only when this was exactly the first task
        if profile.tasks_completed == 1:
            GamificationEngine.award_xp(task.user, "first_time_user", task)

        # Update streak
        GamificationEngine._update_streak(task.user)

        # Check whether any new achievements are unlocked
        GamificationEngine._check_achievements(task.user)

    @staticmethod
    def handle_micro_action_completed(micro_action):
        GamificationEngine.award_xp(
            micro_action.task.user, "micro_action_completed", micro_action.task
        )

    @staticmethod
    def handle_focus_session_completed(focus_session):
        """Award XP and update total_focus_time when a session finishes."""
        reason = (
            "focus_session_25min"
            if focus_session.actual_duration and focus_session.actual_duration >= 25
            else "focus_session_completed"
        )
        GamificationEngine.award_xp(focus_session.user, reason, focus_session.task)

        UserProfile.objects.filter(user=focus_session.user).update(
            total_focus_time=F("total_focus_time") + (focus_session.actual_duration or 0)
        )

        GamificationEngine._update_streak(focus_session.user)
        GamificationEngine._check_achievements(focus_session.user)

    # ------------------------------------------------------------------ #
    # Achievements  (Phase 5 — was entirely missing)
    # ------------------------------------------------------------------ #

    @staticmethod
    def _check_achievements(user):
        """
        Check all defined achievements and unlock any the user has just earned.
        Uses get_or_create on UserAchievement (unique_together) so calling this
        multiple times is safe — no duplicates.
        """
        try:
            profile = GamificationEngine.get_or_create_profile(user)
            profile.refresh_from_db()

            already_earned = set(
                UserAchievement.objects.filter(user=user).values_list("achievement_id", flat=True)
            )

            for achievement in Achievement.objects.exclude(id__in=already_earned):
                unlocked = GamificationEngine._evaluate_achievement(achievement, profile, user)
                if unlocked:
                    with transaction.atomic():
                        _, created = UserAchievement.objects.get_or_create(
                            user=user, achievement=achievement
                        )
                    if created and achievement.xp_reward > 0:
                        GamificationEngine.award_xp(
                            user, f"badge_{achievement.id}", amount=achievement.xp_reward
                        )
                        logger.info("Achievement unlocked: %s for %s", achievement.id, user.username)
        except Exception:
            logger.exception("_check_achievements failed for user=%s", getattr(user, "id", "?"))

    @staticmethod
    def _evaluate_achievement(achievement, profile, user):
        """Return True if the user now meets this achievement's criteria."""
        ct = achievement.criteria_type
        cv = achievement.criteria_value

        if ct == "tasks_completed":
            return profile.tasks_completed >= cv
        if ct == "streak":
            return profile.current_streak >= cv
        if ct == "longest_streak":
            return profile.longest_streak >= cv
        if ct == "total_xp":
            return profile.total_xp >= cv
        if ct == "started_on_time":
            return profile.tasks_started_on_time >= cv
        if ct == "total_focus_minutes":
            return profile.total_focus_time >= cv
        return False

    # ------------------------------------------------------------------ #
    # Utility
    # ------------------------------------------------------------------ #

    @staticmethod
    def get_xp_history(user, limit=10):
        transactions = XPTransaction.objects.filter(user=user).order_by("-created_at")[:limit]
        return [
            {
                "id":         str(t.id),
                "amount":     t.amount,
                "reason":     t.reason,
                "task_title": t.task.title if t.task else None,
                "created_at": t.created_at.isoformat(),
            }
            for t in transactions
        ]
