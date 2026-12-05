import uuid
from django.conf import settings
from django.db import models


class Task(models.Model):
    id               = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user             = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title            = models.CharField(max_length=255)
    deadline         = models.DateTimeField()
    internal_deadline= models.DateTimeField(null=True, blank=True)
    planned_start    = models.DateTimeField(null=True, blank=True)
    complexity       = models.IntegerField(default=3)
    snooze_count     = models.IntegerField(default=0)
    status           = models.CharField(max_length=20, default="pending")
    priority_score   = models.DecimalField(max_digits=3, decimal_places=1, default=0)
    priority_reason  = models.CharField(max_length=300, blank=True)
    created_at       = models.DateTimeField(auto_now_add=True)
    completed_at     = models.DateTimeField(null=True, blank=True)

    # Feature 1 — tags  e.g. ["exam", "lab", "assignment"]
    tags             = models.JSONField(default=list, blank=True)

    # STUDENT-CENTRIC FIELDS
    # Task type: assignment, exam, project, lab, quiz, homework
    TASK_TYPE_CHOICES = [
        ("assignment", "Assignment"),
        ("exam", "Exam"),
        ("project", "Project"),
        ("lab", "Lab Work"),
        ("quiz", "Quiz"),
        ("homework", "Homework"),
        ("other", "Other"),
    ]
    task_type        = models.CharField(max_length=20, choices=TASK_TYPE_CHOICES, default="other", blank=True)
    subject          = models.CharField(max_length=100, blank=True, default="")  # e.g. "Data Structures", "Web Dev"
    total_marks      = models.IntegerField(null=True, blank=True)  # out of how many marks
    obtained_marks   = models.IntegerField(null=True, blank=True)  # what you scored (after completion)
    weightage        = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)  # % of final grade
    course_code      = models.CharField(max_length=20, blank=True, default="")  # e.g. "CS201", "DBMS-301"

    # PROCRASTINATION PREVENTION FIELDS
    CATEGORY_CHOICES = [
        ("academic", "Academic"),
        ("fitness", "Fitness"),
        ("project", "Project"),
        ("career", "Career"),
        ("personal", "Personal"),
        ("everyday", "Everyday"),
    ]
    category         = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default="personal", blank=True)
    
    # Preferred start time (when user wants to begin, different from deadline)
    preferred_start_time = models.DateTimeField(null=True, blank=True)
    
    # Estimated duration in minutes
    estimated_duration = models.IntegerField(null=True, blank=True)
    
    # Difficulty level (1-5, similar to complexity but user-perceived)
    DIFFICULTY_CHOICES = [
        (1, "Very Easy"),
        (2, "Easy"),
        (3, "Moderate"),
        (4, "Hard"),
        (5, "Very Hard"),
    ]
    difficulty       = models.IntegerField(choices=DIFFICULTY_CHOICES, default=3)
    
    # Procrastination tracking
    postponement_count = models.IntegerField(default=0)  # how many times postponed
    missed_start_count = models.IntegerField(default=0)  # ignored start prompts
    
    # Resistance reason (why user is procrastinating)
    RESISTANCE_CHOICES = [
        ("", "Not specified"),
        ("overwhelm", "Task feels overwhelming"),
        ("confusion", "Don't understand what to do"),
        ("distraction", "Getting distracted"),
        ("fear", "Afraid of making mistakes"),
        ("motivation", "Don't feel motivated"),
        ("energy", "Tired or low energy"),
        ("other", "Something else"),
    ]
    resistance_reason = models.CharField(max_length=20, choices=RESISTANCE_CHOICES, blank=True, default="")
    
    # Intervention history - stores what interventions were applied
    intervention_history = models.JSONField(default=list, blank=True)
    # Format: [{"type": "break_down", "timestamp": "...", "effective": true/false}]
    
    # Actual start time (when user actually started working)
    actual_start_time = models.DateTimeField(null=True, blank=True)
    
    # Task initiation delay in minutes (preferred_start - actual_start)
    initiation_delay = models.IntegerField(null=True, blank=True)

    # Feature 9 — recurring tasks
    REPEAT_CHOICES = [
        ("none",    "None"),
        ("daily",   "Daily"),
        ("weekly",  "Weekly"),
        ("monthly", "Monthly"),
    ]
    repeat           = models.CharField(max_length=10, choices=REPEAT_CHOICES, default="none")

    # Feature 12 — quick notes per task
    notes            = models.TextField(blank=True, default="")

    # Syllabus — optional paste of course syllabus for AI study plan generation
    syllabus         = models.TextField(blank=True, default="")

    # Feature 13 — smart deadline suggestion (store if AI-suggested)
    deadline_suggested = models.BooleanField(default=False)

    # Feature 16 — shared tasks (many-to-many with other users)
    shared_with      = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="shared_tasks",
        blank=True,
    )

    # Feature 18 — GitHub commit tracking
    github_repo      = models.CharField(max_length=255, blank=True, default="")
    last_commit      = models.CharField(max_length=500, blank=True, default="")  # commit message
    last_commit_sha  = models.CharField(max_length=40,  blank=True, default="")  # Phase 2 fix: compare SHA not message
    last_commit_at   = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.title


