import os
import sys

from dotenv import load_dotenv

load_dotenv()

# API Keys
HUNTER_API_KEY = os.getenv("HUNTER_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GMAIL_USER = os.getenv("GMAIL_USER", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")

# Job search — supports multiple roles and locations (comma-separated)
JOB_ROLES = [
    r.strip()
    for r in os.getenv("JOB_ROLES", os.getenv("JOB_ROLE", "Software Engineer")).split(",")
    if r.strip()
]
JOB_LOCATIONS = [
    loc.strip()
    for loc in os.getenv("JOB_LOCATIONS", os.getenv("JOB_LOCATION", "United States")).split(",")
    if loc.strip()
]
JOB_MAX_RESULTS = int(os.getenv("JOB_MAX_RESULTS", "50"))

# Behavior
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"
DAILY_SEND_LIMIT = int(os.getenv("DAILY_SEND_LIMIT", "100"))
GROQ_RPM_LIMIT = int(os.getenv("GROQ_RPM_LIMIT", "28"))
HUNTER_DAILY_LIMIT = int(os.getenv("HUNTER_DAILY_LIMIT", "25"))

# Persistent cache for Hunter results (avoids re-querying across runs)
HUNTER_CACHE_FILE = os.getenv("HUNTER_CACHE_FILE", "logs/hunter_cache.json")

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
