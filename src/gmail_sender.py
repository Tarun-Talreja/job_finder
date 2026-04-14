import csv
import os
import smtplib
import time
from datetime import datetime, timezone
from email.mime.text import MIMEText

from src import config

LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "sent_emails.csv")


def send_email(to_email: str, subject: str, body: str) -> bool:
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = config.GMAIL_USER
    msg["To"] = to_email

    for attempt in range(2):
        try:
            with smtplib.SMTP("smtp.gmail.com", 587) as server:
                server.starttls()
                server.login(config.GMAIL_USER, config.GMAIL_APP_PASSWORD)
                server.send_message(msg)
            return True
        except Exception as e:
            if attempt == 0:
                print(f"[Gmail] Failed, retrying in 5s: {e}")
                time.sleep(5)
            else:
                print(f"[Gmail] Failed after retry: {e}")
                return False

    return False


def log_sent_email(
    company: str, role: str, email_address: str, subject: str
) -> None:
    os.makedirs(LOG_DIR, exist_ok=True)
    file_exists = os.path.exists(LOG_FILE)

    with open(LOG_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(
                ["timestamp", "company", "role", "email_address", "subject"]
            )
        writer.writerow(
            [
                datetime.now(timezone.utc).isoformat(),
                company,
                role,
                email_address,
                subject,
            ]
        )


def get_daily_send_count() -> int:
    """Count emails sent today (UTC) to enforce daily limit."""
    if not os.path.exists(LOG_FILE):
        return 0

    today = datetime.now(timezone.utc).date().isoformat()
    count = 0
    with open(LOG_FILE, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            ts = row.get("timestamp", "")
            if ts.startswith(today):
                count += 1
    return count
