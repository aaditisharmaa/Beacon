import logging

from django.core.cache import cache
from django.db import transaction
from django.db.models import F, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .adaptive_complexity import record_completion, suggest_adjusted_complexity
from .buffer import calculate_internal_deadline
from .gamification_engine import GamificationEngine
from .github_sync import sync_github_for_task
from .llm import extract_task, generate_roadmap, generate_study_plan
from .intervention_engine import InterventionEngine
from .micro_action_generator import MicroActionGenerator
from .models import FocusSession, Roadmap, Task, WeeklyReview, TodoItem, MicroAction, UserProfile
from .nudge import TONES, generate_nudge, time_bucket
from .planning import choose_plan_type
from .priority import calculate_priority
from .procrastination_detector import ProcrastinationDetector
from .serializers import RoadmapSerializer, TaskSerializer, WeeklyReviewSerializer, TodoItemSerializer, MicroActionSerializer
from .smart_deadline import suggest_deadline
from .voice_intent import parse_voice_intent
from .weekly_review import generate_weekly_review

logger = logging.getLogger(__name__)


class TaskListCreateView(generics.ListCreateAPIView):
    serializer_class = TaskSerializer

    def get_queryset(self):
        qs = Task.objects.filter(Q(user=self.request.user) | Q(shared_with=self.request.user)).distinct()
        # Feature 1: filter by tag
        tag = self.request.query_params.get("tag")
        if tag:
            qs = qs.filter(tags__contains=[tag])
        return qs

    def perform_create(self, serializer):
        data = serializer.validated_data
        complexity = data.get("complexity", 3)

        # Feature 19: adaptive complexity adjustment
        adjusted = suggest_adjusted_complexity(self.request.user, complexity)

        score, reason = calculate_priority(
            data["deadline"], adjusted, 0
        )
        serializer.save(
            user=self.request.user,
            complexity=adjusted,
            priority_score=score,
            priority_reason=reason,
            internal_deadline=calculate_internal_deadline(
                data["deadline"], adjusted
            ),
        )


class PrioritizedTasksView(APIView):
    def get(self, request):
        tasks = list(Task.objects.filter(user=request.user, status="pending"))
        # Phase 6 fix: was N individual save() calls; use bulk_update instead
        for task in tasks:
            score, reason = calculate_priority(
                task.deadline, task.complexity, task.snooze_count
            )
            task.priority_score = score
            task.priority_reason = reason
        Task.objects.bulk_update(tasks, ["priority_score", "priority_reason"])
        tasks.sort(key=lambda t: t.priority_score, reverse=True)
        return Response(TaskSerializer(tasks, many=True).data)


