import time

import requests

from src import config

RECRUITER_KEYWORDS = {"recruit", "talent", "hr", "people", "hiring"}
HUNTER_DOMAIN_URL = "https://api.hunter.io/v2/domain-search"

# Cache domain lookups so we never call Hunter twice for the same domain
_domain_cache: dict[str, dict | None] = {}


def _find_recruiter_for_domain(domain: str) -> dict | None:
    """Call Hunter domain search and find a recruiter. Results are cached."""
    if domain in _domain_cache:
        return _domain_cache[domain]

    try:
        resp = requests.get(
            HUNTER_DOMAIN_URL,
            params={"domain": domain, "api_key": config.HUNTER_API_KEY},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"API error: {e}... ", end="")
        _domain_cache[domain] = None
        return None

    emails = data.get("data", {}).get("emails", [])

    # Filter for recruiter/HR/talent titles
    recruiter_emails = [
        e for e in emails
        if any(kw in (e.get("position") or "").lower() for kw in RECRUITER_KEYWORDS)
    ]

    if not recruiter_emails:
        _domain_cache[domain] = None
        return None

    best = max(recruiter_emails, key=lambda e: e.get("confidence", 0))
    result = {
        "email": best.get("value"),
        "first_name": best.get("first_name", ""),
        "last_name": best.get("last_name", ""),
        "position": best.get("position", ""),
        "confidence": best.get("confidence", 0),
    }
    _domain_cache[domain] = result
    return result


def find_emails_for_jobs(jobs: list[dict]) -> list[dict]:
    # Deduplicate domains to minimize Hunter API calls
    unique_domains = {j["company_domain"] for j in jobs if j.get("company_domain")}
    print(
        f"[Hunter] {len(jobs)} jobs across {len(unique_domains)} unique domains "
        f"(max {len(unique_domains)} API calls)"
    )

    enriched = []
    domains_queried = 0
    for i, job in enumerate(jobs):
        domain = job.get("company_domain")
        if not domain:
            print(f"[Hunter] ({i + 1}/{len(jobs)}) {job['company']} — no domain, skipping")
            continue

        is_cached = domain in _domain_cache
        print(
            f"[Hunter] ({i + 1}/{len(jobs)}) {job['company']} ({domain})"
            f"{' [cached]' if is_cached else ''}... ",
            end="",
        )

        if not is_cached:
            domains_queried += 1
            # Rate limit only for actual API calls
            if domains_queried > 1:
                time.sleep(2)

        contact = _find_recruiter_for_domain(domain)
        if contact:
            print(
                f"found {contact['first_name']} {contact['last_name']} "
                f"({contact['position']}) -> {contact['email']}"
            )
            enriched.append({**job, "contact": contact})
        else:
            print("no recruiter found, skipping")

    print(
        f"\n[Hunter] Done. {domains_queried} API calls used. "
        f"Found contacts for {len(enriched)}/{len(jobs)} jobs."
    )
    return enriched
