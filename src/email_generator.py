from src import config

SYSTEM_PROMPT = """You are an expert cold email writer for job applications.
Write a short, personalized cold email (150 words max).
Return ONLY in this exact format:

SUBJECT: <subject line>
BODY:
<email body>

Rules:
- Reference the specific role and company by name
- Pick 1-2 skills from the resume that match the job description
- Be concise, confident, and professional
- No fluff or generic phrases
- End with a clear call to action"""


def generate_email(job: dict, resume: str) -> dict | None:
    from groq import Groq

    client = Groq(api_key=config.GROQ_API_KEY)

    contact = job.get("contact", {})
    first_name = contact.get("first_name", "")

    user_prompt = f"""Write a cold email for this job:

Role: {job['title']}
Company: {job['company']}
Job Description: {job['description'][:1000]}

Recipient: {first_name} {contact.get('last_name', '')} ({contact.get('position', '')})

My Resume/Background:
{resume[:2000]}"""

    for attempt in range(2):
        try:
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.7,
                max_tokens=500,
            )
            text = response.choices[0].message.content or ""
            return _parse_email(text)
        except Exception as e:
            if attempt == 0:
                print(f"[EmailGen] Groq failed, retrying: {e}")
            else:
                print(f"[EmailGen] Groq failed after retry: {e}")
                return None

    return None


def _parse_email(text: str) -> dict:
    subject = ""
    body = text

    if "SUBJECT:" in text:
        parts = text.split("BODY:", 1)
        subject_line = parts[0].replace("SUBJECT:", "").strip()
        subject = subject_line
        if len(parts) > 1:
            body = parts[1].strip()

    return {"subject": subject, "body": body}
