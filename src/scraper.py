from __future__ import annotations

import re
import socket
import time
from urllib.parse import urlparse

from jobspy import scrape_jobs

JOB_BOARD_DOMAINS = {
    "indeed.com",
    "linkedin.com",
    "glassdoor.com",
    "ziprecruiter.com",
}


def extract_domain(url: str) -> str | None:
    if not url:
        return None
    try:
        parsed = urlparse(url)
        domain = parsed.netloc or parsed.path
        domain = domain.removeprefix("www.")
        if not domain:
            return None
        if any(domain.endswith(jb) for jb in JOB_BOARD_DOMAINS):
            return None
        return domain
    except Exception:
        return None


def company_name_to_domain(name: str) -> str | None:
    if not name:
        return None
    cleaned = re.sub(r"[^a-zA-Z0-9]", "", name).lower()
    return f"{cleaned}.com" if cleaned else None


def domain_exists(domain: str) -> bool:
    try:
        socket.getaddrinfo(domain, None)
        return True
    except socket.gaierror:
        return False


def _process_results(results, jobs: list[dict], seen_keys: set[str]) -> None:
    """Extract job dicts from a scrape_jobs DataFrame, dedup by company+title."""
    for _, row in results.iterrows():
        company = str(row.get("company", "")) if row.get("company") else ""
        job_url = str(row.get("job_url", "")) if row.get("job_url") else ""
        company_url = (
            str(row.get("company_url", "")) if row.get("company_url") else ""
        )
        description = str(row.get("description", "")) if row.get("description") else ""
        title = str(row.get("title", "")) if row.get("title") else ""

        if not company or not title:
            continue

        # Dedup within this scrape batch
        dedup_key = f"{company}|{title}"
        if dedup_key in seen_keys:
            continue
        seen_keys.add(dedup_key)

        domain = extract_domain(company_url)
        if not domain:
            guessed = company_name_to_domain(company)
            if guessed and domain_exists(guessed):
                domain = guessed
            else:
                continue

        jobs.append(
            {
                "title": title,
                "company": company,
                "description": description[:2000],
                "job_url": job_url,
                "company_domain": domain,
            }
        )


def scrape_job_listings(
    roles: list[str],
    locations: list[str],
    max_results_per_query: int = 50,
) -> list[dict]:
    """Scrape across multiple roles and locations, dedup by company+title."""
    jobs: list[dict] = []
    seen_keys: set[str] = set()
    total_queries = len(roles) * len(locations)
    query_num = 0

    for role in roles:
        for location in locations:
            query_num += 1
            print(
                f"[Scraper] ({query_num}/{total_queries}) "
                f"'{role}' in '{location}' (max {max_results_per_query})..."
            )

            try:
                results = scrape_jobs(
                    site_name=["indeed", "linkedin"],
                    search_term=role,
                    location=location,
                    results_wanted=max_results_per_query,
                    country_indeed="USA",
                )
                _process_results(results, jobs, seen_keys)
            except Exception as e:
                print(f"[Scraper] Query failed: {e}")

            # Avoid hammering job boards
            if query_num < total_queries:
                time.sleep(3)

    print(f"[Scraper] Found {len(jobs)} unique jobs across {total_queries} queries")
    return jobs
