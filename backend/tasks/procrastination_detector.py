"""
Procrastination Detection System
Tracks postponements, missed starts, abandoned sessions and identifies resistance patterns
"""

from django.utils import timezone
from datetime import timedelta
from .models import Task, FocusSession, Intervention


# Import at module level to avoid circular imports
def _get_gamification_engine():
    from .gamification_engine import GamificationEngine
    return GamificationEngine


class ProcrastinationDetector:
    """Detect procrastination patterns and behavioral resistance"""
    
    # Thresholds for detection
    POSTPONEMENT_THRESHOLD = 2  # 2+ postponements = potential resistance
    MISSED_START_THRESHOLD = 1  # 1+ missed start = check in
    ABANDONMENT_THRESHOLD = 2   # 2+ abandoned sessions = struggling
    
    @staticmethod
    def track_postponement(task):
        """
        Called when user postpones/snoozes a task
        Returns: (should_intervene: bool, reason: str)
        """
        task.postponement_count += 1
        task.save(update_fields=['postponement_count'])
        
        if task.postponement_count >= ProcrastinationDetector.POSTPONEMENT_THRESHOLD:
            return True, "repeated_postponement"
        
        return False, None
    
    @staticmethod
    def track_missed_start(task):
        """
        Called when user ignores a start prompt at preferred_start_time
        Returns: (should_intervene: bool, reason: str)
        """
        task.missed_start_count += 1
        task.save(update_fields=['missed_start_count'])
        
        if task.missed_start_count >= ProcrastinationDetector.MISSED_START_THRESHOLD:
            return True, "missed_start"
        
        return False, None
    
    @staticmethod
    def track_task_started(task):
        """
        Record the moment the user starts working on a task.

        Phase 2 fix: the original code saved actual_start_time BEFORE calling
        handle_task_started.  The engine's guard checked task.actual_start_time
        which was already set, so it returned early and XP was never awarded.

        Fix: award XP first (while actual_start_time is still None on the
        in-memory object), then persist the timestamp.
        """
        now = timezone.now()

        # Compute delay while actual_start_time is still None in memory
        initiation_delay_val = None
        if task.preferred_start_time:
            initiation_delay_val = int(
                (now - task.preferred_start_time).total_seconds() / 60
            )

        # Only award XP on the very first start (actual_start_time is None)
        if task.actual_start_time is None:
            GamificationEngine = _get_gamification_engine()
            GamificationEngine.handle_task_started(task, now=now)

        # Now persist — after XP has been awarded
        task.actual_start_time = now
        if initiation_delay_val is not None:
            task.initiation_delay = initiation_delay_val
        task.save(update_fields=["actual_start_time", "initiation_delay"])
    
    @staticmethod
    def track_session_abandoned(focus_session):
        """
        Called when user quits a focus session early
        Returns: (should_intervene: bool, reason: str)
        """
        focus_session.abandoned = True
        focus_session.ended_at = timezone.now()
        
        # Calculate actual duration
        duration = (focus_session.ended_at - focus_session.started_at).total_seconds() / 60
        focus_session.actual_duration = int(duration)
        focus_session.save()
        
        # Check how many sessions for this task were abandoned
        if focus_session.task:
            abandoned_count = FocusSession.objects.filter(
                task=focus_session.task,
                abandoned=True
            ).count()
            
            if abandoned_count >= ProcrastinationDetector.ABANDONMENT_THRESHOLD:
                return True, "session_abandonment"
        
        return False, None
    
    @staticmethod
    def should_show_resistance_prompt(task):
        """
        Determine if we should ask user why they're struggling
        Based on multiple signals
        """
        signals = []
        
        # Signal 1: Multiple postponements
        if task.postponement_count >= 2:
            signals.append("postponements")
        
        # Signal 2: Missed preferred start time
        if task.missed_start_count >= 1:
            signals.append("missed_start")
        
        # Signal 3: Multiple abandoned focus sessions
        abandoned_sessions = FocusSession.objects.filter(
            task=task,
            abandoned=True
        ).count()
        if abandoned_sessions >= 2:
            signals.append("abandoned_sessions")
        
        # Signal 4: Task is overdue but not started
        if task.deadline < timezone.now() and not task.actual_start_time:
            signals.append("overdue_not_started")
        
        # Signal 5: Long initiation delay (>24 hours after preferred start)
        if task.preferred_start_time and not task.actual_start_time:
            hours_delayed = (timezone.now() - task.preferred_start_time).total_seconds() / 3600
            if hours_delayed > 24:
                signals.append("long_delay")
        
        # Show prompt if we have 2+ signals
        return len(signals) >= 2, signals
    
    @staticmethod
    def get_procrastination_summary(user, days=7):
        """
        Get user's procrastination patterns over last N days
        Returns dict with statistics
        """
        since = timezone.now() - timedelta(days=days)
        
        user_tasks = Task.objects.filter(user=user, created_at__gte=since)
        
        total_tasks = user_tasks.count()
        postponed_tasks = user_tasks.filter(postponement_count__gte=1).count()
        missed_starts = user_tasks.filter(missed_start_count__gte=1).count()
        
        # Focus sessions
        total_sessions = FocusSession.objects.filter(user=user, started_at__gte=since).count()
        abandoned_sessions = FocusSession.objects.filter(
            user=user, 
            started_at__gte=since,
            abandoned=True
        ).count()
        
        # Average initiation delay (excluding null values)
        tasks_with_delay = user_tasks.exclude(initiation_delay__isnull=True)
        avg_delay = 0
        if tasks_with_delay.exists():
            delays = [t.initiation_delay for t in tasks_with_delay]
            avg_delay = sum(delays) / len(delays)
        
        # Most common resistance reasons
        resistance_reasons = user_tasks.exclude(resistance_reason="").values_list('resistance_reason', flat=True)
        reason_counts = {}
        for reason in resistance_reasons:
            reason_counts[reason] = reason_counts.get(reason, 0) + 1
        
        most_common_reason = max(reason_counts.items(), key=lambda x: x[1])[0] if reason_counts else None
        
        return {
            "total_tasks": total_tasks,
            "postponed_tasks": postponed_tasks,
            "postponement_rate": (postponed_tasks / total_tasks * 100) if total_tasks > 0 else 0,
            "missed_starts": missed_starts,
            "total_focus_sessions": total_sessions,
            "abandoned_sessions": abandoned_sessions,
            "abandonment_rate": (abandoned_sessions / total_sessions * 100) if total_sessions > 0 else 0,
            "avg_initiation_delay_minutes": round(avg_delay, 1),
            "most_common_resistance": most_common_reason,
            "resistance_reason_counts": reason_counts,
        }
    
    @staticmethod
    def detect_task_patterns(task):
        """
        Analyze a specific task for patterns
        Returns insights about why user might be avoiding it
        """
        insights = []
        
        # Pattern 1: High difficulty + confusion
        if task.difficulty >= 4 and task.resistance_reason == "confusion":
            insights.append("Task is marked as hard and you're unsure what to do. Breaking it down might help.")
        
        # Pattern 2: Overwhelming large task
        if task.estimated_duration and task.estimated_duration > 120:  # 2+ hours
            insights.append("This is a large task. Consider working on it in smaller chunks.")
        
        # Pattern 3: Fear + perfectionism
        if task.resistance_reason == "fear" and task.postponement_count >= 3:
            insights.append("You've postponed this multiple times due to fear. Remember: progress > perfection.")
        
        # Pattern 4: Low energy tasks stacking up
        if task.resistance_reason == "energy":
            low_energy_tasks = Task.objects.filter(
                user=task.user,
                resistance_reason="energy",
                status="pending"
            ).count()
            if low_energy_tasks >= 3:
                insights.append("Multiple tasks are affected by low energy. Consider rest or exercise.")
        
        # Pattern 5: Distraction during specific category
        if task.resistance_reason == "distraction":
            category_distraction = Task.objects.filter(
                user=task.user,
                category=task.category,
                resistance_reason="distraction"
            ).count()
            if category_distraction >= 2:
                insights.append(f"{task.category.title()} tasks often get distracted. Try a different environment.")
        
        return insights
