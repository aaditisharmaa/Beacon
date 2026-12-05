"""
Idempotent seed command for Achievement definitions.

Run:  python manage.py seed_achievements
Safe to run multiple times — uses update_or_create so existing records
are updated and no duplicates are created.

criteria_type values must match the _evaluate_achievement() switch in
gamification_engine.py:
  tasks_completed    — profile.tasks_completed >= criteria_value
  streak             — profile.current_streak  >= criteria_value
  longest_streak     — profile.longest_streak  >= criteria_value
  total_xp           — profile.total_xp        >= criteria_value
  started_on_time    — profile.tasks_started_on_time >= criteria_value
  total_focus_minutes — profile.total_focus_time    >= criteria_value
"""

from django.core.management.base import BaseCommand

from tasks.models import Achievement

ACHIEVEMENTS = [
    # ── First actions ──────────────────────────────────────────────────
    {
        "id":            "first_step",
        "name":          "First Step",
        "description":   "Completed your very first task.",
        "icon":          "🎯",
        "xp_reward":     0,          # first_time_user XP already awarded separately
        "criteria_type": "tasks_completed",
        "criteria_value": 1,
    },
    {
        "id":            "getting_started",
        "name":          "Getting Started",
        "description":   "Completed 5 tasks.",
        "icon":          "🚀",
        "xp_reward":     25,
        "criteria_type": "tasks_completed",
        "criteria_value": 5,
    },
    # ── Consistency milestones ─────────────────────────────────────────
    {
        "id":            "three_day_streak",
        "name":          "On a Roll",
        "description":   "Maintained a 3-day activity streak.",
        "icon":          "🔥",
        "xp_reward":     15,
        "criteria_type": "streak",
        "criteria_value": 3,
    },
    {
        "id":            "7_day_warrior",
        "name":          "7-Day Warrior",
        "description":   "Maintained a 7-day activity streak.",
        "icon":          "⚔️",
        "xp_reward":     30,
        "criteria_type": "streak",
        "criteria_value": 7,
    },
    {
        "id":            "14_day_streak",
        "name":          "Habit Builder",
        "description":   "Maintained a 14-day streak.",
        "icon":          "🏗️",
        "xp_reward":     50,
        "criteria_type": "streak",
        "criteria_value": 14,
    },
    {
        "id":            "30_day_streak",
        "name":          "Month Master",
        "description":   "Maintained a 30-day streak.",
        "icon":          "📅",
        "xp_reward":     100,
        "criteria_type": "streak",
        "criteria_value": 30,
    },
    {
        "id":            "bounce_back",
        "name":          "Bounce Back",
        "description":   "Returned to a 3-day streak after breaking one.",
        "icon":          "💪",
        "xp_reward":     20,
        "criteria_type": "streak",
        "criteria_value": 3,
    },
    # ── Task volume ────────────────────────────────────────────────────
    {
        "id":            "task_tacker_10",
        "name":          "Task Tackler",
        "description":   "Completed 10 tasks.",
        "icon":          "✅",
        "xp_reward":     30,
        "criteria_type": "tasks_completed",
        "criteria_value": 10,
    },
    {
        "id":            "task_tacker_25",
        "name":          "Quarter Century",
        "description":   "Completed 25 tasks.",
        "icon":          "🌟",
        "xp_reward":     50,
        "criteria_type": "tasks_completed",
        "criteria_value": 25,
    },
    {
        "id":            "task_tacker_50",
        "name":          "Half Century",
        "description":   "Completed 50 tasks.",
        "icon":          "🏆",
        "xp_reward":     75,
        "criteria_type": "tasks_completed",
        "criteria_value": 50,
    },
    # ── Focus time ─────────────────────────────────────────────────────
    {
        "id":            "focus_starter",
        "name":          "Focus Starter",
        "description":   "Logged 60 minutes of focused work.",
        "icon":          "⏱️",
        "xp_reward":     20,
        "criteria_type": "total_focus_minutes",
        "criteria_value": 60,
    },
    {
        "id":            "focus_master",
        "name":          "Focus Master",
        "description":   "Logged 5 hours of focused work.",
        "icon":          "🧘",
        "xp_reward":     60,
        "criteria_type": "total_focus_minutes",
        "criteria_value": 300,
    },
    # ── On-time starts ─────────────────────────────────────────────────
    {
        "id":            "quick_starter",
        "name":          "Quick Starter",
        "description":   "Started 5 tasks on time or early.",
        "icon":          "⚡",
        "xp_reward":     40,
        "criteria_type": "started_on_time",
        "criteria_value": 5,
    },
    # ── XP milestones ──────────────────────────────────────────────────
    {
        "id":            "xp_500",
        "name":          "XP Earner",
        "description":   "Earned 500 total XP.",
        "icon":          "⭐",
        "xp_reward":     0,
        "criteria_type": "total_xp",
        "criteria_value": 500,
    },
    {
        "id":            "xp_2500",
        "name":          "XP Hunter",
        "description":   "Earned 2500 total XP.",
        "icon":          "💫",
        "xp_reward":     0,
        "criteria_type": "total_xp",
        "criteria_value": 2500,
    },
]


class Command(BaseCommand):
    help = "Seed achievement definitions (idempotent — safe to run multiple times)"

    def handle(self, *args, **options):
        created = 0
        updated = 0

        for data in ACHIEVEMENTS:
            _, was_created = Achievement.objects.update_or_create(
                id=data["id"],
                defaults={k: v for k, v in data.items() if k != "id"},
            )
            if was_created:
                created += 1
            else:
                updated += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Achievements seeded: {created} created, {updated} updated. "
                f"Total: {Achievement.objects.count()}"
            )
        )
