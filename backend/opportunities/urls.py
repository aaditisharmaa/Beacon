from django.urls import path

from .views import (
    ApplicationListView,
    ApplicationView,
    GenerateTasksFromOpportunityView,
    MatchView,
    OpportunityDetailView,
    OpportunitySummaryView,
    RefreshMatchesView,
    SavedOpportunitiesView,
    SaveOpportunityView,
    SourceStatusView,
    SubmitOpportunityURLView,
    TriggerCollectionView,
)

urlpatterns = [
    # Feed + search
    path("match",             MatchView.as_view()),             # GET  — personalized feed
    path("summary",           OpportunitySummaryView.as_view()),# GET  — header stats
    path("<uuid:pk>",         OpportunityDetailView.as_view()), # GET  — single opportunity

    # Save / unsave
    path("<uuid:pk>/save",    SaveOpportunityView.as_view()),   # POST / DELETE
    path("saved",             SavedOpportunitiesView.as_view()),# GET  — all saved

    # Applications
    path("<uuid:pk>/apply",   ApplicationView.as_view()),       # POST / DELETE
    path("applications",      ApplicationListView.as_view()),   # GET  — all applications

    # Task generation
    path("<uuid:pk>/generate-tasks", GenerateTasksFromOpportunityView.as_view()),  # POST

    # Submit URL
    path("submit",            SubmitOpportunityURLView.as_view()), # POST

    # Admin / utility
    path("collect",           TriggerCollectionView.as_view()),    # POST — run all collectors
    path("sources",           SourceStatusView.as_view()),         # GET  — source health
    path("refresh-matches",   RefreshMatchesView.as_view()),       # POST — recompute matches
]
