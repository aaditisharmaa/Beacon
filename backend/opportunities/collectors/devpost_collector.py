"""
Devpost Hackathon Collector
Uses Devpost's public JSON API — no key required, no ToS violation.
API: https://devpost.com/api/hackathons?status[]=upcoming&status[]=open
"""

import logging
import re
from datetime import datetime, timedelta, timezone

import httpx

from .base import BaseCollector, RawOpportunity

logger = logging.getLogger(__name__)

DEVPOST_API = "https://devpost.com/api/hackathons"
USER_AGENT  = "BEACON-StudentApp/1.0 (educational project; contact via GitHub)"

THEME_TO_SKILLS = {
    "Machine Learning/AI": ["machine learning", "ai", "python"],
    "Data Visualization":  ["data science", "python", "visualization"],
    "Web":                 ["javascript", "react", "html", "css"],
    "Mobile":              ["android", "ios", "kotlin", "swift"],
    "Cybersecurity":       ["cybersecurity", "security"],
    "DevOps/Infrastructure": ["docker", "aws", "devops"],
    "AR/VR":               ["unity", "ar", "vr"],
    "Open Source":         ["git", "open source"],
    "Education":           ["education", "teaching"],
    "Health":              ["health", "biotech"],
    "Finance":             ["finance", "fintech"],
    "Social Good":         ["social impact", "ngo"],
    "Gaming":              ["game development", "unity"],
    "Design":              ["ui design", "figma", "ux"],
}

def _themes_to_skills(themes: list) -> list:
    skills = set()
    for t in themes:
        name = t.get("name", "")
        for mapped in THEME_TO_SKILLS.get(name, []):
            skills.add(mapped)
    return sorted(skills)

def _themes_to_tags(themes: list) -> list:
    return [t.get("name", "").lower() for t in themes if t.get("name")]

def _parse_prize(raw: str) -> str:
    """Strip HTML tags from prize strings like '$<span>500</span>'."""
    return re.sub(r"<[^>]+>", "", raw or "").strip()

def _devpost_category(themes: list) -> str:
    names = {t.get("name","").lower() for t in themes}
    if "machine learning/ai" in names:
        return "ai_ml_challenge"
    if "cybersecurity" in names:
        return "tech_competition"
    return "hackathon"


def _parse_time_left(s: str) -> datetime | None:
    """
    Parse Devpost's human time string into an approximate deadline datetime.
    Examples: "about 4 hours left", "2 days left", "3 months left", "1 minute left"
    """
    s = s.lower().strip()
    now = datetime.now(timezone.utc)

    # Extract the first number and unit
    m = re.search(r"(\d+)\s*(second|minute|hour|day|week|month|year)", s)
    if not m:
        return None

    value = int(m.group(1))
    unit  = m.group(2)

    deltas = {
        "second": timedelta(seconds=value),
        "minute": timedelta(minutes=value),
        "hour":   timedelta(hours=value),
        "day":    timedelta(days=value),
        "week":   timedelta(weeks=value),
        "month":  timedelta(days=value * 30),
        "year":   timedelta(days=value * 365),
    }
    delta = deltas.get(unit)
    return now + delta if delta else None


class DevpostCollector(BaseCollector):
    source_name         = "devpost"
    display_name        = "Devpost Hackathons"
    source_type         = "api"
    base_url            = DEVPOST_API
    fetch_interval_hours= 6

    def _fetch(self) -> list[RawOpportunity]:
        results = []
        page = 1
        max_pages = 5          # cap to avoid hammering the API

        while page <= max_pages:
            params = {
                "status[]":    ["upcoming", "open"],
                "order_by":    "deadline",
                "per_page":    30,
                "page":        page,
            }
            resp = httpx.get(
                DEVPOST_API,
                params=params,
                headers={"User-Agent": USER_AGENT},
                timeout=20.0,
                follow_redirects=True,
            )
            resp.raise_for_status()
            data = resp.json()

            hackathons = data.get("hackathons", [])
            if not hackathons:
                break

            for h in hackathons:
                raw = self._parse(h)
                if raw:
                    results.append(raw)

            # Devpost returns total_count — stop if we have enough
            total = data.get("meta", {}).get("total_count", 0)
            if len(results) >= min(total, 150):
                break
            page += 1

        return results

    def _parse(self, h: dict) -> RawOpportunity | None:
        title = (h.get("title") or "").strip()
        if not title:
            return None

        url   = h.get("url", "")
        org   = h.get("organization_name", "").strip()
        themes = h.get("themes") or []
        loc   = h.get("displayed_location", {})
        icon  = loc.get("icon", "")
        loc_str = loc.get("location", "")

        mode = "online"
        if icon == "map-marker-alt":
            mode = "offline"
        elif icon == "globe":
            mode = "online"

        prize_raw  = h.get("prize_amount", "")
        prize      = _parse_prize(prize_raw)
        # cash prize or other prizes
        prizes_cnt = h.get("prizes_counts", {})
        if prizes_cnt.get("cash", 0) > 0:
            is_paid = True
        else:
            is_paid = None

        skills = _themes_to_skills(themes)
        tags   = _themes_to_tags(themes)

        # Devpost `time_left_to_submission` is a human string like "about 4 hours left",
        # "2 days left", "3 months left" — parse it into an approximate ISO deadline.
        time_left = h.get("time_left_to_submission", "") or ""
        reg_deadline = None
        open_state   = h.get("open_state", "")

        if time_left:
            reg_deadline = _parse_time_left(time_left)

        # Derive registration status directly from Devpost's open_state
        if open_state == "open":
            reg_status = "open"
        elif open_state == "upcoming":
            reg_status = "upcoming"
        else:
            reg_status = "closed"

        return RawOpportunity(
            title=title,
            source_name="devpost",
            original_source_url=url,
            official_registration_url=url,
            organizer=org,
            category=_devpost_category(themes),
            tags=tags,
            required_skills=skills,
            mode=mode,
            location=loc_str,
            is_paid=is_paid,
            prize_details=prize,
            registration_deadline=reg_deadline,
            verification_status="partial",
        )
