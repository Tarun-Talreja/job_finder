import csv
import os
from datetime import datetime, timezone

from src import config
from src.email_generator import generate_email
from src.gmail_sender import get_daily_send_count, log_sent_email, send_email
from src.hunter import find_emails_for_jobs
from src.scraper import scrape_job_listings

RESUME_PATH = "resume.txt"
JOBS_CSV = "logs/all_jobs.csv"
SEEN_FILE = "logs/seen_jobs.txt"


def load_resume() -> str:
    if not os.path.exists(RESUME_PATH):
        print("[Main] ERROR: resume.txt not found. Create it with your background.")
        return ""
    with open(RESUME_PATH) as f:
        content = f.read().strip()
    if not content or content.startswith("Paste your resume"):
        print("[Main] ERROR: resume.txt is still the placeholder. Add your real resume.")
        return ""
    return content


def _load_seen_jobs() -> set[str]:
    if not os.path.exists(SEEN_FILE):
        return set()
    with open(SEEN_FILE) as f:
        return {line.strip() for line in f if line.strip()}


def _mark_jobs_seen(jobs: list[dict]) -> None:
    os.makedirs("logs", exist_ok=True)
    with open(SEEN_FILE, "a") as f:
        for job in jobs:
            f.write(_job_key(job) + "\n")


def _job_key(job: dict) -> str:
    return f"{job['company']}|{job['title']}|{job['job_url']}"


def _export_jobs_csv(jobs: list[dict]) -> None:
    os.makedirs("logs", exist_ok=True)
    file_exists = os.path.exists(JOBS_CSV)
    with open(JOBS_CSV, "a", newline="") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(
                ["company", "title", "job_url", "company_domain", "scraped_at"]
            )
        timestamp = datetime.now(timezone.utc).isoformat()
        for job in jobs:
            writer.writerow([
                job["company"],
                job["title"],
                job["job_url"],
                job.get("company_domain", ""),
                timestamp,
            ])
    print(f"[Main] Appended {len(jobs)} job URLs to {JOBS_CSV}")


def _confirm_send(count: int) -> bool:
    print(f"\n>>> About to send {count} real emails. Type 'yes' to confirm: ", end="")
    try:
        return input().strip().lower() == "yes"
    except (EOFError, KeyboardInterrupt):
        return False


def run() -> None:
    print("=" * 60)
    print("Job Search + Cold Email Pipeline (Production)")
    print(f"Roles: {', '.join(config.JOB_ROLES)}")
    print(f"Locations: {', '.join(config.JOB_LOCATIONS)}")
    print(f"DRY_RUN: {config.DRY_RUN} | Daily limit: {config.DAILY_SEND_LIMIT}")
    print("=" * 60)

    config.validate()

    # Check daily send limit
    already_sent = get_daily_send_count()
    remaining = config.DAILY_SEND_LIMIT - already_sent
    if remaining <= 0 and not config.DRY_RUN:
        print(f"[Main] Daily send limit reached ({already_sent}/{config.DAILY_SEND_LIMIT}). Try tomorrow.")
        return
    if not config.DRY_RUN:
        print(f"[Main] {already_sent} emails sent today, {remaining} remaining")

    resume = load_resume()
    if not resume:
        return

    # Step 1: Scrape jobs across all role/location combos
    jobs = scrape_job_listings(
        config.JOB_ROLES, config.JOB_LOCATIONS, config.JOB_MAX_RESULTS
    )
    if not jobs:
        print("[Main] No jobs found. Try different search terms.")
        return

    # Dedup: filter out jobs we've already processed
    seen = _load_seen_jobs()
    new_jobs = [j for j in jobs if _job_key(j) not in seen]
    if not new_jobs:
        print(f"[Main] All {len(jobs)} jobs already seen. Try again later for new listings.")
        return
    print(f"[Main] {len(new_jobs)} new jobs (skipped {len(jobs) - len(new_jobs)} already seen)")

    # Export new jobs to CSV for manual apply
    _export_jobs_csv(new_jobs)

    # Mark as seen so next run skips them
    _mark_jobs_seen(new_jobs)

    # Step 2: Find recruiter emails
    jobs_with_contacts = find_emails_for_jobs(new_jobs)
    if not jobs_with_contacts:
        print("[Main] No recruiter emails found for any jobs.")
        print(f"[Main] All {len(new_jobs)} job URLs saved to {JOBS_CSV} — apply manually!")
        return

    # Step 3 & 4: Generate and send/print emails
    sent_count = 0
    confirmed = config.DRY_RUN  # Skip confirmation in dry run

    for i, job in enumerate(jobs_with_contacts):
        # Enforce daily limit
        if not config.DRY_RUN and sent_count >= remaining:
            print(f"[Main] Daily send limit reached. Stopping.")
            break

        contact = job["contact"]
        print(
            f"\n[Main] ({i + 1}/{len(jobs_with_contacts)}) "
            f"Generating email for {job['company']} - {job['title']}..."
        )

        email = generate_email(job, resume)
        if not email:
            print("[Main] Failed to generate email, skipping")
            continue

        to_email = contact["email"]

        if config.DRY_RUN:
            print(f"\n--- DRY RUN ---")
            print(f"To: {to_email}")
            print(f"Subject: {email['subject']}")
            print(f"Body:\n{email['body']}")
            print(f"--- END ---\n")
        else:
            if not confirmed:
                if not _confirm_send(min(len(jobs_with_contacts), remaining)):
                    print("[Main] Cancelled by user.")
                    return
                confirmed = True

            success = send_email(to_email, email["subject"], email["body"])
            if success:
                print(f"[Main] Sent to {to_email}")
                sent_count += 1
            else:
                print(f"[Main] Failed to send to {to_email}")

        log_sent_email(job["company"], job["title"], to_email, email["subject"])

    print(f"\n{'=' * 60}")
    if config.DRY_RUN:
        print(f"DRY RUN complete. {len(jobs_with_contacts)} emails previewed.")
        print("Set DRY_RUN=false in .env to send for real.")
    else:
        print(f"Done. {sent_count} emails sent today ({already_sent + sent_count} total).")
    print(f"Email log: logs/sent_emails.csv")
    print(f"All job URLs: {JOBS_CSV}")


if __name__ == "__main__":
    run()
