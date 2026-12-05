import logging

from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from users.models import Profile

from .matching import compute_match, refresh_matches_for_user
from .models import (
    Opportunity, OpportunityMatch, OpportunitySource,
    UserApplication, UserSavedOpportunity,
)
from .serializers import (
    OpportunityMatchSerializer, OpportunitySerializer,
    OpportunitySourceSerializer, UserApplicationSerializer,
    UserSavedOpportunitySerializer,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helper: get profile safely
# ---------------------------------------------------------------------------
def _get_profile(user):
    try:
        return user.profile
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 1.  Personalized feed — ranked by match score
# ---------------------------------------------------------------------------

class MatchView(APIView):
    """GET /api/opportunities/match — personalized ranked feed."""

    def get(self, request):
        profile = _get_profile(request.user)

        # Query params
        category = request.query_params.get("category", "")
        mode     = request.query_params.get("mode", "")
        search   = request.query_params.get("q", "").strip()
        reg_st   = request.query_params.get("status", "")          # open/closing/unknown
        sort_by  = request.query_params.get("sort", "match")       # match / deadline / recent
        page     = int(request.query_params.get("page", 1))
        per_page = int(request.query_params.get("per_page", 20))
        per_page = min(per_page, 50)

        # Base queryset — only active, non-expired opportunities.
        # Two complementary filters:
        #   1. registration_status != "expired"  (new pipeline-created rows)
        #   2. deadline > now OR deadline is null  (legacy/test rows that only set deadline)
        now = timezone.now()
        qs = Opportunity.objects.filter(
            is_active=True,
        ).exclude(
            registration_status="expired",
        ).exclude(
            # Exclude opportunities whose only date (deadline) is in the past
            # and that have no registration_deadline set (old-style records)
            deadline__lt=now,
            registration_deadline__isnull=True,
        )

        # Filters
        if category and category != "all":
            qs = qs.filter(category=category)
        if mode:
            qs = qs.filter(mode=mode)
        if reg_st:
            qs = qs.filter(registration_status=reg_st)
        if search:
            qs = qs.filter(
                Q(title__icontains=search) |
                Q(organizer__icontains=search) |
                Q(description__icontains=search) |
                Q(tags__icontains=search) |
                Q(required_skills__icontains=search)
            )

        total = qs.count()

        # Build results with match scores
        results = []
        if profile:
            # Try using cached match scores first
            match_cache = {
                m.opportunity_id: m
                for m in OpportunityMatch.objects.filter(
                    user=request.user,
                    opportunity__in=qs,
                )
            }

            for opp in qs:
                cached = match_cache.get(opp.id)
                if cached:
                    scores = {
                        "total_score":       cached.total_score,
                        "matched_skills":    cached.matched_skills,
                        "matched_interests": cached.matched_interests,
                        "match_reasons":     cached.match_reasons,
                        "is_growth_match":   cached.is_growth_match,
                    }
                else:
                    scores = compute_match(profile, opp)

                results.append((opp, scores))
        else:
            for opp in qs:
                results.append((opp, {"total_score": 0, "matched_skills": [], "matched_interests": [], "match_reasons": [], "is_growth_match": False}))

        # Sort
        if sort_by == "deadline":
            results.sort(key=lambda x: (x[0].registration_deadline or x[0].event_start_date or timezone.now()))
        elif sort_by == "recent":
            results.sort(key=lambda x: x[0].discovered_at or timezone.now(), reverse=True)
        else:  # match (default)
            results.sort(key=lambda x: -x[1]["total_score"])

        # Paginate
        start  = (page - 1) * per_page
        end    = start + per_page
        paged  = results[start:end]

        # Serialize
        data = []
        saved_ids = set(
            UserSavedOpportunity.objects.filter(user=request.user)
            .values_list("opportunity_id", flat=True)
        )
        applied_map = {
            a.opportunity_id: a.status
            for a in UserApplication.objects.filter(user=request.user)
        }

        for opp, scores in paged:
            d = OpportunitySerializer(opp).data
            d.update(scores)
            d["is_saved"]           = opp.id in saved_ids
            d["application_status"] = applied_map.get(opp.id, None)
            data.append(d)

        return Response({
            "results": data,
            "total":   total,
            "page":    page,
            "per_page": per_page,
            "has_next": end < total,
        })


# ---------------------------------------------------------------------------
# 2.  Opportunity detail
# ---------------------------------------------------------------------------

class OpportunityDetailView(APIView):
    def get(self, request, pk):
        opp     = get_object_or_404(Opportunity, pk=pk, is_active=True)
        profile = _get_profile(request.user)

        d = OpportunitySerializer(opp).data

        if profile:
            scores = compute_match(profile, opp)
            d.update(scores)

        d["is_saved"] = UserSavedOpportunity.objects.filter(
            user=request.user, opportunity=opp
        ).exists()

        try:
            app = UserApplication.objects.get(user=request.user, opportunity=opp)
            d["application_status"] = app.status
        except UserApplication.DoesNotExist:
            d["application_status"] = None

        return Response(d)


# ---------------------------------------------------------------------------
# 3.  Save / unsave
# ---------------------------------------------------------------------------

class SaveOpportunityView(APIView):
    def post(self, request, pk):
        opp = get_object_or_404(Opportunity, pk=pk)
        obj, created = UserSavedOpportunity.objects.get_or_create(
            user=request.user, opportunity=opp,
            defaults={"notes": request.data.get("notes", "")}
        )
        return Response({"saved": True, "created": created})

    def delete(self, request, pk):
        get_object_or_404(
            UserSavedOpportunity,
            user=request.user,
            opportunity_id=pk,
        ).delete()
        return Response({"saved": False})


class SavedOpportunitiesView(APIView):
    def get(self, request):
        saved = UserSavedOpportunity.objects.filter(
            user=request.user
        ).select_related("opportunity").order_by("-saved_at")
        return Response(UserSavedOpportunitySerializer(saved, many=True).data)


# ---------------------------------------------------------------------------
# 4.  Application tracker
# ---------------------------------------------------------------------------

class ApplicationListView(APIView):
    def get(self, request):
        apps = UserApplication.objects.filter(
            user=request.user
        ).select_related("opportunity").order_by("-updated_at")
        return Response(UserApplicationSerializer(apps, many=True).data)


class ApplicationView(APIView):
    def post(self, request, pk):
        """Create or update application for an opportunity."""
        opp    = get_object_or_404(Opportunity, pk=pk)
        st     = request.data.get("status", "interested")
        notes  = request.data.get("notes", "")
        checks = request.data.get("checklist", [])

        app, created = UserApplication.objects.get_or_create(
            user=request.user,
            opportunity=opp,
            defaults={"status": st, "notes": notes, "checklist": checks},
        )
        if not created:
            app.status    = st
            app.notes     = notes
            if checks:
                app.checklist = checks
            if st == "applied" and not app.applied_at:
                app.applied_at = timezone.now()
            app.save()

        return Response(UserApplicationSerializer(app).data,
                        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    def delete(self, request, pk):
        get_object_or_404(
            UserApplication,
            user=request.user,
            opportunity_id=pk,
        ).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# 5.  Generate tasks from opportunity
# ---------------------------------------------------------------------------

class GenerateTasksFromOpportunityView(APIView):
    """Create BEACON tasks from an opportunity application flow."""

    APPLICATION_STEPS = {
        "internship": [
            "Read internship requirements carefully",
            "Check eligibility criteria",
            "Update resume / CV",
            "Write cover letter / statement of purpose",
            "Prepare portfolio or work samples",
            "Submit application before deadline",
        ],
        "hackathon": [
            "Register on the hackathon platform",
            "Read problem statement and rules",
            "Form or confirm your team",
            "Brainstorm project ideas",
            "Build and submit the project",
        ],
        "scholarship": [
            "Read scholarship eligibility and requirements",
            "Gather supporting documents",
            "Write personal statement or essay",
            "Get recommendation letters if required",
            "Submit application before deadline",
        ],
        "research": [
            "Read research programme description",
            "Contact professor or supervisor",
            "Prepare research proposal or statement",
            "Submit application",
        ],
        "default": [
            "Read the opportunity requirements",
            "Check your eligibility",
            "Prepare required documents",
            "Submit your application",
        ],
    }

    def post(self, request, pk):
        from tasks.models import Task
        from tasks.buffer import calculate_internal_deadline

        opp = get_object_or_404(Opportunity, pk=pk)

        steps = self.APPLICATION_STEPS.get(opp.category, self.APPLICATION_STEPS["default"])

        dl = opp.registration_deadline or opp.event_start_date or (
            timezone.now() + __import__("datetime").timedelta(days=14)
        )

        created_tasks = []
        for i, step in enumerate(steps):
            # Check for duplicates — don't re-create tasks with same title
            exists = Task.objects.filter(
                user=request.user,
                title__icontains=step[:30],
                status="pending",
            ).exists()
            if exists:
                continue

            task = Task.objects.create(
                user=request.user,
                title=f"[{opp.title[:40]}] {step}",
                deadline=dl,
                complexity=2,
                tags=["opportunity", opp.category],
                category="career",
                internal_deadline=calculate_internal_deadline(dl, 2),
            )
            created_tasks.append({"id": str(task.id), "title": task.title})

        return Response({
            "created": len(created_tasks),
            "tasks": created_tasks,
            "opportunity_title": opp.title,
        })


# ---------------------------------------------------------------------------
# 6.  Submit URL
# ---------------------------------------------------------------------------

class SubmitOpportunityURLView(APIView):
    def post(self, request):
        from .collectors.user_submitted_collector import process_user_submitted_url
        from .collectors.registry import ensure_sources_in_db
        from .pipeline import OpportunityPipeline

        url = (request.data.get("url") or "").strip()
        if not url:
            return Response({"error": "url is required"}, status=400)

        ensure_sources_in_db()

        raw = process_user_submitted_url(url)
        if not raw:
            return Response({"error": "Could not fetch or parse that URL. Please check it and try again."}, status=400)

        try:
            source = OpportunitySource.objects.get(name="user_submitted")
        except OpportunitySource.DoesNotExist:
            return Response({"error": "Source registry not ready"}, status=500)

        pipeline = OpportunityPipeline(source)
        log = pipeline.run([raw])

        if log.new_count > 0:
            # Return the newly created opportunity
            opp = Opportunity.objects.filter(
                source_name="user_submitted",
                original_source_url=url,
            ).first()
            return Response({
                "status": "added",
                "opportunity": OpportunitySerializer(opp).data if opp else None,
            })
        elif log.duplicate_count > 0:
            return Response({"status": "duplicate", "message": "This opportunity is already in our database."})
        else:
            return Response({"status": "skipped", "message": "Could not validate this opportunity."})


# ---------------------------------------------------------------------------
# 7.  Trigger collection (admin / manual)
# ---------------------------------------------------------------------------

class TriggerCollectionView(APIView):
    def post(self, request):
        from .pipeline import run_all_collectors
        summary = run_all_collectors()
        return Response(summary)


# ---------------------------------------------------------------------------
# 8.  Source status (admin info)
# ---------------------------------------------------------------------------

class SourceStatusView(APIView):
    def get(self, request):
        sources = OpportunitySource.objects.all().order_by("name")
        return Response(OpportunitySourceSerializer(sources, many=True).data)


# ---------------------------------------------------------------------------
# 9.  Refresh my matches
# ---------------------------------------------------------------------------

class RefreshMatchesView(APIView):
    def post(self, request):
        count = refresh_matches_for_user(request.user)
        return Response({"refreshed": count})


# ---------------------------------------------------------------------------
# 10. Summary stats for the feed header
# ---------------------------------------------------------------------------

class OpportunitySummaryView(APIView):
    def get(self, request):
        from datetime import timedelta
        total_active    = Opportunity.objects.filter(is_active=True).exclude(registration_status="expired").count()
        closing_soon    = Opportunity.objects.filter(
            is_active=True, registration_status="closing"
        ).count()
        saved_count     = UserSavedOpportunity.objects.filter(user=request.user).count()
        in_progress     = UserApplication.objects.filter(
            user=request.user, status__in=["applying","applied","interested"]
        ).count()
        recommended     = OpportunityMatch.objects.filter(
            user=request.user, total_score__gte=50
        ).count()

        return Response({
            "total_active":    total_active,
            "closing_soon":    closing_soon,
            "saved":           saved_count,
            "in_progress":     in_progress,
            "recommended":     recommended,
        })
