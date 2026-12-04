"""
User-submitted opportunity URL processor.
When a user submits a URL, this tries to extract basic metadata
using httpx + simple heuristics (no scraping of JS-heavy sites).
"""

import logging
import re
from datetime import datetime, timezone
from urllib.parse import urlparse

import httpx

from .base import RawOpportunity

logger = logging.getLogger(__name__)

USER_AGENT = "BEACON-StudentApp/1.0 (educational project)"

DATE_PATTERNS = [
    # e.g. "December 31, 2026" or "31 December 2026"
    r"\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})\b",
    r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),?\s+(\d{4})\b",
    r"\b(\d{4})-(\d{2})-(\d{2})\b",
]

MONTH_MAP = {
    "january": 1, "february": 2, "march": 3, "april": 4,
    "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11, "december": 12,
}


def _extract_title_from_html(html: str) -> str:
    m = re.search(r"<title[^>]*>([^<]+)</title>", html, re.IGNORECASE)
    return m.group(1).strip() if m else ""


def _extract_description_from_html(html: str) -> str:
    # Try og:description first
    m = re.search(r'<meta[^>]+(?:name|property)=["\'](?:og:description|description)["\'][^>]+content=["\'](.*?)["\']',
                  html, re.IGNORECASE)
    if m:
        return m.group(1).strip()[:500]
    return ""


def _extract_dates(text: str) -> list[datetime]:
    dates = []
    for pattern in DATE_PATTERNS:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            g = match.groups()
            try:
                if len(g) == 3 and g[0].isdigit() and len(g[0]) == 4:
                    # YYYY-MM-DD
                    dt = datetime(int(g[0]), int(g[1]), int(g[2]), tzinfo=timezone.utc)
                elif g[1].lower() in MONTH_MAP:
                    # "January 15, 2026" or "15 January 2026"
                    day   = int(g[0]) if g[0].isdigit() else int(g[2])
                    month = MONTH_MAP[g[1].lower()]
                    year  = int(g[2]) if g[2].isdigit() else int(g[0])
                    dt = datetime(year, month, day, tzinfo=timezone.utc)
                else:
                    continue
                now = datetime.now(timezone.utc)
                if dt > now:   # only future dates are interesting
                    dates.append(dt)
            except (ValueError, IndexError):
                continue
    return sorted(dates)


def _infer_category_from_url_text(url: str, title: str, desc: str) -> str:
    text = (url + " " + title + " " + desc).lower()
    if "internship" in text or "intern" in text:
        return "internship"
    if "hackathon" in text or "hack" in text:
        return "hackathon"
    if "scholarship" in text or "fellowship" in text:
        return "scholarship"
    if "competition" in text or "contest" in text or "challenge" in text:
        return "coding_competition"
    if "workshop" in text or "bootcamp" in text:
        return "workshop"
    if "conference" in text or "summit" in text:
        return "conference"
    if "research" in text:
        return "research"
    return "other"


def process_user_submitted_url(url: str) -> RawOpportunity | None:
    """
    Attempt to extract opportunity info from a user-submitted URL.
    Returns RawOpportunity or None if the URL is unreachable / invalid.
    """
    # Basic URL sanity
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        logger.warning(f"Invalid URL submitted: {url}")
        return None

    try:
        resp = httpx.get(
            url,
            headers={"User-Agent": USER_AGENT},
            timeout=15.0,
            follow_redirects=True,
        )
        if resp.status_code != 200:
            logger.warning(f"URL returned {resp.status_code}: {url}")
            return None

        content_type = resp.headers.get("content-type", "")
        if "text/html" not in content_type:
            logger.warning(f"Non-HTML content at {url}: {content_type}")
            return None

        html  = resp.text
        title = _extract_title_from_html(html)
        desc  = _extract_description_from_html(html)

        if not title:
            title = parsed.netloc  # fallback to domain

        dates    = _extract_dates(html[:50_000])  # scan first 50KB
        reg_dl   = dates[0] if dates else None     # first future date = likely deadline

        category = _infer_category_from_url_text(url, title, desc)
        organizer = parsed.netloc.replace("www.", "")

        return RawOpportunity(
            title=title[:300],
            source_name="user_submitted",
            original_source_url=url,
            official_registration_url=url,
            organizer=organizer,
            description=desc,
            category=category,
            registration_deadline=reg_dl,
            verification_status="needs_review",
        )

    except httpx.TimeoutException:
        logger.warning(f"Timeout fetching user-submitted URL: {url}")
        return None
    except Exception as exc:
        logger.warning(f"Error processing user-submitted URL {url}: {exc}")
        return None