class Roadmap(models.Model):
    PLAN_TYPES = [("full", "Full"), ("survival", "Survival")]

    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task       = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="roadmaps")
    plan_type  = models.CharField(max_length=10, choices=PLAN_TYPES)
    steps      = models.JSONField(default=list)
    resources  = models.JSONField(default=list)
    is_active  = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["task"],
                condition=models.Q(is_active=True),
                name="one_active_roadmap_per_task",
            )
        ]

    def __str__(self):
        return f"{self.task.title} ({self.plan_type})"


# Feature 14 — weekly review history
class WeeklyReview(models.Model):
    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user        = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    week_start  = models.DateField()
    summary     = models.TextField()
    groq_advice = models.TextField(blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("user", "week_start")]

    def __str__(self):
        return f"Review {self.user} {self.week_start}"


# Feature 19 — adaptive complexity: store per-user complexity history
class ComplexityHistory(models.Model):
    id              = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user            = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    stated          = models.IntegerField()   # what AI / user said
    actual_hours    = models.FloatField()     # hours from creation to completion
    snoozed         = models.IntegerField()
    recorded_at     = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"ComplexHist user={self.user_id} stated={self.stated}"


# ========== GAMIFICATION & PROCRASTINATION PREVENTION MODELS ==========

class FocusSession(models.Model):
    """Track user focus sessions for tasks"""
    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user        = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    task        = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="focus_sessions", null=True, blank=True)
    
    planned_duration = models.IntegerField()  # minutes
    actual_duration  = models.IntegerField(null=True, blank=True)  # actual time worked
    
    started_at  = models.DateTimeField(auto_now_add=True)
    ended_at    = models.DateTimeField(null=True, blank=True)
    
    completed   = models.BooleanField(default=False)  # did they finish the session?
    abandoned   = models.BooleanField(default=False)  # did they quit early?
    
    # Feedback
    was_helpful = models.BooleanField(null=True, blank=True)
    
    def __str__(self):
        return f"Focus: {self.user} - {self.planned_duration}min"


class UserProfile(models.Model):
    """Extended user profile for gamification"""
    user        = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="game_profile")
    
    # XP & Leveling
    total_xp    = models.IntegerField(default=0)
    level       = models.IntegerField(default=1)
    
    # Streaks
    current_streak = models.IntegerField(default=0)
    longest_streak = models.IntegerField(default=0)
    last_activity_date = models.DateField(null=True, blank=True)
    
    # Statistics
    tasks_completed = models.IntegerField(default=0)
    total_focus_time = models.IntegerField(default=0)  # minutes
    tasks_started_on_time = models.IntegerField(default=0)
    
    # Consistency score (0-100)
    consistency_score = models.IntegerField(default=0)
    
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - Level {self.level}"


class Achievement(models.Model):
    """Achievement/Badge definitions"""
    id          = models.CharField(max_length=50, primary_key=True)  # e.g. "first_step", "7_day_warrior"
    name        = models.CharField(max_length=100)
    description = models.TextField()
    icon        = models.CharField(max_length=50, default="🏆")  # emoji or icon identifier
    xp_reward   = models.IntegerField(default=0)
    
    # Unlock criteria
    criteria_type = models.CharField(max_length=50)  # "streak", "tasks_completed", "consistency", etc.
    criteria_value = models.IntegerField()
    
    def __str__(self):
        return self.name


class UserAchievement(models.Model):
    """Track which users have earned which achievements"""
    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user        = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="achievements")
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE)
    earned_at   = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ["user", "achievement"]
    
    def __str__(self):
        return f"{self.user.username} - {self.achievement.name}"


class XPTransaction(models.Model):
    """Log of all XP gains/losses"""
    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user        = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="xp_transactions")
    
    amount      = models.IntegerField()  # can be negative
    reason      = models.CharField(max_length=100)  # "task_completed", "started_on_time", etc.
    
    task        = models.ForeignKey(Task, on_delete=models.SET_NULL, null=True, blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username}: {self.amount} XP - {self.reason}"


class MicroAction(models.Model):
    """Micro-actions (baby steps) for tasks"""
    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task        = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="micro_actions")
    
    text        = models.CharField(max_length=300)
    order       = models.IntegerField(default=0)
    
    completed   = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ["order"]
    
    def __str__(self):
        status = "✓" if self.completed else "○"
        return f"{status} {self.text}"


class Intervention(models.Model):
    """Log of procrastination interventions"""
    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task        = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="interventions")
    user        = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    
    resistance_reason = models.CharField(max_length=20)  # why user was struggling
    intervention_type = models.CharField(max_length=50)  # "break_down", "clarify", "reduce_distraction", etc.
    
    applied_at  = models.DateTimeField(auto_now_add=True)
    
    # Feedback
    was_helpful = models.BooleanField(null=True, blank=True)
    user_started = models.BooleanField(default=False)  # did user start after intervention?
    
    def __str__(self):
        return f"{self.intervention_type} for {self.task.title}"


# Todo List feature - checklist items for each task
class TodoItem(models.Model):
    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task        = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="todos")
    text        = models.CharField(max_length=500)
    is_done     = models.BooleanField(default=False)
    created_at  = models.DateTimeField(auto_now_add=True)
    completed_at= models.DateTimeField(null=True, blank=True)
    order       = models.IntegerField(default=0)  # for custom ordering

    class Meta:
        ordering = ["order", "created_at"]

    def __str__(self):
        status = "✓" if self.is_done else "○"
        return f"{status} {self.text}"
