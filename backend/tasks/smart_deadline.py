"""
Feature 13: Smart deadline suggestion using Groq
"""
import json
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from groq import Groq

IST = ZoneInfo("Asia/Kolkata")

PROMPT = """You suggest a realistic deadline for a student task based on its complexity and current workload.
Return ONLY a JSON object: {"deadline": "ISO 8601 datetime", "reason": "one sentence why"}
Current datetime is provided by the user. Set deadlines at 23:59.
Complexity 1-2: within 2-3 days
Complexity 3: within 1 week
Complexity 4-5: within 2-3 weeks
If the student has many pending tasks, add 1-2 extra days."""


def suggest_deadline(title, complexity, pending_count):
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    now = datetime.now(IST)
    response = client.chat.completions.create(
        model=os.environ["GROQ_MODEL"],
        messages=[
            {"role": "system", "content": PROMPT},
            {
                "role": "user",
                "content": (
                    f"Current datetime: {now.isoformat()}\n"
                    f"Task: {title}\n"
                    f"Complexity: {complexity}/5\n"
                    f"Pending tasks count: {pending_count}"
                ),
            },
        ],
        response_format={"type": "json_object"},
        temperature=0.3,
    )
    data = json.loads(response.choices[0].message.content)
    deadline_str = data.get("deadline")
    reason = str(data.get("reason", "")).strip()[:200] or "AI suggestion"

    # validate ISO
    try:
        deadline = datetime.fromisoformat(deadline_str)
    except (ValueError, TypeError):
        # fallback: complexity-based
        days = {1: 2, 2: 3, 3: 7, 4: 14, 5: 21}.get(complexity, 7)
        deadline = now + timedelta(days=days)
        deadline = deadline.replace(hour=23, minute=59, second=0, microsecond=0)

    return {"deadline": deadline.isoformat(), "reason": reason}