class CaptureView(APIView):
    def post(self, request):
        text = (request.data.get("text") or "").strip()
        if not text:
            return Response(
                {"error": "text is required"}, status=status.HTTP_400_BAD_REQUEST
            )
        if len(text) > 5000:
            return Response(
                {"error": "text is too long"}, status=status.HTTP_400_BAD_REQUEST
            )
        try:
            result = extract_task(text)
        except Exception:
            logger.exception("Capture failed")
            return Response(
                {"error": "AI extraction failed, please enter the task manually"},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        return Response(result)


class SnoozeTaskView(APIView):
    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        if task.status != "pending":
            return Response(
                {"error": "Only pending tasks can be snoozed"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        task.snooze_count += 1
        score, reason = calculate_priority(
            task.deadline, task.complexity, task.snooze_count
        )
        task.priority_score = score
        task.priority_reason = reason
        task.save()
        return Response(TaskSerializer(task).data)


class CompleteTaskView(APIView):
    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        if task.status == "done":
            return Response(
                {"error": "Task is already completed"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        task.status = "done"
        task.completed_at = timezone.now()
        task.save()

        # Award XP for task completion
        GamificationEngine.handle_task_completed(task)

        # Feature 19: record completion for adaptive learning
        record_completion(task)

        # Feature 9: recurring — auto-create next instance
        if task.repeat != "none":
            from datetime import timedelta
            delta_map = {"daily": 1, "weekly": 7, "monthly": 30}
            days = delta_map.get(task.repeat, 0)
            if days:
                next_deadline = task.deadline + timedelta(days=days)
                Task.objects.create(
                    user=task.user,
                    title=task.title,
                    deadline=next_deadline,
                    complexity=task.complexity,
                    tags=task.tags,
                    repeat=task.repeat,
                    notes=task.notes,
                    github_repo=task.github_repo,
                    priority_score=0,
                    internal_deadline=calculate_internal_deadline(next_deadline, task.complexity),
                )

        return Response(TaskSerializer(task).data)


class RoadmapView(APIView):
    def get(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        roadmap = (
            task.roadmaps.filter(is_active=True).order_by("-created_at").first()
        )
        if not roadmap:
            return Response(
                {"error": "No roadmap yet"}, status=status.HTTP_404_NOT_FOUND
            )
        return Response(RoadmapSerializer(roadmap).data)

    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        if task.status != "pending":
            return Response(
                {"error": "Only pending tasks can have a roadmap"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        hours_left = (task.deadline - timezone.now()).total_seconds() / 3600
        plan_type = choose_plan_type(hours_left)
        current = (
            task.roadmaps.filter(is_active=True).order_by("-created_at").first()
        )

        # plan sahi type ka pehle se hai toh dobara AI ko mat bulao
        if current and current.plan_type == plan_type:
            return Response({**RoadmapSerializer(current).data, "replaced": False})

        try:
            result = generate_roadmap(
                task.title, plan_type, hours_left, task.complexity
            )
        except Exception:
            logger.exception("Roadmap generation failed")
            return Response(
                {"error": "Could not generate a roadmap, please try again"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        with transaction.atomic():
            replaced = current is not None
            task.roadmaps.filter(is_active=True).update(is_active=False)
            roadmap = Roadmap.objects.create(task=task, plan_type=plan_type, **result)

        return Response(
            {**RoadmapSerializer(roadmap).data, "replaced": replaced},
            status=status.HTTP_201_CREATED,
        )


# Phase 2 fix: NudgeView is canonical in nudge.py; this duplicate is removed.
# urls.py imports from nudge.py, so this dead class can be safely deleted.


# ========== NEW ENDPOINTS ==========

# Feature 13: Smart deadline suggestion
class SuggestDeadlineView(APIView):
    def post(self, request):
        title = (request.data.get("title") or "").strip()
        complexity = int(request.data.get("complexity", 3))
        if not title:
            return Response({"error": "title required"}, status=status.HTTP_400_BAD_REQUEST)

        pending_count = Task.objects.filter(user=request.user, status="pending").count()

        try:
            result = suggest_deadline(title, complexity, pending_count)
        except Exception:
            logger.exception("Deadline suggestion failed")
            return Response(
                {"error": "Could not suggest a deadline"},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        return Response(result)


# Feature 14: Weekly review
class WeeklyReviewView(APIView):
    def get(self, request):
        """Returns all past reviews"""
        reviews = WeeklyReview.objects.filter(user=request.user).order_by("-week_start")
        return Response(WeeklyReviewSerializer(reviews, many=True).data)

    def post(self, request):
        """Generates a new review for this week"""
        try:
            review = generate_weekly_review(request.user)
        except Exception:
            logger.exception("Weekly review generation failed")
            return Response(
                {"error": "Could not generate review"},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        return Response(WeeklyReviewSerializer(review).data, status=status.HTTP_201_CREATED)


# Feature 16: Share task with another user
class ShareTaskView(APIView):
    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        email = (request.data.get("email") or "").strip()
        if not email:
            return Response({"error": "email required"}, status=status.HTTP_400_BAD_REQUEST)

        from django.contrib.auth import get_user_model
        User = get_user_model()
        try:
            other_user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

        if other_user == request.user:
            return Response({"error": "Cannot share with yourself"}, status=status.HTTP_400_BAD_REQUEST)

        task.shared_with.add(other_user)
        return Response({"message": f"Task shared with {email}"})


# Feature 17: Voice intent parsing
class VoiceIntentView(APIView):
    def post(self, request):
        text = (request.data.get("text") or "").strip()
        if not text:
            return Response({"error": "text required"}, status=status.HTTP_400_BAD_REQUEST)

        result = parse_voice_intent(text)
        return Response(result)


# Feature 18: Sync GitHub commits for a task
class GitHubSyncView(APIView):
    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        updated = sync_github_for_task(task)
        if updated:
            return Response(TaskSerializer(task).data)
        else:
            return Response({"message": "No new commits or repo not set"})


# ========== TODO LIST ENDPOINTS ==========

class TodoListView(APIView):
    """Get all todos for a task"""
    def get(self, request, pk):
        task = get_object_or_404(Task, pk=pk)
        # Allow access if owner or shared with user
        if task.user != request.user and not task.shared_with.filter(id=request.user.id).exists():
            return Response({"error": "Access denied"}, status=status.HTTP_403_FORBIDDEN)
        
        todos = task.todos.all()
        return Response(TodoItemSerializer(todos, many=True).data)


class TodoCreateView(APIView):
    """Create a new todo item for a task"""
    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        text = (request.data.get("text") or "").strip()
        if not text:
            return Response({"error": "text required"}, status=status.HTTP_400_BAD_REQUEST)
        
        order = request.data.get("order", 0)
        todo = TodoItem.objects.create(task=task, text=text, order=order)
        return Response(TodoItemSerializer(todo).data, status=status.HTTP_201_CREATED)


class TodoUpdateView(APIView):
    """Update a todo item (toggle done, change text, reorder)"""
    def patch(self, request, pk, todo_id):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        todo = get_object_or_404(TodoItem, pk=todo_id, task=task)
        
        if "is_done" in request.data:
            todo.is_done = request.data["is_done"]
            if todo.is_done and not todo.completed_at:
                todo.completed_at = timezone.now()
            elif not todo.is_done:
                todo.completed_at = None
        
        if "text" in request.data:
            todo.text = request.data["text"].strip()
        
        if "order" in request.data:
            todo.order = request.data["order"]
        
        todo.save()
        return Response(TodoItemSerializer(todo).data)


class TodoDeleteView(APIView):
    """Delete a todo item"""
    def delete(self, request, pk, todo_id):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        todo = get_object_or_404(TodoItem, pk=todo_id, task=task)
        todo.delete()
        return Response({"message": "Todo deleted"}, status=status.HTTP_204_NO_CONTENT)


# ========== PROCRASTINATION DETECTION ENDPOINTS ==========

class TrackPostponementView(APIView):
    """Track when user postpones/snoozes a task"""
    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        
        should_intervene, reason = ProcrastinationDetector.track_postponement(task)
        
        return Response({
            "postponement_count": task.postponement_count,
            "should_intervene": should_intervene,
            "intervention_reason": reason,
        })


class TrackMissedStartView(APIView):
    """Track when user misses preferred start time"""
    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        
        should_intervene, reason = ProcrastinationDetector.track_missed_start(task)
        
        return Response({
            "missed_start_count": task.missed_start_count,
            "should_intervene": should_intervene,
            "intervention_reason": reason,
        })


class TrackTaskStartedView(APIView):
    """Track when user actually starts working on a task"""
    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        
        ProcrastinationDetector.track_task_started(task)
        
        return Response({
            "actual_start_time": task.actual_start_time,
            "initiation_delay": task.initiation_delay,
        })


class CheckResistanceView(APIView):
    """Check if we should show resistance diagnosis prompt"""
    def get(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        
        should_show, signals = ProcrastinationDetector.should_show_resistance_prompt(task)
        insights = ProcrastinationDetector.detect_task_patterns(task)
        
        return Response({
            "should_show_prompt": should_show,
            "signals": signals,
            "insights": insights,
            "current_postponements": task.postponement_count,
            "current_missed_starts": task.missed_start_count,
        })


class ProcrastinationSummaryView(APIView):
    """Get user's procrastination patterns"""
    def get(self, request):
        days = int(request.query_params.get("days", 7))
        summary = ProcrastinationDetector.get_procrastination_summary(request.user, days)
        
        return Response(summary)



# ========== RESISTANCE DIAGNOSIS & INTERVENTION ENDPOINTS ==========

class GetResistanceReasonsView(APIView):
    """Get list of all resistance reasons with descriptions"""
    def get(self, request):
        return Response({
            "reasons": InterventionEngine.RESISTANCE_REASONS
        })


class ApplyInterventionView(APIView):
    """Apply an intervention after user selects a resistance reason"""
    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        
        resistance_reason = request.data.get("resistance_reason")
        if not resistance_reason or resistance_reason not in InterventionEngine.RESISTANCE_REASONS:
            return Response(
                {"error": "Valid resistance_reason is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        result = InterventionEngine.apply_intervention(task, resistance_reason)
        
        return Response(result)


class InterventionFeedbackView(APIView):
    """Record feedback on whether intervention was helpful"""
    def post(self, request, intervention_id):
        was_helpful = request.data.get("was_helpful", None)
        user_started = request.data.get("user_started", False)
        
        if was_helpful is None:
            return Response(
                {"error": "was_helpful is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        success = InterventionEngine.record_intervention_feedback(
            intervention_id,
            was_helpful,
            user_started
        )
        
        if not success:
            return Response(
                {"error": "Intervention not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        return Response({"success": True})


class InterventionEffectivenessView(APIView):
    """Get effectiveness statistics for interventions"""
    def get(self, request):
        resistance_reason = request.query_params.get("resistance_reason")
        
        effectiveness = InterventionEngine.get_intervention_effectiveness(
            request.user,
            resistance_reason
        )
        
        if effectiveness is None:
            return Response({
                "message": "No intervention data yet"
            })
        
        return Response(effectiveness)



# ========== MICRO-ACTIONS SYSTEM ENDPOINTS ==========

class GenerateMicroActionsView(APIView):
    """Generate AI-powered micro-actions for a task"""
    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        
        # Check if micro-actions already exist
        existing = MicroAction.objects.filter(task=task)
        if existing.exists():
            return Response({
                "message": "Micro-actions already exist",
                "micro_actions": MicroActionSerializer(existing, many=True).data,
            })
        
        # Generate new micro-actions
        result = MicroActionGenerator.generate_with_ai(task)
        
        # Save to database
        created_actions = []
        for i, action_text in enumerate(result["micro_actions"]):
            micro_action = MicroAction.objects.create(
                task=task,
                text=action_text,
                order=i,
            )
            created_actions.append(micro_action)
        
        return Response({
            "micro_actions": MicroActionSerializer(created_actions, many=True).data,
            "tiny_commitment": result.get("tiny_commitment", ""),
            "generated_by": result.get("generated_by", "ai"),
        })


class GetMicroActionsView(APIView):
    """Get existing micro-actions for a task"""
    def get(self, request, pk):
        task = get_object_or_404(Task, pk=pk)
        # Allow if owner or shared
        if task.user != request.user and not task.shared_with.filter(id=request.user.id).exists():
            return Response({"error": "Access denied"}, status=status.HTTP_403_FORBIDDEN)
        
        micro_actions = MicroAction.objects.filter(task=task)
        
        return Response({
            "micro_actions": MicroActionSerializer(micro_actions, many=True).data,
            "has_actions": micro_actions.exists(),
        })


class CompleteMicroActionView(APIView):
    """Mark a micro-action as completed"""
    def post(self, request, pk, action_id):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        micro_action = get_object_or_404(MicroAction, pk=action_id, task=task)
        
        micro_action.completed = True
        micro_action.completed_at = timezone.now()
        micro_action.save()
        
        # Award XP for micro-action completion
        GamificationEngine.handle_micro_action_completed(micro_action)
        
        # Check if all micro-actions are completed
        total = MicroAction.objects.filter(task=task).count()
        completed = MicroAction.objects.filter(task=task, completed=True).count()
        
        return Response({
            "micro_action": MicroActionSerializer(micro_action).data,
            "progress": {
                "completed": completed,
                "total": total,
                "all_done": completed == total,
            },
        })


class Get2MinuteActionView(APIView):
    """Get a 2-minute commitment action for a task"""
    def get(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        
        tiny_action = MicroActionGenerator.create_2_minute_action(task)
        first_steps = MicroActionGenerator.suggest_first_step(task)
        
        return Response({
            "tiny_action": tiny_action,
            "first_steps": first_steps,
            "task": {
                "id": str(task.id),
                "title": task.title,
                "category": task.category,
            },
        })


class RegenerateMicroActionsView(APIView):
    """Delete and regenerate micro-actions"""
    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        
        # Delete existing
        MicroAction.objects.filter(task=task).delete()
        
        # Generate new
        result = MicroActionGenerator.generate_with_ai(task)
        
        # Save to database
        created_actions = []
        for i, action_text in enumerate(result["micro_actions"]):
            micro_action = MicroAction.objects.create(
                task=task,
                text=action_text,
                order=i,
            )
            created_actions.append(micro_action)
        
        return Response({
            "micro_actions": MicroActionSerializer(created_actions, many=True).data,
            "tiny_commitment": result.get("tiny_commitment", ""),
        })



# ========== GAMIFICATION / XP / LEVELING ENDPOINTS ==========

class GetUserProfileView(APIView):
    """Get user's gamification profile with XP, level, stats and achievements."""
    def get(self, request):
        from .models import UserAchievement
        profile = GamificationEngine.get_or_create_profile(request.user)
        level_progress = GamificationEngine.get_level_progress(profile)

        earned = UserAchievement.objects.filter(
            user=request.user
        ).select_related("achievement").order_by("-earned_at")

        achievements_data = [
            {
                "id":          ua.achievement.id,
                "name":        ua.achievement.name,
                "description": ua.achievement.description,
                "icon":        ua.achievement.icon,
                "xp_reward":   ua.achievement.xp_reward,
                "earned_at":   ua.earned_at.isoformat(),
            }
            for ua in earned
        ]

        return Response({
            "user": {
                "username": request.user.username,
                "email":    request.user.email,
            },
            "total_xp":             profile.total_xp,
            "level":                profile.level,
            "level_name":           level_progress["level_name"],
            "level_progress":       level_progress,
            "current_streak":       profile.current_streak,
            "longest_streak":       profile.longest_streak,
            "tasks_completed":      profile.tasks_completed,
            "total_focus_time":     profile.total_focus_time,
            "tasks_started_on_time": profile.tasks_started_on_time,
            "consistency_score":    profile.consistency_score,
            "last_activity_date":   profile.last_activity_date.isoformat() if profile.last_activity_date else None,
            "achievements":         achievements_data,
            "achievements_count":   len(achievements_data),
        })


class GetXPHistoryView(APIView):
    """Get recent XP transactions"""
    def get(self, request):
        limit = int(request.query_params.get("limit", 20))
        history = GamificationEngine.get_xp_history(request.user, limit)
        
        return Response({
            "transactions": history,
            "count": len(history),
        })


class AwardManualXPView(APIView):
    """Award XP manually — admin-only endpoint for testing and special events.
    Phase 1 fix: was accessible to any authenticated user (security vulnerability).
    """
    permission_classes = [IsAdminUser]

    def post(self, request):
        # Phase 1 fix: validate type safely; int() on a non-numeric raises ValueError
        try:
            amount = int(request.data.get("amount", 0))
        except (TypeError, ValueError):
            return Response(
                {"error": "amount must be a valid integer"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        reason = str(request.data.get("reason", "manual_award"))[:100]

        if amount <= 0:
            return Response(
                {"error": "amount must be a positive integer"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        xp_awarded, level_up, new_level = GamificationEngine.award_xp(
            request.user,
            reason,
            amount=amount,
        )

        profile = GamificationEngine.get_or_create_profile(request.user)

        return Response({
            "xp_awarded": xp_awarded,
            "total_xp": profile.total_xp,
            "level_up": level_up,
            "new_level": new_level,
            "current_level": profile.level,
        })


class GetLevelInfoView(APIView):
    """Get information about levels and XP requirements"""
    def get(self, request):
        return Response({
            "xp_values": GamificationEngine.XP_VALUES,
            "level_thresholds": GamificationEngine.LEVEL_THRESHOLDS,
            "level_names": GamificationEngine.LEVEL_NAMES,
        })


# ========== COMPLETED TASKS (Phase 2 fix — endpoint was missing) ==========

class CompletedTasksView(APIView):
    """
    GET /api/tasks/completed
    Returns all done tasks for the current user, newest first.
    Previously this route did not exist; TaskList.jsx called it via
    getCompleted() and silently swallowed the 404, leaving sidebar stats at 0.
    """
    def get(self, request):
        tasks = Task.objects.filter(
            user=request.user, status="done"
        ).order_by("-completed_at")
        return Response(TaskSerializer(tasks, many=True).data)


# ========== FOCUS SESSION API (Phase 3 — entire feature was unwired) ==========

class StartFocusSessionView(APIView):
    """
    POST /api/tasks/focus-session/start
    Body: { planned_duration: int (minutes), task_id: uuid | null }

    Creates a new FocusSession for the authenticated user.
    Duration is clamped server-side (1–720 min) so the client cannot fake it.
    Task ownership is validated before association.
    Returns the session id so the client can call /complete or /abandon later.
    """
    def post(self, request):
        try:
            planned = int(request.data.get("planned_duration", 25))
        except (TypeError, ValueError):
            return Response(
                {"error": "planned_duration must be an integer number of minutes"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        planned = max(1, min(planned, 720))

        task_id = request.data.get("task_id")
        task = None
        if task_id:
            task = Task.objects.filter(pk=task_id, user=request.user, status="pending").first()
            if not task:
                return Response(
                    {"error": "Task not found or not owned by you"},
                    status=status.HTTP_404_NOT_FOUND,
                )

        # Only allow one active session per user at a time
        active = FocusSession.objects.filter(
            user=request.user, completed=False, abandoned=False, ended_at__isnull=True
        ).first()
        if active:
            return Response(
                {"error": "You already have an active focus session", "session_id": str(active.id)},
                status=status.HTTP_409_CONFLICT,
            )

        session = FocusSession.objects.create(
            user=request.user,
            task=task,
            planned_duration=planned,
        )
        return Response(
            {
                "session_id":       str(session.id),
                "planned_duration": session.planned_duration,
                "started_at":       session.started_at.isoformat(),
                "task_id":          str(task.id) if task else None,
            },
            status=status.HTTP_201_CREATED,
        )


class CompleteFocusSessionView(APIView):
    """
    POST /api/tasks/focus-session/<session_id>/complete

    Marks a session as completed.
    Actual duration is computed server-side from started_at → now,
    so the client cannot submit a fake duration.
    Awards XP and updates total_focus_time.
    Idempotent: completing an already-completed session returns 200 without double-awarding XP.
    """
    def post(self, request, session_id):
        session = get_object_or_404(FocusSession, pk=session_id, user=request.user)

        if session.abandoned:
            return Response(
                {"error": "Session was already abandoned"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if session.completed:
            # Idempotent — already done, no double-award
            return Response({
                "session_id":      str(session.id),
                "actual_duration": session.actual_duration,
                "already_completed": True,
            })

        now = timezone.now()
        actual = int((now - session.started_at).total_seconds() / 60)

        # Guard: session must have run for at least 1 minute to count
        if actual < 1:
            return Response(
                {"error": "Session too short to record (< 1 minute)"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        session.completed      = True
        session.ended_at       = now
        session.actual_duration = actual
        session.save(update_fields=["completed", "ended_at", "actual_duration"])

        GamificationEngine.handle_focus_session_completed(session)

        return Response({
            "session_id":      str(session.id),
            "actual_duration": actual,
            "planned_duration": session.planned_duration,
            "xp_reason": "focus_session_25min" if actual >= 25 else "focus_session_completed",
        })


class AbandonFocusSessionView(APIView):
    """
    POST /api/tasks/focus-session/<session_id>/abandon

    Marks the session as abandoned.  No XP is awarded.
    Records actual elapsed time for procrastination analytics.
    """
    def post(self, request, session_id):
        session = get_object_or_404(FocusSession, pk=session_id, user=request.user)

        if session.completed:
            return Response(
                {"error": "Session already completed"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if session.abandoned:
            return Response({"session_id": str(session.id), "already_abandoned": True})

        now = timezone.now()
        actual = int((now - session.started_at).total_seconds() / 60)

        session.abandoned      = True
        session.ended_at       = now
        session.actual_duration = actual
        session.save(update_fields=["abandoned", "ended_at", "actual_duration"])

        return Response({
            "session_id":      str(session.id),
            "actual_duration": actual,
        })


class FocusSessionHistoryView(APIView):
    """GET /api/tasks/focus-session/history — recent sessions for the user."""
    def get(self, request):
        limit = min(int(request.query_params.get("limit", 20)), 100)
        sessions = FocusSession.objects.filter(user=request.user).order_by("-started_at")[:limit]
        data = [
            {
                "id":               str(s.id),
                "task_id":          str(s.task_id) if s.task_id else None,
                "task_title":       s.task.title if s.task else None,
                "planned_duration": s.planned_duration,
                "actual_duration":  s.actual_duration,
                "completed":        s.completed,
                "abandoned":        s.abandoned,
                "started_at":       s.started_at.isoformat(),
                "ended_at":         s.ended_at.isoformat() if s.ended_at else None,
            }
            for s in sessions
        ]
        return Response({"sessions": data, "count": len(data)})


# ========== SYLLABUS STUDY PLAN ==========

class StudyPlanView(APIView):
    """
    POST /api/tasks/<pk>/study-plan
    Generates a topic-by-topic study plan from the task's syllabus field.
    Returns topics with YouTube search links for one-shot videos, full playlists and practice.
    """
    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)

        if task.status != "pending":
            return Response(
                {"error": "Only pending tasks can generate a study plan"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        syllabus = (request.data.get("syllabus") or task.syllabus or "").strip()
        if not syllabus:
            return Response(
                {"error": "No syllabus provided. Add one in the task form or pass it in the request body."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Save syllabus to task if provided in body
        if request.data.get("syllabus") and not task.syllabus:
            task.syllabus = syllabus
            task.save(update_fields=["syllabus"])

        hours_left = max(1, (task.deadline - timezone.now()).total_seconds() / 3600)

        try:
            plan = generate_study_plan(
                task_title=task.title,
                syllabus_text=syllabus,
                subject=task.subject or "",
                hours_left=hours_left,
                complexity=task.complexity,
            )
        except Exception:
            logger.exception("Study plan generation failed")
            return Response(
                {"error": "Could not generate a study plan. Please try again."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response({
            "task_id":   str(task.id),
            "task_title": task.title,
            "subject":    task.subject or "",
            "hours_left": round(hours_left, 1),
            "summary":    plan["summary"],
            "topics":     plan["topics"],
            "topic_count": len(plan["topics"]),
        })


class UpdateSyllabusView(APIView):
    """
    PATCH /api/tasks/<pk>/syllabus
    Save or update the syllabus text for a task.
    """
    def patch(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)
        syllabus = (request.data.get("syllabus") or "").strip()
        task.syllabus = syllabus
        task.save(update_fields=["syllabus"])
        return Response({"syllabus": task.syllabus, "task_id": str(task.id)})
