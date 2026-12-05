import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo
from urllib.parse import quote_plus

from groq import Groq

IST = ZoneInfo("Asia/Kolkata")

SYSTEM_PROMPT = """You extract a task from a message a student received or wrote.
Return ONLY a JSON object with these keys:
- "title": short task name (max 80 characters)
- "deadline": ISO 8601 datetime with timezone offset, or null if no deadline is mentioned
- "complexity": integer 1-5 (1 = tiny form or registration, 5 = big project or exam prep)
Resolve relative dates like "tomorrow" or "Friday" using the current date given by the user.
If a date has no time, use 23:59. The timezone is Asia/Kolkata (+05:30).
The message may be in English, Hindi, or a mix of both."""


def extract_task(text):
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    now = datetime.now(IST)
    response = client.chat.completions.create(
        model=os.environ["GROQ_MODEL"],
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Current date and time: {now.isoformat()}\n\nMessage:\n{text}",
            },
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )
    data = json.loads(response.choices[0].message.content)

    title = str(data.get("title") or "").strip()[:255] or "Untitled task"

    try:
        complexity = min(5, max(1, int(data.get("complexity", 3))))
    except (TypeError, ValueError):
        complexity = 3

    deadline = data.get("deadline")
    if deadline:
        try:
            datetime.fromisoformat(deadline)
        except ValueError:
            deadline = None

    return {"title": title, "deadline": deadline, "complexity": complexity}

ROADMAP_PROMPT = """You are a study planner for a college student.
Return ONLY a JSON object with:
- "steps": a list of short, actionable step strings (each under 120 characters)
- "resources": a list of objects {"label": short name, "query": a search query that finds a good tutorial, one-shot video or question bank}
Plan type "full": a relaxed, thorough plan with 4-7 steps spread over the available time.
Plan type "survival": a last-minute plan with 3-5 steps covering ONLY the must-know essentials. Prefer one-shot videos, quick summaries and question banks.
Give 2-3 resources. Never write URLs, only search queries."""


def generate_roadmap(title, plan_type, hours_left, complexity):
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    response = client.chat.completions.create(
        model=os.environ["GROQ_MODEL"],
        messages=[
            {"role": "system", "content": ROADMAP_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Task: {title}\n"
                    f"Complexity: {complexity}/5\n"
                    f"Time left: {max(0, round(hours_left))} hours\n"
                    f"Plan type: {plan_type}"
                ),
            },
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    data = json.loads(response.choices[0].message.content)

    raw_steps = data.get("steps")
    if not isinstance(raw_steps, list):
        raise ValueError("Roadmap steps missing")
    steps = [str(s).strip()[:200] for s in raw_steps if str(s).strip()][:8]
    if len(steps) < 3:
        raise ValueError("Roadmap had too few steps")

    resources = []
    for r in (data.get("resources") or [])[:3]:
        if not isinstance(r, dict):
            continue
        label = str(r.get("label", "")).strip()[:60]
        query = str(r.get("query", "")).strip()[:100]
        query = f"{title} {query}".strip()[:120]
        if label and query:
            resources.append(
                {
                    "label": label,
                    "url": "https://www.youtube.com/results?search_query="
                    + quote_plus(query),
                }
            )

    return {"steps": steps, "resources": resources}


STUDY_PLAN_PROMPT = """You are a college study coach. A student has given you their course syllabus and you must
create a comprehensive, topic-by-topic study plan with real video resources.

Return ONLY a JSON object with:
- "summary": one sentence overview of the plan
- "topics": list of topic objects, each with:
    - "name": topic name (short)
    - "priority": "high" | "medium" | "low"
    - "estimated_hours": realistic study hours for this topic (integer)
    - "one_shot": a YouTube search query that will find a single complete overview video
    - "playlist": a YouTube search query that will find a full playlist for deep study
    - "practice": a YouTube search query that will find practice problems or question banks
    - "tip": one-sentence study tip specific to this topic

Rules:
- Cover EVERY topic from the syllabus, even if briefly.
- Never invent topics not in the syllabus.
- Keep search queries specific: include course level, subject name and topic. Example: "DBMS normalization 1NF 2NF 3NF one shot engineering"
- Distribute estimated_hours realistically across topics based on the total time available.
- Mark high priority for topics that are foundational or typically carry more exam weight.
- For each topic give 3 distinct search queries (one_shot, playlist, practice).
- Maximum 12 topics. If syllabus has more, group minor ones."""


def generate_study_plan(task_title, syllabus_text, subject, hours_left, complexity):
    """
    Generate a full topic-by-topic study plan from a syllabus.
    Returns a dict with 'summary' and 'topics' list.
    Each topic has name, priority, estimated_hours, one_shot, playlist, practice, tip.
    """
    client = Groq(api_key=os.environ["GROQ_API_KEY"])

    # Truncate syllabus to avoid token limits
    syllabus_trimmed = syllabus_text.strip()[:3000]

    subject_hint = f" ({subject})" if subject else ""

    response = client.chat.completions.create(
        model=os.environ["GROQ_MODEL"],
        messages=[
            {"role": "system", "content": STUDY_PLAN_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Task: {task_title}{subject_hint}\n"
                    f"Time available: {max(1, round(hours_left))} hours\n"
                    f"Difficulty: {complexity}/5\n\n"
                    f"Syllabus:\n{syllabus_trimmed}"
                ),
            },
        ],
        response_format={"type": "json_object"},
        temperature=0.3,
    )

    data = json.loads(response.choices[0].message.content)

    summary = str(data.get("summary", "")).strip()[:300]
    raw_topics = data.get("topics") or []

    topics = []
    for t in raw_topics[:12]:
        if not isinstance(t, dict):
            continue
        name = str(t.get("name", "")).strip()[:100]
        if not name:
            continue

        # Build real YouTube URLs from search queries
        def yt(query):
            q = str(query or "").strip()[:120]
            if not q:
                return None
            # Prepend subject+title for better results
            full_q = f"{subject or task_title} {q}".strip()[:150]
            return "https://www.youtube.com/results?search_query=" + quote_plus(full_q)

        topics.append({
            "name":            name,
            "priority":        str(t.get("priority", "medium")).lower(),
            "estimated_hours": max(1, int(t.get("estimated_hours", 1))),
            "one_shot":        yt(t.get("one_shot", f"{name} one shot")),
            "playlist":        yt(t.get("playlist", f"{name} full course playlist")),
            "practice":        yt(t.get("practice", f"{name} practice problems")),
            "tip":             str(t.get("tip", "")).strip()[:200],
        })

    return {"summary": summary, "topics": topics}
