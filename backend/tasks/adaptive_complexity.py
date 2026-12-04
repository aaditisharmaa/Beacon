"""
Feature 19: Adaptive complexity learning — adjusts complexity estimates from user history
"""
from .models import ComplexityHistory, Task


def record_completion(task):
    """
    Called when a task is marked done. Records actual time taken vs stated complexity.
    """
    if task.status != "done" or not task.completed_at:
        return

    actual_hours = (task.completed_at - task.created_at).total_seconds() / 3600

    ComplexityHistory.objects.create(
        user=task.user,
        stated=task.complexity,
        actual_hours=actual_hours,
        snoozed=task.snooze_count,
    )


def suggest_adjusted_complexity(user, stated_complexity):
    """
    Returns adjusted complexity (1-5) based on user's past performance.
    If user consistently takes longer on complexity 3 tasks, bump it to 4.
    """
    history = ComplexityHistory.objects.filter(user=user, stated=stated_complexity).order_by("-recorded_at")[:10]

    if history.count() < 3:
        return stated_complexity  # not enough data

    avg_hours = sum(h.actual_hours for h in history) / history.count()
    avg_snooze = sum(h.snoozed for h in history) / history.count()

    # heuristic: if avg_hours > 24 or avg_snooze > 2, bump complexity up
    if avg_hours > 24 or avg_snooze > 2:
        return min(5, stated_complexity + 1)
    elif avg_hours < 4 and avg_snooze < 1:
        return max(1, stated_complexity - 1)

    return stated_complexity
