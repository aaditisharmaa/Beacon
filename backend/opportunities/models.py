import uuid

from django.conf import settings
from django.db import models


# ---------------------------------------------------------------------------
# 1.  Source registry — one row per data source the collector knows about
# ---------------------------------------------------------------------------

class OpportunitySource(models.Model):
    SOURCE_TYPES = [
        ("api",      "Official API"),
        ("rss",      "RSS / Atom Feed"),
        ("scrape",   "Permitted Scraping"),
        ("manual",   "Manual / Submitted"),
    ]
    STATUS_CHOICES = [
        ("active",   "Active"),
        ("disabled", "Disabled"),
        ("error",    "Error"),
    ]

    id              = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name            = models.CharField(max_length=80, unique=True)   # "hackerearth_challenges"
    display_name    = models.CharField(max_length=120)                # "HackerEarth Challenges"
    source_type     = models.CharField(max_length=10, choices=SOURCE_TYPES)
    base_url        = models.URLField()
    status          = models.CharField(max_length=10, choices=STATUS_CHOICES, default="active")
    # Scheduling
    fetch_interval_hours = models.IntegerField(default=6)
    last_fetched_at      = models.DateTimeField(null=True, blank=True)
    last_success_at      = models.DateTimeField(null=True, blank=True)
    next_fetch_at        = models.DateTimeField(null=True, blank=True)
    # Diagnostics
    consecutive_errors   = models.IntegerField(default=0)
    last_error_message   = models.TextField(blank=True)
    total_fetched        = models.IntegerField(default=0)
    # Metadata
    notes           = models.TextField(blank=True)
    created_at      = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.display_name


# ---------------------------------------------------------------------------
# 2.  Central opportunity record — every discovered opportunity ends up here
# ---------------------------------------------------------------------------

class Opportunity(models.Model):

    # ---- identity ----
    id              = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title           = models.CharField(max_length=300)
    organizer       = models.CharField(max_length=200, blank=True)
    description     = models.TextField(blank=True)
    short_desc      = models.CharField(max_length=500, blank=True)

    # ---- classification ----
    CATEGORY_CHOICES = [
        ("internship",        "Internship"),
        ("job",               "Job"),
        ("hackathon",         "Hackathon"),
        ("coding_competition","Coding Competition"),
        ("ai_ml_challenge",   "AI/ML Challenge"),
        ("research",          "Research Opportunity"),
        ("scholarship",       "Scholarship"),
        ("fellowship",        "Fellowship"),
        ("workshop",          "Workshop"),
        ("bootcamp",          "Bootcamp"),
        ("conference",        "Conference"),
        ("tech_competition",  "Technical Competition"),
        ("debate_mun",        "Debate / MUN"),
        ("public_speaking",   "Public Speaking"),
        ("art_design",        "Art & Design"),
        ("photography",       "Photography"),
        ("writing",           "Writing / Creative"),
        ("music_cultural",    "Music & Cultural"),
        ("volunteering",      "Volunteering"),
        ("ambassador",        "Student Ambassador"),
        ("leadership",        "Leadership"),
        ("science_astro",     "Science / Astronomy"),
        ("other",             "Other"),
    ]
    category        = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default="other")
    subcategory     = models.CharField(max_length=80, blank=True)
    tags            = models.JSONField(default=list, blank=True)       # kept for legacy + search
    # keep old field name for backward compat with existing code
    skill_tags      = models.JSONField(default=list, blank=True)
    required_skills = models.JSONField(default=list, blank=True)
    preferred_skills= models.JSONField(default=list, blank=True)
    # Legacy field kept so old migration doesn't break
    kind            = models.CharField(max_length=20, blank=True)

    # ---- eligibility ----
    eligibility_text= models.TextField(blank=True)
    eligible_degrees= models.JSONField(default=list, blank=True)       # ["B.Tech", "BCA"]
    eligible_years  = models.JSONField(default=list, blank=True)       # [1,2,3]
    eligible_locations = models.JSONField(default=list, blank=True)    # ["India", "Global"]

    # ---- logistics ----
    MODE_CHOICES    = [("online","Online"), ("offline","Offline"), ("hybrid","Hybrid"), ("unknown","Unknown")]
    mode            = models.CharField(max_length=10, choices=MODE_CHOICES, default="unknown")
    location        = models.CharField(max_length=200, blank=True)
    is_paid         = models.BooleanField(null=True, blank=True)       # None = unknown
    stipend         = models.CharField(max_length=200, blank=True)
    prize_details   = models.CharField(max_length=300, blank=True)

    # ---- dates ----
    registration_open_date  = models.DateTimeField(null=True, blank=True)
    registration_deadline   = models.DateTimeField(null=True, blank=True)
    event_start_date        = models.DateTimeField(null=True, blank=True)
    event_end_date          = models.DateTimeField(null=True, blank=True)
    # Legacy field — kept so existing match endpoint doesn't break
    deadline                = models.DateTimeField(null=True, blank=True)

    # ---- urls / source ----
    official_registration_url = models.URLField(blank=True, max_length=1000)
    original_source_url       = models.URLField(blank=True, max_length=1000)
    source_name               = models.CharField(max_length=80, blank=True)
    source                    = models.CharField(max_length=40, blank=True)   # legacy
    opportunity_source        = models.ForeignKey(
        OpportunitySource, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="opportunities"
    )

    # ---- verification / status ----
    VERIFICATION_CHOICES = [
        ("verified",           "Verified"),
        ("partial",            "Partially Verified"),
        ("needs_review",       "Needs Review"),
        ("expired",            "Expired"),
        ("closed",             "Closed"),
        ("unavailable",        "Unavailable"),
    ]
    verification_status = models.CharField(max_length=15, choices=VERIFICATION_CHOICES, default="needs_review")

    REG_STATUS_CHOICES = [
        ("upcoming",  "Upcoming"),
        ("open",      "Registration Open"),
        ("closing",   "Closing Soon"),
        ("closed",    "Closed"),
        ("expired",   "Expired"),
        ("unknown",   "Unknown"),
    ]
    registration_status = models.CharField(max_length=10, choices=REG_STATUS_CHOICES, default="unknown")

    # ---- metadata ----
    is_active       = models.BooleanField(default=True)
    is_featured     = models.BooleanField(default=False)
    discovered_at   = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    last_verified_at= models.DateTimeField(null=True, blank=True)
    created_at      = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at      = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-discovered_at"]
        indexes = [
            models.Index(fields=["category"]),
            models.Index(fields=["registration_status"]),
            models.Index(fields=["verification_status"]),
            models.Index(fields=["registration_deadline"]),
        ]

    def __str__(self):
        return self.title

    def compute_registration_status(self):
        """Derive current registration status from dates."""
        from django.utils import timezone
        now = timezone.now()

        # Use deadline field if newer fields not set (backward compat)
        reg_dl = self.registration_deadline or self.deadline

        if reg_dl is None:
            return "unknown"

        diff = (reg_dl - now).total_seconds() / 3600  # hours

        if diff < 0:
            return "expired"
        elif diff <= 72:          # 3 days
            return "closing"
        elif self.registration_open_date and self.registration_open_date > now:
            return "upcoming"
        else:
            return "open"


