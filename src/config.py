import os
import sys

from dotenv import load_dotenv

load_dotenv()

HUNTER_API_KEY = os.getenv("HUNTER_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GMAIL_USER = os.getenv("GMAIL_USER", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")
JOB_ROLE = os.getenv("JOB_ROLE", "Software Engineer")
JOB_LOCATION = os.getenv("JOB_LOCATION", "United States")
JOB_MAX_RESULTS = int(os.getenv("JOB_MAX_RESULTS", "20"))
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"

_REQUIRED = {
    "HUNTER_API_KEY": HUNTER_API_KEY,
    "GROQ_API_KEY": GROQ_API_KEY,
}

_REQUIRED_FOR_SEND = {
    "GMAIL_USER": GMAIL_USER,
    "GMAIL_APP_PASSWORD": GMAIL_APP_PASSWORD,
}


def validate() -> None:
    missing = [k for k, v in _REQUIRED.items() if not v]
    if missing:
        print(f"[Config] ERROR: Missing required env vars: {', '.join(missing)}")
        print("[Config] Copy .env.example to .env and fill in your API keys.")
        sys.exit(1)

    if not DRY_RUN:
        missing_send = [k for k, v in _REQUIRED_FOR_SEND.items() if not v]
        if missing_send:
            print(f"[Config] ERROR: DRY_RUN=false but missing: {', '.join(missing_send)}")
            print("[Config] Set Gmail credentials in .env to send emails.")
            sys.exit(1)
