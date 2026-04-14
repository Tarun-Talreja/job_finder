# Job Finder — Cold Email Automation Pipeline

Scrape job listings from Indeed & LinkedIn, find recruiter emails via Hunter.io, generate personalized cold emails using Groq AI (free), and send them via Gmail.

## How It Works

```
Scrape Jobs (JobSpy) → Find Recruiter Emails (Hunter.io) → Generate Emails (Groq AI) → Send via Gmail
```

1. **Scraper** searches Indeed & LinkedIn for jobs matching your role and location
2. **Hunter.io** looks up recruiter/HR contacts at each company (cached per domain to save API tokens)
3. **Groq AI** (Llama 3.3 70B) writes a personalized cold email referencing the role and your matching skills
4. **Gmail** sends the email via SMTP (or prints it in dry run mode)
5. **Deduplication** ensures you never process the same job twice across runs
6. All job URLs are exported to CSV so you can manually apply to ones without recruiter contacts

## Setup

### 1. Clone and install

```bash
git clone https://github.com/yourusername/Job_finder.git
cd Job_finder
pip install -r requirements.txt
```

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

Edit `.env` with your keys:

```env
HUNTER_API_KEY=your_key_here
GROQ_API_KEY=your_key_here
GMAIL_USER=your_email@gmail.com
GMAIL_APP_PASSWORD=your_16_char_app_password
JOB_ROLE=Data Engineer
JOB_LOCATION=New York
JOB_MAX_RESULTS=20
DRY_RUN=true
```

### 4. Add your resume

Replace the contents of `resume.txt` with your actual resume or background summary. The AI uses this to personalize each email with your relevant skills.

### 5. Run

```bash
python main.py
```

The first run uses `DRY_RUN=true` by default — emails are printed to console, not sent. Review them, then set `DRY_RUN=false` in `.env` to go live. You'll get a confirmation prompt before any emails are actually sent.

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
    └── seen_jobs.txt        # Dedup tracker — prevents reprocessing
```

## Features

- **Dry run mode** (default) — preview emails before sending
- **Confirmation prompt** — asks before sending real emails
- **Deduplication** — tracks seen jobs across runs, only processes new listings
- **Domain caching** — Hunter.io is called once per unique company domain, not per job
- **DNS verification** — validates guessed company domains before using Hunter tokens
- **Job URL export** — CSV of all jobs for manual applications
- **Groq retry** — retries once on AI generation failure
- **Rate limiting** — 2-second delay between Hunter API calls

## Running Daily

Run it daily to catch new listings. The dedup system skips previously seen jobs:

```bash
# Run manually
python main.py

# Or schedule with cron (every day at 9 AM)
# crontab -e
# 0 9 * * * cd /path/to/Job_finder && python main.py >> logs/cron.log 2>&1
```

## API Token Usage

| API | Cost Per Run | Notes |
|-----|-------------|-------|
| **Hunter.io** | 1 call per unique company domain | Free tier = 25/month. Cached, so duplicates are free |
| **Groq** | 1 call per job with a recruiter contact | Free tier with rate limits |
| **Gmail** | 1 send per email | No cost, 500 emails/day limit |

## Requirements

- Python 3.10+
- Hunter.io account (free)
- Groq account (free)
- Gmail account with app password enabled
