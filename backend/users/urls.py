from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .skills import SuggestSkillsView
from .views import AccountView, LeaderboardView, ProfileView, RegisterView

urlpatterns = [
    path("register",    RegisterView.as_view()),
    path("login",       TokenObtainPairView.as_view()),
    path("refresh",     TokenRefreshView.as_view()),
    path("profile",     ProfileView.as_view()),
    path("account",     AccountView.as_view()),          # returns email/username of logged-in user
    path("leaderboard", LeaderboardView.as_view()),      # ?type=global|weekly
    path("skills/suggest", SuggestSkillsView.as_view()),
]
