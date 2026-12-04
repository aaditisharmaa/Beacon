from django.urls import path

from .analytics import AnalyticsView
from .microstep import FirstStepView
from .recovery import RecoveryView
from .nudge import NudgeView
from .views import (
    CaptureView,
    CompleteTaskView,
    GitHubSyncView,
    PrioritizedTasksView,
    RoadmapView,
    ShareTaskView,
    SnoozeTaskView,
    SuggestDeadlineView,
    TaskListCreateView,
    TodoCreateView,
    TodoDeleteView,
    TodoListView,
    TodoUpdateView,
    VoiceIntentView,
    WeeklyReviewView,
)
from .voice import TranscribeView

urlpatterns = [
    path("", TaskListCreateView.as_view()),
    path("prioritize", PrioritizedTasksView.as_view()),
    path("capture", CaptureView.as_view()),
    path("analytics", AnalyticsView.as_view()),
    path("transcribe", TranscribeView.as_view()),
    path("suggest-deadline", SuggestDeadlineView.as_view()),
    path("weekly-review", WeeklyReviewView.as_view()),
    path("voice-intent", VoiceIntentView.as_view()),
    path("<uuid:pk>/snooze", SnoozeTaskView.as_view()),
    path("<uuid:pk>/complete", CompleteTaskView.as_view()),
    path("<uuid:pk>/roadmap", RoadmapView.as_view()),
    path("<uuid:pk>/nudge", NudgeView.as_view()),
    path("<uuid:pk>/first-step", FirstStepView.as_view()),
    path("<uuid:pk>/recovery", RecoveryView.as_view()),
    path("<uuid:pk>/share", ShareTaskView.as_view()),
    path("<uuid:pk>/github-sync", GitHubSyncView.as_view()),
    # Todo list endpoints
    path("<uuid:pk>/todos", TodoListView.as_view()),
    path("<uuid:pk>/todos/create", TodoCreateView.as_view()),
    path("<uuid:pk>/todos/<uuid:todo_id>", TodoUpdateView.as_view()),
    path("<uuid:pk>/todos/<uuid:todo_id>/delete", TodoDeleteView.as_view()),
]