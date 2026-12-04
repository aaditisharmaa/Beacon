"""
Base adapter interface that every source collector must implement.
One failure in one adapter never crashes the pipeline.
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class RawOpportunity:
    """Normalized intermediate representation produced by every adapter."""
    title: str
    source_name: str
    original_source_url: str

    # Optional enriched fields
    organizer: str = ""
    description: str = ""
    short_desc: str = ""
    category: str = "other"
    subcategory: str = ""
    tags: list = field(default_factory=list)
    required_skills: list = field(default_factory=list)
    preferred_skills: list = field(default_factory=list)

    # Eligibility
    eligibility_text: str = ""
    eligible_degrees: list = field(default_factory=list)
    eligible_years: list = field(default_factory=list)
    eligible_locations: list = field(default_factory=list)

    # Logistics
    mode: str = "unknown"
    location: str = ""
    is_paid: Optional[bool] = None
    stipend: str = ""
    prize_details: str = ""

    # Dates — all Optional; never invent a deadline
    registration_open_date: Optional[datetime] = None
    registration_deadline: Optional[datetime] = None
    event_start_date: Optional[datetime] = None
    event_end_date: Optional[datetime] = None

    # URLs
    official_registration_url: str = ""

    # Verification
    verification_status: str = "needs_review"


class BaseCollector(ABC):
    """Every source adapter inherits from this class."""

    source_name: str = "unknown"
    display_name: str = "Unknown Source"
    source_type: str = "api"
    base_url: str = ""
    fetch_interval_hours: int = 6

    def collect(self) -> list[RawOpportunity]:
        """
        Public entry point. Wraps _fetch with error handling.
        Returns list of RawOpportunity. Never raises.
        """
        try:
            results = self._fetch()
            logger.info(f"[{self.source_name}] collected {len(results)} opportunities")
            return results
        except Exception as exc:
            logger.exception(f"[{self.source_name}] collection failed: {exc}")
            return []

    @abstractmethod
    def _fetch(self) -> list[RawOpportunity]:
        """Subclasses implement actual fetching here."""
        raise NotImplementedError
