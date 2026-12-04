import logging

from django.core.cache import cache
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .adaptive_complexity import record_completion, suggest_adjusted_complexity
from .buffer import calculate_internal_deadline
from .github_sync import sync_github_for_task
from .llm import extract_task, generate_roadmap
from .models import Roadmap, Task, WeeklyReview, TodoItem
from .nudge import TONES, generate_nudge, time_bucket
from .planning import choose_plan_type
from .priority import calculate_priority
from .serializers import RoadmapSerializer, TaskSerializer, WeeklyReviewSerializer, TodoItemSerializer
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
        for task in tasks:
            score, reason = calculate_priority(
                task.deadline, task.complexity, task.snooze_count
            )
            task.priority_score = score
            task.priority_reason = reason
            task.save(update_fields=["priority_score", "priority_reason"])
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


class NudgeView(APIView):
    """Avatar ke liye ek chhoti Hinglish line (AI), cache ke saath."""

    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk, user=request.user)

        tone = request.data.get("tone")
        if tone not in TONES:
            return Response(
                {"error": "tone must be friendly, nudging or strict"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if task.status != "pending":
            return Response(
                {"error": "Only pending tasks get nudges"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        hours_left = (task.deadline - timezone.now()).total_seconds() / 3600
        key = (
            f"nudge:{task.id}:{tone}:{task.snooze_count}:{time_bucket(hours_left)}"
        )

        message = cache.get(key)
        if message is None:
            try:
                message = generate_nudge(
                    task.title, tone, hours_left, task.snooze_count
                )
            except Exception:
                logger.exception("Nudge generation failed")
                return Response(
                    {"error": "Could not generate a nudge"},
                    status=status.HTTP_502_BAD_GATEWAY,
                )
            cache.set(key, message, 6 * 3600)

        return Response({"message": message})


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
