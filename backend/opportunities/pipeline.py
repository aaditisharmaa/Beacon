"""
Opportunity Discovery Pipeline
Phases 2 + 3: collect → validate → deduplicate → persist
"""

import hashlib
import logging
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from django.utils import timezone as dj_tz

from .collectors.base import RawOpportunity
from .models import Opportunity, OpportunityCollectionLog, OpportunitySource

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _normalize_url(url: str) -> str:
    """Strip query strings and trailing slashes for dedup comparisons."""
    if not url:
        return ""
    p = urlparse(url)
    return f"{p.scheme}://{p.netloc}{p.path}".rstrip("/").lower()


def _slug(text: str) -> str:
    """Very small slug for title-based dedup."""
    t = re.sub(r"[^a-z0-9 ]", "", text.lower())
    words = t.split()[:6]
    return " ".join(words)


def _fingerprint(raw: RawOpportunity) -> str:
    """
    Stable fingerprint for dedup.
    Uses normalized URL first; falls back to title+organizer hash.
    """
    url = _normalize_url(raw.original_source_url or raw.official_registration_url)
    if url:
        return hashlib.sha256(url.encode()).hexdigest()
    combined = f"{_slug(raw.title)}|{raw.organizer.lower()}"
    return hashlib.sha256(combined.encode()).hexdigest()


def _is_expired(raw: RawOpportunity) -> bool:
    """True if the most reliable deadline is in the past."""
    now = datetime.now(timezone.utc)
    dl  = raw.registration_deadline or raw.event_start_date
    if dl and dl.tzinfo is None:
        dl = dl.replace(tzinfo=timezone.utc)
    return bool(dl and dl < now)


def _validate(raw: RawOpportunity) -> tuple[bool, str]:
    """
    Returns (is_valid, reason_if_invalid).
    Hard rules — any failure means we skip the record.
    """
    if not raw.title or len(raw.title.strip()) < 3:
        return False, "title too short"

    url = raw.original_source_url or raw.official_registration_url
    if not url:
        return False, "no source URL"

    if _is_expired(raw):
        return False, "expired"

    return True, ""


def _compute_reg_status(raw: RawOpportunity) -> str:
    now = datetime.now(timezone.utc)

    def to_aware(dt):
        if dt and dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt

    dl = to_aware(raw.registration_deadline)

    if dl is None:
        return "unknown"

    diff_hours = (dl - now).total_seconds() / 3600
    if diff_hours < 0:
        return "expired"
    elif diff_hours <= 72:
        return "closing"
    else:
        return "open"


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

