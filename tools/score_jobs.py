"""Relevance scoring for the WAT pipeline.

Scores each filtered job 0.0–1.0 based on keyword match, skill overlap,
client quality, budget attractiveness, and proposal competition.
Returns jobs sorted descending by score.
"""

import logging
import re

logger = logging.getLogger(__name__)

# Component weights (must sum to 1.0)
W_KEYWORD = 0.30
W_SKILL = 0.20
W_CLIENT = 0.25
W_BUDGET = 0.15
W_PROPOSALS = 0.10


def _tokenize(text):
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def _keyword_score(job, profile):
    """0.0–1.0: include-keyword hits in title (2x) + description (1x)."""
    include_kw = [k.lower() for k in (profile.get("keywords") or {}).get("include") or []]
    if not include_kw:
        return 0.5  # neutral when no keywords configured

    title_tokens = _tokenize(job.get("title", ""))
    desc_tokens = _tokenize(job.get("description", ""))

    hits = 0
    max_hits = len(include_kw) * 3  # title hit = 2, desc hit = 1
    for kw in include_kw:
        kw_tokens = _tokenize(kw)
        if kw_tokens.issubset(title_tokens):
            hits += 2
        elif kw_tokens.issubset(desc_tokens):
            hits += 1

    return min(hits / max_hits, 1.0) if max_hits > 0 else 0.5


def _skill_score(job, freelancer_profile):
    """0.0–1.0: Jaccard overlap between job skills and freelancer skills."""
    job_skills = {s.lower() for s in (job.get("skills") or [])}
    fl_skills = {s.lower() for s in (freelancer_profile.get("skills") or [])}
    if not job_skills or not fl_skills:
        return 0.5  # neutral when either side is empty
    union = job_skills | fl_skills
    intersection = job_skills & fl_skills
    return len(intersection) / len(union)


def _client_score(job):
    """0.0–1.0: composite of client quality signals."""
    client = job.get("client") or {}

    score = 0.0
    factors = 0

    # Payment verified
    if client.get("paymentVerified"):
        score += 1.0
    factors += 1

    # Feedback rating (0–5 scale → 0–1)
    feedback = client.get("totalFeedback")
    if feedback is not None:
        score += min(feedback / 5.0, 1.0)
        factors += 1

    # Total spent — tiered scoring
    spent = client.get("totalSpent")
    if spent is not None:
        if spent >= 10000:
            score += 1.0
        elif spent >= 1000:
            score += 0.7
        elif spent >= 100:
            score += 0.4
        else:
            score += 0.1
        factors += 1

    # Hire rate proxy: hires / reviews (capped at 1)
    hires = client.get("totalHires")
    reviews = client.get("totalReviews")
    if hires is not None and reviews and reviews > 0:
        score += min(hires / reviews, 1.0)
        factors += 1

    return score / factors if factors > 0 else 0.3


def _budget_score(job, profile):
    """0.0–1.0: how attractive the budget is relative to profile minimums."""
    budget = job.get("budget") or {}
    btype = (budget.get("type") or "").upper()
    budget_cfg = profile.get("budget") or {}

    if btype == "FIXED":
        amount = budget.get("amount")
        min_fixed = budget_cfg.get("min_fixed") or 100
        if amount is None:
            return 0.3
        ratio = amount / min_fixed
        return min(ratio / 5.0, 1.0)  # 5x floor = perfect score

    if btype == "HOURLY":
        min_h = budget.get("minHourly")
        max_h = budget.get("maxHourly")
        avg = None
        if min_h is not None and max_h is not None:
            avg = (min_h + max_h) / 2
        elif min_h is not None:
            avg = min_h
        elif max_h is not None:
            avg = max_h
        min_hourly = budget_cfg.get("min_hourly") or 20
        if avg is None:
            return 0.3
        ratio = avg / min_hourly
        return min(ratio / 3.0, 1.0)  # 3x floor = perfect score

    return 0.3  # unknown budget type


def _proposal_score(job):
    """0.0–1.0: fewer proposals = better opportunity (inverted)."""
    count = job.get("proposalCount")
    if count is None:
        return 0.5
    if count == 0:
        return 1.0
    # Exponential decay: 50 proposals → ~0.05
    import math
    return math.exp(-count / 15.0)


def score_jobs(filtered_jobs, freelancer_profile):
    """Score a list of filter_jobs output dicts and return sorted descending.

    Args:
        filtered_jobs: list of {"job": {...}, "matched_profile": {...}}
        freelancer_profile: dict from load_freelancer_profile()

    Returns:
        list of {"job": {...}, "matched_profile": {...}, "score": float}
        sorted by score descending.
    """
    scored = []
    for item in filtered_jobs:
        job = item["job"]
        profile = item["matched_profile"]
        job_id = job.get("id", "?")

        kw = _keyword_score(job, profile)
        sk = _skill_score(job, freelancer_profile)
        cl = _client_score(job)
        bu = _budget_score(job, profile)
        pr = _proposal_score(job)

        total = (
            W_KEYWORD * kw
            + W_SKILL * sk
            + W_CLIENT * cl
            + W_BUDGET * bu
            + W_PROPOSALS * pr
        )
        total = round(max(0.0, min(1.0, total)), 4)

        logger.debug(
            "Job %s scored %.3f (kw=%.2f sk=%.2f cl=%.2f bu=%.2f pr=%.2f)",
            job_id, total, kw, sk, cl, bu, pr,
        )

        scored.append({
            "job": job,
            "matched_profile": profile,
            "score": total,
            "score_breakdown": {"keyword": kw, "skill": sk, "client": cl, "budget": bu, "proposals": pr},
        })

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored
