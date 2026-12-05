"""
Feature 14: Weekly review session — Groq summarizes patterns, suggests habit changes
"""
import json
import os
from datetime import datetime, timedelta

from django.db.models import F
from django.utils import timezone
from groq import Groq

from .models import Task, WeeklyReview


PROMPT = """You analyze a student's task completion patterns for the past week.
Return ONLY a JSON object:
{
  "summary": "2-3 sentence overview of what went well and what didn't",
  "advice": "one specific habit change to try next week (max 100 chars)"
}
Be encouraging but honest. Focus on actionable advice."""


def generate_weekly_review(user):
    """Called every Sunday or on demand. Returns WeeklyReview object."""
    today = timezone.now().date()
    week_start = today - timedelta(days=today.weekday())  # Monday

    # already reviewed this week?
    existing = WeeklyReview.objects.filter(user=user, week_start=week_start).first()
    if existing:
        return existing

    week_ago = timezone.now() - timedelta(days=7)
    tasks = Task.objects.filter(user=user, created_at__gte=week_ago)

    total = tasks.count()
    done = tasks.filter(status="done").count()
    late = tasks.filter(status="done", completed_at__gt=F("deadline")).count()
    snoozed = sum(t.snooze_count for t in tasks)

    text = (
        f"Total tasks: {total}, Completed: {done}, Late: {late}, Total snoozes: {snoozed}. "
        f"Tasks: {', '.join(t.title for t in tasks[:5])}"
    )

    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    response = client.chat.completions.create(
        model=os.environ["GROQ_MODEL"],
        messages=[
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": text},
        ],
        response_format={"type": "json_object"},
        temperature=0.4,
    )
    data = json.loads(response.choices[0].message.content)

    review = WeeklyReview.objects.create(
        user=user,
        week_start=week_start,
        summary=data.get("summary", "")[:500],
        groq_advice=data.get("advice", "")[:200],
    )
    return review