class OpportunityPipeline:

    def __init__(self, source: OpportunitySource):
        self.source = source

    def run(self, raw_items: list[RawOpportunity]) -> OpportunityCollectionLog:
        log = OpportunityCollectionLog.objects.create(source=self.source)
        new_count = updated_count = duplicate_count = expired_count = 0

        # Pre-load existing fingerprints from DB for fast dedup
        existing_fps = set(
            Opportunity.objects.filter(source_name=self.source.name)
            .values_list("original_source_url", flat=True)
        )
        existing_norm = {_normalize_url(u) for u in existing_fps if u}

        for raw in raw_items:
            valid, reason = _validate(raw)
            if not valid:
                if reason == "expired":
                    expired_count += 1
                continue

            fp_url = _normalize_url(raw.original_source_url or raw.official_registration_url)

            if fp_url and fp_url in existing_norm:
                duplicate_count += 1
                # Update reg_status and deadline on existing record
                try:
                    update_fields = {
                        "registration_status": _compute_reg_status(raw),
                        "updated_at": dj_tz.now(),
                    }
                    if raw.registration_deadline:
                        update_fields["registration_deadline"] = raw.registration_deadline
                        update_fields["deadline"] = raw.registration_deadline
                    Opportunity.objects.filter(
                        original_source_url__icontains=fp_url.split("://", 1)[-1]
                    ).update(**update_fields)
                    updated_count += 1
                except Exception:
                    pass
                continue

            try:
                self._persist(raw)
                existing_norm.add(fp_url)
                new_count += 1
            except Exception as exc:
                logger.warning(f"[pipeline] persist failed for '{raw.title}': {exc}")

        # Update source stats
        now = dj_tz.now()
        self.source.last_fetched_at   = now
        self.source.last_success_at   = now
        self.source.consecutive_errors = 0
        self.source.total_fetched     += len(raw_items)
        self.source.save(update_fields=[
            "last_fetched_at","last_success_at","consecutive_errors","total_fetched"
        ])

        log.finished_at     = now
        log.fetched_count   = len(raw_items)
        log.new_count       = new_count
        log.updated_count   = updated_count
        log.duplicate_count = duplicate_count
        log.expired_count   = expired_count
        log.success         = True
        log.save()

        logger.info(
            f"[{self.source.name}] new={new_count} updated={updated_count} "
            f"dup={duplicate_count} expired={expired_count}"
        )
        return log

    def _persist(self, raw: RawOpportunity):
        """Write a RawOpportunity to the database."""
        def to_aware(dt):
            if dt and dt.tzinfo is None:
                return dt.replace(tzinfo=timezone.utc)
            return dt

        # Map legacy `deadline` for backward compat
        dl = to_aware(raw.registration_deadline) or to_aware(raw.event_start_date)

        Opportunity.objects.create(
            title=raw.title[:300],
            organizer=raw.organizer[:200],
            description=raw.description[:5000],
            short_desc=raw.short_desc[:500] or raw.description[:500],
            category=raw.category,
            subcategory=raw.subcategory,
            tags=raw.tags,
            skill_tags=raw.required_skills,         # backward compat
            required_skills=raw.required_skills,
            preferred_skills=raw.preferred_skills,
            eligibility_text=raw.eligibility_text,
            eligible_degrees=raw.eligible_degrees,
            eligible_years=raw.eligible_years,
            eligible_locations=raw.eligible_locations,
            mode=raw.mode,
            location=raw.location,
            is_paid=raw.is_paid,
            stipend=raw.stipend,
            prize_details=raw.prize_details,
            registration_open_date=to_aware(raw.registration_open_date),
            registration_deadline=to_aware(raw.registration_deadline),
            event_start_date=to_aware(raw.event_start_date),
            event_end_date=to_aware(raw.event_end_date),
            deadline=dl,                            # backward compat
            official_registration_url=raw.official_registration_url[:1000],
            original_source_url=raw.original_source_url[:1000],
            source_name=raw.source_name,
            source=raw.source_name[:40],            # backward compat
            opportunity_source=self.source,
            verification_status=raw.verification_status,
            registration_status=_compute_reg_status(raw),
            is_active=True,
            kind=raw.category,                      # backward compat
        )


def run_all_collectors() -> dict:
    """
    Run every enabled collector through the pipeline.
    Returns summary dict.
    """
    from .collectors.registry import get_all_collectors, ensure_sources_in_db

    ensure_sources_in_db()

    collectors   = get_all_collectors()
    total_new    = 0
    source_logs  = {}

    for collector in collectors:
        try:
            source = OpportunitySource.objects.get(name=collector.source_name)
        except OpportunitySource.DoesNotExist:
            logger.warning(f"Source not found in DB: {collector.source_name}")
            continue

        if source.status != "active":
            logger.info(f"Skipping disabled source: {source.name}")
            continue

        raw_items = collector.collect()

        pipeline = OpportunityPipeline(source)
        log      = pipeline.run(raw_items)
        total_new += log.new_count
        source_logs[source.name] = {
            "new":       log.new_count,
            "updated":   log.updated_count,
            "duplicate": log.duplicate_count,
            "expired":   log.expired_count,
            "success":   log.success,
        }

    return {"total_new": total_new, "sources": source_logs}
