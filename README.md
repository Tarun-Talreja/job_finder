# Job Finder — Cold Email Automation Pipeline

Scrape job listings from Indeed & LinkedIn, find recruiter emails via Hunter.io, generate personalized cold emails using Groq AI (free), and send them via Gmail.

## How It Works

```
Scrape Jobs (JobSpy) → Find Recruiter Emails (Hunter.io) → Generate Emails (Groq AI) → Send via Gmail
```

1. **Scraper** searches Indeed & LinkedIn across multiple roles and locations
2. **Hunter.io** looks up recruiter/HR contacts at each company (cached across runs)
3. **Groq AI** (Llama 3.3 70B) writes a personalized cold email referencing the role and your matching skills
4. **Gmail** sends the email via SMTP (or prints it in dry run mode)
5. **Deduplication** ensures you never process the same job twice across runs
6. All job URLs are exported to CSV so you can manually apply to ones without recruiter contacts

## Quick Start

### 1. Clone and install

```bash
git clone https://github.com/Tarun-Talreja/job_finder.git
cd job_finder

# Create and activate a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate        # macOS / Linux
# venv\Scripts\activate          # Windows

# Verify Python version (3.10+ required)
python --version

# Install dependencies
pip install -r requirements.txt
```

> **Troubleshooting:** If you see `TypeError: unsupported operand type(s) for |: 'type' and 'NoneType'`, your Python version is below 3.10. The `str | None` syntax requires Python 3.10+.
>
> **Fix:** Install Python 3.10+ and create the venv with it:
> ```bash
> # macOS
> brew install python@3.12
> python3.12 -m venv venv
> source venv/bin/activate
> pip install -r requirements.txt
>
> # Ubuntu/Debian
> sudo apt install python3.12 python3.12-venv
> python3.12 -m venv venv
> source venv/bin/activate
> pip install -r requirements.txt
>
> # Windows
> # Download Python 3.12 from https://www.python.org/downloads/
> py -3.12 -m venv venv
> venv\Scripts\activate
> pip install -r requirements.txt
> ```

### 2. Get your API keys

| Service | Free Tier | Get Key |
|---------|-----------|---------|
| **Hunter.io** | 25 searches/month | [Sign up](https://hunter.io/users/sign_up) → [API Keys](https://hunter.io/api-keys) |
| **Groq** | Free (rate limited) | [Sign up](https://console.groq.com/signup) → [API Keys](https://console.groq.com/keys) |
| **Gmail App Password** | Free | [Enable 2FA](https://myaccount.google.com/security) → [Create App Password](https://myaccount.google.com/apppasswords) |

### 3. Configure environment

```bash
cp .env.example .env
```

Edit `.env` with your keys and job search preferences.

### 4. Add your resume

Replace the contents of `resume.txt` with your actual resume or background summary. The AI uses this to personalize each email.

### 5. Run

```bash
python main.py
```

## Configuration

### Job Search (comma-separated for multiple)

```env
JOB_ROLES=Data Engineer,Software Engineer,DevOps Engineer
JOB_LOCATIONS=New York,San Francisco,Remote
JOB_MAX_RESULTS=50
```

With 3 roles x 3 locations x 50 results = up to **450 jobs** scraped per run (deduplicated).

### Rate Limits & Safety

```env
DRY_RUN=true              # Print emails instead of sending (default)
DAILY_SEND_LIMIT=100       # Max emails per day
GROQ_RPM_LIMIT=28          # Groq free tier: ~30 req/min
HUNTER_DAILY_LIMIT=25       # Hunter free tier: 25/month (see Scaling section)
```

## File Structure

```
├── main.py                  # Orchestrator — runs the full pipeline
├── src/
│   ├── config.py            # Loads and validates environment variables
│   ├── scraper.py           # Job scraping via JobSpy (Indeed + LinkedIn)
│   ├── hunter.py            # Recruiter email lookup via Hunter.io API
│   ├── email_generator.py   # Cold email generation via Groq AI
│   └── gmail_sender.py      # Send emails via Gmail SMTP
├── resume.txt               # Your resume (paste your background here)
├── requirements.txt         # Python dependencies
├── .env.example             # Environment variable template
└── logs/                    # Created automatically on first run
    ├── all_jobs.csv         # All scraped job URLs (for manual apply)
    ├── sent_emails.csv      # Log of every email sent/previewed
    ├── seen_jobs.txt        # Dedup tracker — prevents reprocessing
    └── hunter_cache.json    # Persistent Hunter.io cache across runs
```

## Features

- **Multi-role, multi-location** — search multiple job titles and cities in a single run
- **Dry run mode** (default) — preview emails before sending
- **Confirmation prompt** — asks before sending real emails
- **Daily send limit** — hard cap on emails per day (default: 100)
- **Groq rate limiting** — auto-throttles to stay within free tier RPM
- **Deduplication** — tracks seen jobs across runs, only processes new listings
- **Persistent Hunter cache** — domain results saved to disk, never re-queried across runs
- **DNS verification** — validates guessed company domains before using Hunter tokens
- **Job URL export** — CSV of all jobs for manual applications
- **SMTP retry** — retries once on Gmail send failure

## Running at Scale (100+ jobs/day)

### Schedule with cron

```bash
# Run 4 times daily at 8am, 12pm, 4pm, 8pm
0 8,12,16,20 * * * cd /path/to/job_finder && python main.py >> logs/cron.log 2>&1
```

### Scaling Hunter.io

The free tier gives 25 searches/month. For 100+ jobs/day:

| Option | Searches/month | Cost |
|--------|---------------|------|
| Free | 25 | $0 |
| Starter | 500 | $34/mo |
| Growth | 5,000 | $104/mo |

The persistent cache (`logs/hunter_cache.json`) means you only pay for **new** company domains. After the first week, most domains will be cached.

### Scaling Groq

Free tier allows ~30 requests/minute, ~14,400/day. The built-in rate limiter handles this automatically. For 100 emails/day you'll stay well within limits.

### Gmail Limits

Gmail allows 500 emails/day with app passwords. The `DAILY_SEND_LIMIT` defaults to 100 to stay safe.

## API Token Usage Per Run

| API | Usage | Notes |
|-----|-------|-------|
| **Hunter.io** | 1 call per new unique domain | Cached across runs — diminishes over time |
| **Groq** | 1 call per job with a contact | Free, auto-throttled to RPM limit |
| **Gmail** | 1 per email sent | 500/day hard limit, configurable soft limit |

## Requirements

- Python 3.10+
- Hunter.io account (free or paid)
- Groq account (free)
- Gmail account with app password enabled
