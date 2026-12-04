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
    last_commit      = models.CharField(max_length=500, blank=True, default="")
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
