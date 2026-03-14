"""Hard filter pass for the WAT pipeline.

Applies per-profile hard filters to a batch of validated job objects.
Returns jobs that pass at least one profile, with the matching profile attached.
Logs rejection reasons at DEBUG level.
"""

import logging

logger = logging.getLogger(__name__)


def _get_budget_value(job):
    """Return a comparable budget number from a job's budget object."""
    budget = job.get("budget") or {}
    btype = (budget.get("type") or "").upper()
    if btype == "FIXED":
        return budget.get("amount")
    if btype == "HOURLY":
        min_h = budget.get("minHourly")
        max_h = budget.get("maxHourly")
        if min_h is not None and max_h is not None:
            return (min_h + max_h) / 2
        return min_h or max_h
    return None


def _job_passes_profile(job, profile):
    """Return (passes: bool, reason: str) for a single profile check."""
    job_id = job.get("id", "?")

    # --- Budget floor ---
    budget_cfg = profile.get("budget") or {}
    budget_val = _get_budget_value(job)
    job_type = (job.get("budget") or {}).get("type", "").upper()

    if job_type == "FIXED":
        min_fixed = budget_cfg.get("min_fixed")
        if min_fixed is not None and (budget_val is None or budget_val < min_fixed):
            return False, f"fixed budget {budget_val} < min_fixed {min_fixed}"
        max_fixed = budget_cfg.get("max_fixed")
        if max_fixed is not None and budget_val is not None and budget_val > max_fixed:
            return False, f"fixed budget {budget_val} > max_fixed {max_fixed}"
    elif job_type == "HOURLY":
        min_hourly = budget_cfg.get("min_hourly")
        if min_hourly is not None and (budget_val is None or budget_val < min_hourly):
            return False, f"hourly rate {budget_val} < min_hourly {min_hourly}"
        max_hourly = budget_cfg.get("max_hourly")
        if max_hourly is not None and budget_val is not None and budget_val > max_hourly:
            return False, f"hourly rate {budget_val} > max_hourly {max_hourly}"

    # --- Experience level ---
    allowed_levels = profile.get("experience_levels") or []
    if allowed_levels:
        job_level = job.get("experienceLevel") or ""
        if job_level not in allowed_levels:
            return False, f"experience level '{job_level}' not in {allowed_levels}"

    # --- Excluded keywords ---
    exclude_kw = (profile.get("keywords") or {}).get("exclude") or []
    if exclude_kw:
        text = f"{job.get('title', '')} {job.get('description', '')}".lower()
        for kw in exclude_kw:
            if kw.lower() in text:
                return False, f"excluded keyword '{kw}' found in job text"

    # --- Location whitelist / blacklist ---
    location_cfg = profile.get("location") or {}
    job_country = ((job.get("client") or {}).get("location") or {}).get("country") or ""
    whitelist = [c.lower() for c in (location_cfg.get("whitelist") or [])]
    blacklist = [c.lower() for c in (location_cfg.get("blacklist") or [])]
    if whitelist and job_country.lower() not in whitelist:
        return False, f"client country '{job_country}' not in whitelist {whitelist}"
    if blacklist and job_country.lower() in blacklist:
        return False, f"client country '{job_country}' in blacklist {blacklist}"

    # --- Max proposal count ---
    max_proposals = profile.get("max_proposals")
    if max_proposals is not None:
        proposals = job.get("proposalCount")
        if proposals is not None and proposals > max_proposals:
            return False, f"proposalCount {proposals} > max_proposals {max_proposals}"

    # --- Payment verified ---
    if profile.get("require_payment_verified"):
        verified = (job.get("client") or {}).get("paymentVerified")
        if not verified:
            return False, "client payment not verified"

    return True, ""


def filter_jobs(jobs, profiles):
    """Apply hard filters across all profiles.

    A job passes if it satisfies at least one enabled profile.
    Returns list of dicts: {"job": job_dict, "matched_profile": profile_dict}.
    """
    results = []
    for job in jobs:
        job_id = job.get("id", "?")
        passed = False
        for profile in profiles:
            ok, reason = _job_passes_profile(job, profile)
            if ok:
                results.append({"job": job, "matched_profile": profile})
                passed = True
                break
            else:
                logger.debug("Job %s rejected by profile '%s': %s", job_id, profile.get("name"), reason)
        if not passed:
            logger.debug("Job %s failed all profiles — dropped", job_id)
    return results
