from django.urls import path

from .analytics import AnalyticsView
from .microstep import FirstStepView
from .recovery import RecoveryView
from .nudge import NudgeView
from .views import (
    ApplyInterventionView,
    AwardManualXPView,
    CaptureView,
    CheckResistanceView,
    CompleteMicroActionView,
    CompleteTaskView,
    GenerateMicroActionsView,
    Get2MinuteActionView,
    GetLevelInfoView,
    GetMicroActionsView,
    GetResistanceReasonsView,
    GetUserProfileView,
    GetXPHistoryView,
    GitHubSyncView,
    InterventionEffectivenessView,
    InterventionFeedbackView,
    PrioritizedTasksView,
    ProcrastinationSummaryView,
    RegenerateMicroActionsView,
    RoadmapView,
    ShareTaskView,
    SnoozeTaskView,
    SuggestDeadlineView,
    TaskListCreateView,
    TodoCreateView,
    TodoDeleteView,
    TodoListView,
    TodoUpdateView,
    TrackMissedStartView,
    TrackPostponementView,
    TrackTaskStartedView,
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
    # Procrastination tracking endpoints
    path("<uuid:pk>/track/postponement", TrackPostponementView.as_view()),
    path("<uuid:pk>/track/missed-start", TrackMissedStartView.as_view()),
    path("<uuid:pk>/track/started", TrackTaskStartedView.as_view()),
    path("<uuid:pk>/check-resistance", CheckResistanceView.as_view()),
    path("procrastination-summary", ProcrastinationSummaryView.as_view()),
    # Resistance diagnosis & intervention endpoints
    path("resistance-reasons", GetResistanceReasonsView.as_view()),
    path("<uuid:pk>/apply-intervention", ApplyInterventionView.as_view()),
    path("intervention/<uuid:intervention_id>/feedback", InterventionFeedbackView.as_view()),
    path("intervention-effectiveness", InterventionEffectivenessView.as_view()),
    # Micro-actions system endpoints
    path("<uuid:pk>/micro-actions/generate", GenerateMicroActionsView.as_view()),
    path("<uuid:pk>/micro-actions", GetMicroActionsView.as_view()),
    path("<uuid:pk>/micro-actions/<uuid:action_id>/complete", CompleteMicroActionView.as_view()),
    path("<uuid:pk>/2-minute-action", Get2MinuteActionView.as_view()),
    path("<uuid:pk>/micro-actions/regenerate", RegenerateMicroActionsView.as_view()),
    # Gamification / XP / Leveling endpoints
    path("profile", GetUserProfileView.as_view()),
    path("xp-history", GetXPHistoryView.as_view()),
    path("award-xp", AwardManualXPView.as_view()),
    path("level-info", GetLevelInfoView.as_view()),
]