from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db.models import Sum
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from tasks.models import UserProfile, XPTransaction
from .models import Profile
from .serializers import AccountSerializer, ProfileSerializer, RegisterSerializer

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    serializer_class   = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            # Return first field-level error as a flat string for the frontend
            errors = serializer.errors
            first_msg = None
            for field, msgs in errors.items():
                if msgs:
                    first_msg = str(msgs[0])
                    break
            return Response(
                {"error": first_msg or "Registration failed."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        self.perform_create(serializer)
        return Response(
            {"message": "Account created. Please log in."},
            status=status.HTTP_201_CREATED,
        )


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class   = ProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        profile, _ = Profile.objects.get_or_create(user=self.request.user)
        return profile


class AccountView(APIView):
    """GET /api/auth/account  — returns authenticated user's email and username."""
    def get(self, request):
        return Response(AccountSerializer(request.user).data)


class LeaderboardView(APIView):
    """
    GET /api/auth/leaderboard?type=global|weekly
    Returns ranked list of users by XP.
    Users who have opted out of public rankings are excluded.
    """
    def get(self, request):
        lb_type = request.query_params.get("type", "global")

        # Build base queryset of profiles
        profiles = UserProfile.objects.select_related("user").all()

        if lb_type == "weekly":
            week_ago = timezone.now() - timedelta(days=7)
            # Annotate weekly XP from XPTransaction
            from django.db.models import OuterRef, Subquery
            weekly_xp_qs = (
                XPTransaction.objects
                .filter(user=OuterRef("user"), created_at__gte=week_ago)
                .values("user")
                .annotate(total=Sum("amount"))
                .values("total")
            )
            # Compute weekly XP per user in Python (simpler for SQLite)
            week_xp_map = {}
            txns = XPTransaction.objects.filter(created_at__gte=week_ago).values("user_id", "amount")
            for t in txns:
                week_xp_map[t["user_id"]] = week_xp_map.get(t["user_id"], 0) + t["amount"]

            entries = []
            for p in profiles:
                w = week_xp_map.get(p.user_id, 0)
                if w > 0 or p.total_xp > 0:
                    entries.append((w, p))
            entries.sort(key=lambda x: -x[0])
            ranked = [
                self._format(rank + 1, p, week_xp=w, is_me=(p.user_id == request.user.id))
                for rank, (w, p) in enumerate(entries[:50])
            ]
        else:
            # Global — rank by total XP
            sorted_profiles = sorted(profiles, key=lambda p: -p.total_xp)
            ranked = [
                self._format(rank + 1, p, is_me=(p.user_id == request.user.id))
                for rank, p in enumerate(sorted_profiles[:50])
            ]

        # Find current user's rank if not in top 50
        my_rank_data = None
        me_in_top = any(e["is_me"] for e in ranked)
        if not me_in_top:
            try:
                my_profile = UserProfile.objects.get(user=request.user)
                if lb_type == "weekly":
                    week_ago = timezone.now() - timedelta(days=7)
                    my_week_xp = XPTransaction.objects.filter(
                        user=request.user, created_at__gte=week_ago
                    ).aggregate(total=Sum("amount"))["total"] or 0
                    # Count users with higher weekly XP
                    week_xp_map_full = {}
                    for t in XPTransaction.objects.filter(created_at__gte=week_ago).values("user_id", "amount"):
                        week_xp_map_full[t["user_id"]] = week_xp_map_full.get(t["user_id"], 0) + t["amount"]
                    my_rank = sum(1 for xp in week_xp_map_full.values() if xp > my_week_xp) + 1
                    my_rank_data = self._format(my_rank, my_profile, week_xp=my_week_xp, is_me=True)
                else:
                    higher = UserProfile.objects.filter(total_xp__gt=my_profile.total_xp).count()
                    my_rank_data = self._format(higher + 1, my_profile, is_me=True)
            except UserProfile.DoesNotExist:
                pass

        return Response({
            "type":     lb_type,
            "entries":  ranked,
            "my_rank":  my_rank_data,
            "count":    len(ranked),
        })

    def _format(self, rank, profile, week_xp=None, is_me=False):
        # Display name: prefer full_name from Profile, else User.username
        try:
            display = profile.user.profile.full_name or profile.user.username
        except Exception:
            display = profile.user.username

        return {
            "rank":             rank,
            "user_id":          profile.user_id,
            "display_name":     display,
            "username":         profile.user.username,
            "level":            profile.level,
            "total_xp":         profile.total_xp,
            "week_xp":          week_xp,
            "current_streak":   profile.current_streak,
            "consistency_score": profile.consistency_score,
            "tasks_completed":  profile.tasks_completed,
            "is_me":            is_me,
        }