# ---------------------------------------------------------------------------
# 3.  User-saved opportunity & application tracker
# ---------------------------------------------------------------------------

class UserSavedOpportunity(models.Model):
    id              = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user            = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                        related_name="saved_opportunities")
    opportunity     = models.ForeignKey(Opportunity, on_delete=models.CASCADE,
                                        related_name="saved_by")
    saved_at        = models.DateTimeField(auto_now_add=True)
    notes           = models.TextField(blank=True)

    class Meta:
        unique_together = [("user", "opportunity")]

    def __str__(self):
        return f"{self.user} saved {self.opportunity.title}"


class UserApplication(models.Model):
    STATUS_CHOICES = [
        ("saved",        "Saved"),
        ("interested",   "Interested"),
        ("applying",     "Applying"),
        ("applied",      "Applied"),
        ("registered",   "Registered"),
        ("shortlisted",  "Shortlisted"),
        ("selected",     "Selected"),
        ("completed",    "Completed"),
        ("rejected",     "Rejected"),
        ("expired",      "Expired"),
        ("not_interested","Not Interested"),
    ]

    id              = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user            = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                        related_name="applications")
    opportunity     = models.ForeignKey(Opportunity, on_delete=models.CASCADE,
                                        related_name="applications")
    status          = models.CharField(max_length=15, choices=STATUS_CHOICES, default="saved")
    notes           = models.TextField(blank=True)
    # Progress checklist stored as JSON: [{"item": "Update resume", "done": false}]
    checklist       = models.JSONField(default=list, blank=True)
    applied_at      = models.DateTimeField(null=True, blank=True)
    created_at      = models.DateTimeField(auto_now_add=True)
    updated_at      = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("user", "opportunity")]

    def __str__(self):
        return f"{self.user} → {self.opportunity.title} [{self.status}]"


# ---------------------------------------------------------------------------
# 4.  Match cache — pre-computed scores so feed loads fast
# ---------------------------------------------------------------------------

class OpportunityMatch(models.Model):
    id              = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user            = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                        related_name="opportunity_matches")
    opportunity     = models.ForeignKey(Opportunity, on_delete=models.CASCADE,
                                        related_name="matches")
    # Scores 0-100
    total_score     = models.IntegerField(default=0)
    skill_score     = models.IntegerField(default=0)
    interest_score  = models.IntegerField(default=0)
    eligibility_score = models.IntegerField(default=0)
    career_score    = models.IntegerField(default=0)
    growth_score    = models.IntegerField(default=0)
    location_score  = models.IntegerField(default=0)
    # Explanation
    matched_skills  = models.JSONField(default=list, blank=True)
    matched_interests = models.JSONField(default=list, blank=True)
    match_reasons   = models.JSONField(default=list, blank=True)
    is_growth_match = models.BooleanField(default=False)
    computed_at     = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("user", "opportunity")]
        ordering = ["-total_score"]

    def __str__(self):
        return f"{self.user} ↔ {self.opportunity.title} [{self.total_score}%]"


# ---------------------------------------------------------------------------
# 5.  Collection log — audit trail for every fetch run
# ---------------------------------------------------------------------------

class OpportunityCollectionLog(models.Model):
    id              = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source          = models.ForeignKey(OpportunitySource, on_delete=models.CASCADE,
                                        related_name="collection_logs")
    started_at      = models.DateTimeField(auto_now_add=True)
    finished_at     = models.DateTimeField(null=True, blank=True)
    fetched_count   = models.IntegerField(default=0)
    new_count       = models.IntegerField(default=0)
    updated_count   = models.IntegerField(default=0)
    duplicate_count = models.IntegerField(default=0)
    expired_count   = models.IntegerField(default=0)
    error_message   = models.TextField(blank=True)
    success         = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.source.name} @ {self.started_at:%Y-%m-%d %H:%M}"
