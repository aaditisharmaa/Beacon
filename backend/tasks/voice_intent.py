"""
Feature 17: Voice command intent parsing — "snooze my DBMS task" → API call
"""
import json
import os
import re

from groq import Groq

PROMPT = """You parse a voice command from a student about their tasks.
Return ONLY a JSON object:
{
  "intent": "snooze" | "complete" | "show" | "unknown",
  "task_query": "string to match task title (or empty)",
  "reason": "one sentence explanation"
}
Examples:
- "snooze my DBMS task" → {"intent": "snooze", "task_query": "DBMS", "reason": "..."}
- "mark math assignment done" → {"intent": "complete", "task_query": "math assignment", "reason": "..."}
- "show me my tasks" → {"intent": "show", "task_query": "", "reason": "..."}
"""


def parse_voice_intent(text):
    """
    Returns dict: {intent, task_query, reason, error}
    Frontend will use task_query to find matching task by title substring.
    """
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    try:
        response = client.chat.completions.create(
            model=os.environ["GROQ_MODEL"],
            messages=[
                {"role": "system", "content": PROMPT},
                {"role": "user", "content": text},
            ],
            response_format={"type": "json_object"},
            temperature=0,
        )
        data = json.loads(response.choices[0].message.content)
        return {
            "intent": data.get("intent", "unknown"),
            "task_query": str(data.get("task_query", "")).strip(),
            "reason": str(data.get("reason", "")).strip()[:200],
            "error": None,
        }
    except Exception as e:
        return {
            "intent": "unknown",
            "task_query": "",
            "reason": "",
            "error": str(e),
        }
