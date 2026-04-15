from __future__ import annotations

import json
import os
import time

import requests

from src import config

RECRUITER_KEYWORDS = {"recruit", "talent", "hr", "people", "hiring"}
HUNTER_DOMAIN_URL = "https://api.hunter.io/v2/domain-search"


def _load_persistent_cache() -> dict[str, dict | None]:
    """Load Hunter results from disk so we never re-query a domain across runs."""
    if not os.path.exists(config.HUNTER_CACHE_FILE):
        return {}
    try:
        with open(config.HUNTER_CACHE_FILE) as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def _save_persistent_cache(cache: dict[str, dict | None]) -> None:
    os.makedirs(os.path.dirname(config.HUNTER_CACHE_FILE), exist_ok=True)
    with open(config.HUNTER_CACHE_FILE, "w") as f:
        json.dump(cache, f, indent=2)


_domain_cache: dict[str, dict | None] = {}


def _find_recruiter_for_domain(domain: str) -> dict | None:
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
    # Load persistent cache from prior runs
    persistent = _load_persistent_cache()
    _domain_cache.update(persistent)

    unique_domains = {j["company_domain"] for j in jobs if j.get("company_domain")}
    cached_domains = unique_domains & set(_domain_cache.keys())
    new_domains = unique_domains - cached_domains

    print(
        f"[Hunter] {len(jobs)} jobs, {len(unique_domains)} unique domains "
        f"({len(cached_domains)} cached, {len(new_domains)} new)"
    )

    # Check daily limit
    if len(new_domains) > config.HUNTER_DAILY_LIMIT:
        print(
            f"[Hunter] WARNING: {len(new_domains)} new domains exceeds daily limit "
            f"of {config.HUNTER_DAILY_LIMIT}. Only querying first {config.HUNTER_DAILY_LIMIT}."
        )

    enriched = []
    api_calls = 0
    for i, job in enumerate(jobs):
        domain = job.get("company_domain")
        if not domain:
            continue

        is_cached = domain in _domain_cache
        print(
            f"[Hunter] ({i + 1}/{len(jobs)}) {job['company']} ({domain})"
            f"{' [cached]' if is_cached else ''}... ",
            end="",
        )

        if not is_cached:
            if api_calls >= config.HUNTER_DAILY_LIMIT:
                print("daily limit reached, skipping")
                continue
            api_calls += 1
            if api_calls > 1:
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

    # Save cache to disk for next run
    _save_persistent_cache(_domain_cache)

    print(
        f"\n[Hunter] Done. {api_calls} API calls used (limit: {config.HUNTER_DAILY_LIMIT}). "
        f"Found contacts for {len(enriched)}/{len(jobs)} jobs."
    )
    return enriched
