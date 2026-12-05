from rest_framework import serializers

from .models import MicroAction, Roadmap, Task, WeeklyReview, TodoItem


class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = [
            "id", "title", "deadline", "internal_deadline", "planned_start", "complexity", "snooze_count",
            "status", "priority_score", "priority_reason",
            "created_at", "completed_at",
            # tags / recurring / notes
            "tags", "repeat", "notes", "syllabus", "deadline_suggested",
            # github
            "github_repo", "last_commit", "last_commit_sha", "last_commit_at",
            # student-centric fields
            "task_type", "subject", "total_marks", "obtained_marks", "weightage", "course_code",
            # procrastination prevention fields  (Phase 2 fix — were missing)
            "category", "preferred_start_time", "estimated_duration", "difficulty",
            "postponement_count", "missed_start_count", "resistance_reason",
            "intervention_history", "actual_start_time", "initiation_delay",
        ]
        read_only_fields = [
            "id", "internal_deadline", "snooze_count", "status", "priority_score",
            "priority_reason", "created_at", "completed_at",
            "deadline_suggested", "last_commit", "last_commit_sha", "last_commit_at",
            # these are written server-side only
            "postponement_count", "missed_start_count", "actual_start_time",
            "initiation_delay", "intervention_history",
        ]

    def validate_complexity(self, value):
        if not 1 <= value <= 5:
            raise serializers.ValidationError("Complexity must be between 1 and 5")
        return value


class RoadmapSerializer(serializers.ModelSerializer):
    class Meta:
        model = Roadmap
        fields = ["id", "task", "plan_type", "steps", "resources", "is_active", "created_at"]


class WeeklyReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = WeeklyReview
        fields = ["id", "week_start", "summary", "groq_advice", "created_at"]
        read_only_fields = ["id", "created_at"]


class TodoItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = TodoItem
        fields = ["id", "task", "text", "is_done", "created_at", "completed_at", "order"]
        read_only_fields = ["id", "created_at", "completed_at"]


class MicroActionSerializer(serializers.ModelSerializer):
    class Meta:
        model = MicroAction  # Phase 1 fix — was incorrectly set to TodoItem
        fields = ["id", "task", "text", "order", "completed", "completed_at"]
        read_only_fields = ["id", "completed_at"]
