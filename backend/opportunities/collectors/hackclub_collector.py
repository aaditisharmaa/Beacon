"""
Hack Club Hackathons Collector
Free, documented public JSON API. Attribution required:
  "Hack Club Hackathons" — https://hackathons.hackclub.com
API: https://hackathons.hackclub.com/api/events/upcoming
"""

import logging
from datetime import datetime, timezone

import httpx

from .base import BaseCollector, RawOpportunity

logger = logging.getLogger(__name__)

API_URL    = "https://hackathons.hackclub.com/api/events/upcoming/"
USER_AGENT = "BEACON-StudentApp/1.0 (educational project; credit: Hack Club Hackathons)"


def _parse_dt(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


class HackClubCollector(BaseCollector):
    source_name          = "hackclub"
    display_name         = "Hack Club Hackathons"
    source_type          = "api"
    base_url             = API_URL
    fetch_interval_hours = 12   # polite — small volunteer-run project

    def _fetch(self) -> list[RawOpportunity]:
        resp = httpx.get(API_URL, headers={"User-Agent": USER_AGENT}, timeout=20.0)
        resp.raise_for_status()
        events = resp.json()

        results = []
        for ev in events:
            raw = self._parse(ev)
            if raw:
                results.append(raw)
        return results

    def _parse(self, ev: dict) -> RawOpportunity | None:
        name = (ev.get("name") or "").strip()
        if not name:
            return None

        website  = ev.get("website", "") or ""
        virtual  = ev.get("virtual", False)
        hybrid   = ev.get("hybrid", False)
        country  = ev.get("country") or ""
        city     = ev.get("city") or ""
        state    = ev.get("state") or ""

        if hybrid:
            mode = "hybrid"
        elif virtual:
            mode = "online"
        else:
            mode = "offline"

        location_parts = [p for p in [city, state, country] if p]
        location = ", ".join(location_parts)

        start = _parse_dt(ev.get("start"))
        end   = _parse_dt(ev.get("end"))

        return RawOpportunity(
            title=name,
            source_name="hackclub",
            original_source_url=website,
            official_registration_url=website,
            organizer="Hack Club" if ev.get("hack_club_event") else "",
            category="hackathon",
            tags=["hackathon", "students"],
            required_skills=[],
            mode=mode,
            location=location,
            event_start_date=start,
            event_end_date=end,
            # Hack Club API provides event dates but not reg deadline
            # Keep registration_deadline=None — do not invent a date
            verification_status="verified",
        )
