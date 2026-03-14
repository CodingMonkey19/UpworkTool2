"""Upwork URL builder for the WAT pipeline.

Constructs direct job URLs and search URLs from job data and filter params.
"""

from urllib.parse import urlencode, quote


UPWORK_BASE = "https://www.upwork.com"
JOB_DETAIL_PATH = "/jobs"
SEARCH_PATH = "/nx/search/jobs"


def build_job_url(job_id, ciphertext=None):
    """Return the canonical Upwork job URL for a given job id.

    Args:
        job_id: Upwork job id string (e.g. "~01234567890abcdef0")
        ciphertext: optional ciphertext slug (used in Upwork's newer URL format)

    Returns:
        str URL
    """
    if ciphertext:
        # Newer format: /jobs/<ciphertext>
        return f"{UPWORK_BASE}{JOB_DETAIL_PATH}/{quote(str(ciphertext), safe='~')}"
    # Fallback: /jobs/<job_id>
    return f"{UPWORK_BASE}{JOB_DETAIL_PATH}/{quote(str(job_id), safe='~')}"


def build_search_url(keywords, filters=None):
    """Return an Upwork job search URL with optional filters.

    Args:
        keywords: str or list of str — search terms
        filters: optional dict with any subset of:
            - "sort": str ("recency" | "relevance")
            - "per_page": int
            - "page": int
            - "budget_min": number
            - "budget_max": number
            - "hourly_rate_min": number
            - "hourly_rate_max": number
            - "duration_v3": str ("week" | "month" | "semester" | "ongoing")
            - "workload": str ("as_needed" | "part_time" | "full_time")
            - "experience_level": list of int (1=Entry, 2=Intermediate, 3=Expert)
            - "location_countries": list of str (ISO country codes)
            - "payment_verified": bool

    Returns:
        str URL
    """
    if isinstance(keywords, list):
        query_str = " ".join(keywords)
    else:
        query_str = str(keywords or "")

    params = {"q": query_str, "sort": "recency"}

    if filters:
        if "sort" in filters:
            params["sort"] = filters["sort"]
        if "per_page" in filters:
            params["per_page"] = str(filters["per_page"])
        if "page" in filters:
            params["page"] = str(filters["page"])
        if "budget_min" in filters:
            params["budget_min"] = str(int(filters["budget_min"]))
        if "budget_max" in filters:
            params["budget_max"] = str(int(filters["budget_max"]))
        if "hourly_rate_min" in filters:
            params["hourly_rate_min"] = str(int(filters["hourly_rate_min"]))
        if "hourly_rate_max" in filters:
            params["hourly_rate_max"] = str(int(filters["hourly_rate_max"]))
        if "duration_v3" in filters:
            params["duration_v3"] = filters["duration_v3"]
        if "workload" in filters:
            params["workload"] = filters["workload"]
        if "experience_level" in filters:
            levels = filters["experience_level"]
            if isinstance(levels, list):
                params["experience_level"] = ",".join(str(l) for l in levels)
            else:
                params["experience_level"] = str(levels)
        if "location_countries" in filters:
            countries = filters["location_countries"]
            if isinstance(countries, list):
                params["location_countries"] = ",".join(countries)
            else:
                params["location_countries"] = str(countries)
        if filters.get("payment_verified"):
            params["payment_verified"] = "1"

    return f"{UPWORK_BASE}{SEARCH_PATH}/?{urlencode(params)}"
