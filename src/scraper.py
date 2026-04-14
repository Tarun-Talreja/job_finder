import re
import socket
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


def scrape_job_listings(
    role: str, location: str, max_results: int = 20
) -> list[dict]:
    print(f"[Scraper] Searching for '{role}' in '{location}' (max {max_results})...")

    results = scrape_jobs(
        site_name=["indeed", "linkedin"],
        search_term=role,
        location=location,
        results_wanted=max_results,
        country_indeed="USA",
    )

    jobs = []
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

        domain = extract_domain(company_url)
        if not domain:
            guessed = company_name_to_domain(company)
            if guessed and domain_exists(guessed):
                domain = guessed
            else:
                print(f"[Scraper] Skipping {company} — no valid domain found")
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

    print(f"[Scraper] Found {len(jobs)} jobs")
    return jobs
