from django.urls import path

from .analytics import AnalyticsView
from .microstep import FirstStepView
from .recovery import RecoveryView
from .nudge import NudgeView           # canonical — views.py duplicate was removed
from .views import (
    # task CRUD
    TaskListCreateView,
    PrioritizedTasksView,
    CompletedTasksView,          # Phase 2 new
    CaptureView,
    SnoozeTaskView,
    CompleteTaskView,
    RoadmapView,
    ShareTaskView,
    GitHubSyncView,
    SuggestDeadlineView,
    WeeklyReviewView,
    VoiceIntentView,
    # syllabus / study plan (new)
    StudyPlanView,
    UpdateSyllabusView,
    # todo list
    TodoListView,
    TodoCreateView,
    TodoUpdateView,
    TodoDeleteView,
    # procrastination tracking
    TrackPostponementView,
    TrackMissedStartView,
    TrackTaskStartedView,
    CheckResistanceView,
    ProcrastinationSummaryView,
    # interventions
    GetResistanceReasonsView,
    ApplyInterventionView,
    InterventionFeedbackView,
    InterventionEffectivenessView,
    # micro-actions
    GenerateMicroActionsView,
    GetMicroActionsView,
    CompleteMicroActionView,
    Get2MinuteActionView,
    RegenerateMicroActionsView,
    # gamification / XP
    GetUserProfileView,
    GetXPHistoryView,
    AwardManualXPView,           # Phase 1: now admin-only
    GetLevelInfoView,
    # focus sessions (Phase 3 new)
    StartFocusSessionView,
    CompleteFocusSessionView,
    AbandonFocusSessionView,
    FocusSessionHistoryView,
)
from .voice import TranscribeView

urlpatterns = [
    # ── tasks ──────────────────────────────────────────────────────────
    path("",                         TaskListCreateView.as_view()),
    path("prioritize",               PrioritizedTasksView.as_view()),
    path("completed",                CompletedTasksView.as_view()),      # Phase 2 new
    path("capture",                  CaptureView.as_view()),
    path("analytics",                AnalyticsView.as_view()),
    path("transcribe",               TranscribeView.as_view()),
    path("suggest-deadline",         SuggestDeadlineView.as_view()),
    path("weekly-review",            WeeklyReviewView.as_view()),
    path("voice-intent",             VoiceIntentView.as_view()),
    path("<uuid:pk>/snooze",         SnoozeTaskView.as_view()),
    path("<uuid:pk>/complete",       CompleteTaskView.as_view()),
    path("<uuid:pk>/roadmap",        RoadmapView.as_view()),
    path("<uuid:pk>/nudge",          NudgeView.as_view()),
    path("<uuid:pk>/first-step",     FirstStepView.as_view()),
    path("<uuid:pk>/recovery",       RecoveryView.as_view()),
    path("<uuid:pk>/share",          ShareTaskView.as_view()),
    path("<uuid:pk>/github-sync",    GitHubSyncView.as_view()),
    # ── todos ───────────────────────────────────────────────────────────
    path("<uuid:pk>/todos",                              TodoListView.as_view()),
    path("<uuid:pk>/todos/create",                       TodoCreateView.as_view()),
    path("<uuid:pk>/todos/<uuid:todo_id>",               TodoUpdateView.as_view()),
    path("<uuid:pk>/todos/<uuid:todo_id>/delete",        TodoDeleteView.as_view()),
    # ── procrastination ─────────────────────────────────────────────────
    path("<uuid:pk>/track/postponement",   TrackPostponementView.as_view()),
    path("<uuid:pk>/track/missed-start",   TrackMissedStartView.as_view()),
    path("<uuid:pk>/track/started",        TrackTaskStartedView.as_view()),
    path("<uuid:pk>/check-resistance",     CheckResistanceView.as_view()),
    path("procrastination-summary",        ProcrastinationSummaryView.as_view()),
    # ── interventions ───────────────────────────────────────────────────
    path("resistance-reasons",                                   GetResistanceReasonsView.as_view()),
    path("<uuid:pk>/apply-intervention",                         ApplyInterventionView.as_view()),
    path("intervention/<uuid:intervention_id>/feedback",         InterventionFeedbackView.as_view()),
    path("intervention-effectiveness",                           InterventionEffectivenessView.as_view()),
    # ── micro-actions ───────────────────────────────────────────────────
    path("<uuid:pk>/micro-actions/generate",                           GenerateMicroActionsView.as_view()),
    path("<uuid:pk>/micro-actions",                                    GetMicroActionsView.as_view()),
    path("<uuid:pk>/micro-actions/<uuid:action_id>/complete",          CompleteMicroActionView.as_view()),
    path("<uuid:pk>/2-minute-action",                                  Get2MinuteActionView.as_view()),
    path("<uuid:pk>/micro-actions/regenerate",                         RegenerateMicroActionsView.as_view()),
    # ── gamification ────────────────────────────────────────────────────
    path("profile",      GetUserProfileView.as_view()),
    path("xp-history",   GetXPHistoryView.as_view()),
    path("award-xp",     AwardManualXPView.as_view()),   # admin-only
    path("level-info",   GetLevelInfoView.as_view()),
    # ── focus sessions (Phase 3) ────────────────────────────────────────
    path("focus-session/start",                             StartFocusSessionView.as_view()),
    path("focus-session/history",                           FocusSessionHistoryView.as_view()),
    path("focus-session/<uuid:session_id>/complete",        CompleteFocusSessionView.as_view()),
    path("focus-session/<uuid:session_id>/abandon",         AbandonFocusSessionView.as_view()),
    # ── syllabus & study plan ────────────────────────────────────────────
    path("<uuid:pk>/study-plan",   StudyPlanView.as_view()),    # POST — generate AI plan from syllabus
    path("<uuid:pk>/syllabus",     UpdateSyllabusView.as_view()), # PATCH — save syllabus text
]
