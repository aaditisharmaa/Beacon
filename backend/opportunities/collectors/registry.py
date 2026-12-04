"""
Source Registry
Defines all known collectors and initializes OpportunitySource records.
Import get_all_collectors() to get a list of ready-to-use adapter instances.
"""

import logging

from .devpost_collector import DevpostCollector
from .hackclub_collector import HackClubCollector
from .rss_collector import RSSCollector

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# RSS feeds that are publicly accessible and opportunity-relevant
# ---------------------------------------------------------------------------

RSS_FEEDS = [
    # GitHub Blog — open source events, programs like Google Summer of Code
    {
        "url":          "https://github.blog/feed/",
        "source_name":  "github_blog",
        "display_name": "GitHub Blog",
        "category":     "hackathon",
    },
    # Google Developers Blog
    {
        "url":          "https://developers.googleblog.com/feeds/posts/default",
        "source_name":  "google_developers",
        "display_name": "Google Developers Blog",
        "category":     "workshop",
    },
]


def get_all_collectors():
    """Return a list of all configured collector instances."""
    collectors = [
        DevpostCollector(),
        HackClubCollector(),
    ]

    for feed_cfg in RSS_FEEDS:
        collectors.append(RSSCollector(
            feed_url=feed_cfg["url"],
            source_name=feed_cfg["source_name"],
            display_name=feed_cfg["display_name"],
            default_category=feed_cfg.get("category", "other"),
        ))

    return collectors


def ensure_sources_in_db():
    """
    Idempotently create OpportunitySource records for every known collector.
    Call this from management commands or app ready signal.
    """
    from opportunities.models import OpportunitySource

    for collector in get_all_collectors():
        OpportunitySource.objects.get_or_create(
            name=collector.source_name,
            defaults={
                "display_name":        collector.display_name,
                "source_type":         collector.source_type,
                "base_url":            collector.base_url,
                "fetch_interval_hours": collector.fetch_interval_hours,
                "status":              "active",
            },
        )

    # User-submitted source
    OpportunitySource.objects.get_or_create(
        name="user_submitted",
        defaults={
            "display_name":  "User Submitted",
            "source_type":   "manual",
            "base_url":      "",
            "fetch_interval_hours": 0,
            "status":        "active",
        },
    )

    logger.info("OpportunitySource records synced")
