"""
RSS / Atom Feed Collector
Generic adapter for any RSS or Atom feed URL.
Reuses logic from the existing sync_opportunities command.
Used for: GitHub Blog, Google Developers, various scholarship feeds.
"""

import logging
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse
from xml.etree import ElementTree

import httpx

from .base import BaseCollector, RawOpportunity

logger = logging.getLogger(__name__)

USER_AGENT = "BEACON-StudentApp/1.0 (educational project)"

KNOWN_SKILLS = (
    "python", "django", "react", "javascript", "typescript", "java", "kotlin",
    "android", "machine learning", "ai", "data science", "cybersecurity",
    "cloud", "aws", "docker", "devops", "ui design", "figma", "sql", "flutter",
    "swift", "ios", "rust", "go", "kubernetes", "tensorflow", "pytorch",
)


def _infer_skills(text: str) -> list:
    low = text.lower()
    return [s for s in KNOWN_SKILLS if s in low]


def _infer_category(text: str) -> str:
    low = text.lower()
    if any(w in low for w in ["scholarship", "fellowship"]):
        return "scholarship"
    if any(w in low for w in ["internship", "intern"]):
        return "internship"
    if any(w in low for w in ["hackathon", "hack"]):
        return "hackathon"
    if any(w in low for w in ["competition", "contest", "challenge"]):
        return "coding_competition"
    if any(w in low for w in ["workshop", "bootcamp"]):
        return "workshop"
    if any(w in low for w in ["conference", "summit"]):
        return "conference"
    if any(w in low for w in ["research", "lab"]):
        return "research"
    return "other"


def _parse_dt_rss(s: str) -> datetime | None:
    if not s:
        return None
    # Try RFC 2822 (RSS pubDate)
    try:
        dt = parsedate_to_datetime(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        pass
    # Try ISO 8601 (Atom)
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


class RSSCollector(BaseCollector):
    source_type          = "rss"
    fetch_interval_hours = 12

    def __init__(self, feed_url: str, source_name: str, display_name: str,
                 default_category: str = "other"):
        self.feed_url         = feed_url
        self.source_name      = source_name
        self.display_name     = display_name
        self.base_url         = feed_url
        self.default_category = default_category

    def _fetch(self) -> list[RawOpportunity]:
        resp = httpx.get(
            self.feed_url,
            headers={"User-Agent": USER_AGENT},
            timeout=20.0,
            follow_redirects=True,
        )
        resp.raise_for_status()
        return self._parse_xml(resp.text)

    def _parse_xml(self, xml_text: str) -> list[RawOpportunity]:
        root = ElementTree.fromstring(xml_text)
        ns = "{http://www.w3.org/2005/Atom}"

        # Detect Atom vs RSS
        entries = root.findall(".//item")
        is_atom = False
        if not entries:
            entries = root.findall(f".//{ns}entry")
            is_atom = bool(entries)

        results = []
        for entry in entries:
            if is_atom:
                title_node = entry.find(f"{ns}title")
                link_node  = entry.find(f"{ns}link")
                date_node  = entry.find(f"{ns}updated") or entry.find(f"{ns}published")
                desc_node  = entry.find(f"{ns}summary") or entry.find(f"{ns}content")
                title = "".join(title_node.itertext()).strip() if title_node is not None else ""
                url   = link_node.get("href", "") if link_node is not None else ""
                date_str = "".join(date_node.itertext()).strip() if date_node is not None else ""
                desc  = "".join(desc_node.itertext()).strip()[:500] if desc_node is not None else ""
            else:
                title_node = entry.find("title")
                link_node  = entry.find("link")
                date_node  = entry.find("pubDate")
                desc_node  = entry.find("description")
                title = "".join(title_node.itertext()).strip() if title_node is not None else ""
                url   = "".join(link_node.itertext()).strip() if link_node is not None else ""
                date_str = "".join(date_node.itertext()).strip() if date_node is not None else ""
                desc  = "".join(desc_node.itertext()).strip()[:500] if desc_node is not None else ""

            if not title:
                continue

            pub_date = _parse_dt_rss(date_str)
            # For RSS feeds the pubDate is publish date, not deadline.
            # Set event_start_date to publish + 30 days as rough estimate,
            # but leave registration_deadline=None to avoid fabricating it.

            combined = f"{title} {desc}"
            skills   = _infer_skills(combined)
            category = _infer_category(combined) or self.default_category

            results.append(RawOpportunity(
                title=title[:300],
                source_name=self.source_name,
                original_source_url=url,
                official_registration_url=url,
                description=desc,
                category=category,
                tags=skills[:8],
                required_skills=skills,
                event_start_date=pub_date,
                verification_status="needs_review",
            ))

        return results
