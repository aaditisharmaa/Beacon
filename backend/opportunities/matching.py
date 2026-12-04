"""
Personalized Matching Engine
Scores opportunities against a user's profile using a weighted model.

Weights (must sum to 100):
  skill_relevance   : 25%
  interest_relevance: 20%
  academic_eligibility: 20%
  career_relevance  : 15%
  growth_goals      : 10%
  location_mode     : 10%
"""

import logging
from typing import Optional

from users.models import Profile
from .models import Opportunity, OpportunityMatch

logger = logging.getLogger(__name__)

WEIGHTS = {
    "skill":        25,
    "interest":     20,
    "eligibility":  20,
    "career":       15,
    "growth":       10,
    "location":     10,
}

# Skills that commonly indicate growth intent (not existing mastery)
GROWTH_SKILL_SIGNALS = [
    "communication", "public speaking", "leadership", "writing", "presentation",
    "management", "teamwork", "networking", "research", "data analysis",
    "entrepreneurship", "marketing", "design thinking",
]


def _normalize_set(items: list) -> set:
    return {str(s).strip().lower() for s in items if s}


def _overlap_score(user_set: set, opp_set: set) -> tuple[int, list]:
    """Return (score 0-100, matched items)."""
    if not opp_set:
        return 50, []   # no requirement → neutral
    matched = sorted(user_set & opp_set)
    score   = min(100, int(len(matched) / max(len(opp_set), 1) * 100))
    return score, matched


def _eligibility_score(profile: Profile, opp: Opportunity) -> int:
    """Hard-filter logic: 0 if clearly ineligible, 100 if clearly eligible, 50 if unknown."""
    score = 100

    # Year check
    if opp.eligible_years:
        if profile.year not in opp.eligible_years:
            return 0        # hard disqualification

    # Degree check (loose — partial match ok)
    if opp.eligible_degrees:
        eligible_low = {d.lower() for d in opp.eligible_degrees}
        branch_low   = profile.branch.lower()
        if not any(d in branch_low or branch_low in d for d in eligible_low):
            score = 30      # soft mismatch — might still apply

    return score


def _career_score(profile: Profile, opp: Opportunity) -> int:
    """How well the opportunity aligns with the user's stated career goal."""
    if not profile.career_goal:
        return 50
    goal_words = _normalize_set(profile.career_goal.split())
    opp_text   = _normalize_set(
        (opp.title + " " + opp.description + " " + " ".join(opp.tags)).split()
    )
    if not opp_text:
        return 50
    matched = goal_words & opp_text
    return min(100, len(matched) * 15)   # each matching word = +15


def _growth_score(profile: Profile, opp: Opportunity) -> tuple[int, bool]:
    """
    Score opportunities outside current skills but matching growth areas.
    Returns (score, is_growth_match).
    """
    user_skills = _normalize_set(profile.skills)
    opp_skills  = _normalize_set(opp.required_skills + opp.tags)

    if not opp_skills:
        return 0, False

    # Growth match: user lacks some skills but wants to develop them
    missing = opp_skills - user_skills
    growth_relevant = missing & _normalize_set(GROWTH_SKILL_SIGNALS)

    is_growth = len(missing) > 0 and (
        # opportunity is in a growth-oriented category
        opp.category in ("workshop", "bootcamp", "conference", "volunteering",
                          "leadership", "public_speaking", "debate_mun") or
        len(growth_relevant) > 0
    )

    score = 50 if is_growth else 0
    return score, is_growth


def _location_score(profile: Profile, opp: Opportunity) -> int:
    """Prefer online opportunities for all users (broadest reach for students)."""
    if opp.mode == "online":
        return 100
    if opp.mode == "hybrid":
        return 70
    # offline — check country match
    loc_low = opp.location.lower()
    if "india" in loc_low or not loc_low:
        return 50
    return 20


def compute_match(profile: Profile, opp: Opportunity) -> dict:
    """
    Compute a full match record for one user–opportunity pair.
    Returns dict ready to store in OpportunityMatch.
    """
    user_skills    = _normalize_set(profile.skills)
    user_interests = _normalize_set(profile.interests)
    opp_skills     = _normalize_set(opp.required_skills + opp.skill_tags)
    opp_tags       = _normalize_set(opp.tags)

    skill_sc,    matched_skills    = _overlap_score(user_skills, opp_skills)
    interest_sc, matched_interests = _overlap_score(user_interests, opp_tags | opp_skills)
    eligibility_sc                 = _eligibility_score(profile, opp)
    career_sc                      = _career_score(profile, opp)
    growth_sc, is_growth           = _growth_score(profile, opp)
    location_sc                    = _location_score(profile, opp)

    # Hard disqualification
    if eligibility_sc == 0:
        total = 0
        reasons = ["You do not meet the eligibility criteria for this opportunity."]
    else:
        total = (
            skill_sc        * WEIGHTS["skill"]       +
            interest_sc     * WEIGHTS["interest"]    +
            eligibility_sc  * WEIGHTS["eligibility"] +
            career_sc       * WEIGHTS["career"]      +
            growth_sc       * WEIGHTS["growth"]      +
            location_sc     * WEIGHTS["location"]
        ) // 100
        reasons = _build_reasons(
            matched_skills, matched_interests,
            career_sc, growth_sc, is_growth, opp
        )

    return {
        "total_score":        total,
        "skill_score":        skill_sc,
        "interest_score":     interest_sc,
        "eligibility_score":  eligibility_sc,
        "career_score":       career_sc,
        "growth_score":       growth_sc,
        "location_score":     location_sc,
        "matched_skills":     matched_skills,
        "matched_interests":  matched_interests,
        "match_reasons":      reasons,
        "is_growth_match":    is_growth,
    }


def _build_reasons(
    matched_skills, matched_interests, career_sc, growth_sc, is_growth, opp
) -> list:
    reasons = []
    if matched_skills:
        reasons.append(f"Matches your skills: {', '.join(matched_skills[:4])}")
    if matched_interests:
        reasons.append(f"Aligns with your interests: {', '.join(matched_interests[:3])}")
    if career_sc >= 30:
        reasons.append("Relevant to your career goal")
    if is_growth:
        reasons.append("Good opportunity to develop new skills")
    if opp.mode == "online":
        reasons.append("Available online — no travel needed")
    if opp.is_paid:
        reasons.append("Paid opportunity")
    if opp.prize_details:
        reasons.append(f"Prize: {opp.prize_details[:80]}")
    return reasons[:5]


def refresh_matches_for_user(user) -> int:
    """
    Recompute OpportunityMatch for every active opportunity for `user`.
    Returns count of records upserted.
    """
    try:
        profile = user.profile
    except Exception:
        logger.warning(f"No profile for user {user.id}")
        return 0

    opps = Opportunity.objects.filter(is_active=True, registration_status__in=["open","closing","unknown","upcoming"])
    count = 0
    for opp in opps:
        scores = compute_match(profile, opp)
        OpportunityMatch.objects.update_or_create(
            user=user,
            opportunity=opp,
            defaults=scores,
        )
        count += 1

    logger.info(f"Refreshed {count} matches for user {user.id}")
    return count
