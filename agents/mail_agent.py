"""
agents/mail_agent.py

Mail Agent responsibilities:
  1. Fetch recent emails from Gmail (real, via Gmail API - free & official)
  2. Classify each one as: IMPORTANT / NORMAL / SPAM  (LLM-powered,
     with a keyword-based fallback so it still works with no API key)
  3. Surface IMPORTANT mail as notifications on the dashboard
  4. Automatically move SPAM mail to Trash

Gmail setup (one-time, free):
  1. Go to https://console.cloud.google.com/ -> create a project
  2. Enable the "Gmail API"
  3. Create OAuth Client ID credentials (type: Desktop app)
  4. Download the JSON, save as credentials.json in the project root
  5. Set GMAIL_ENABLED=true in .env
  6. First run will open a browser to authorize -> creates token.json

Until that's set up, this agent runs in DEMO MODE using realistic
sample emails, so the rest of the app is fully clickable/testable.
"""
import base64
import json
from email.utils import parseaddr

from config import GMAIL_ENABLED, GMAIL_TOKEN_FILE, GMAIL_CREDENTIALS_FILE
from agents.llm_client import safe_ask

SPAM_KEYWORDS = [
    "win a prize", "click here now", "urgent action required", "you have won",
    "free money", "act now", "limited time offer", "verify your account",
    "crypto investment", "lottery", "congratulations you have been selected",
    "nigerian prince", "make money fast", "risk free", "100% free",
]

IMPORTANT_HINTS = [
    "deadline", "interview", "offer letter", "urgent", "action required",
    "meeting", "invoice", "payment due", "exam", "results", "important",
    "reminder", "confirmation", "otp", "verification code",
]

DEMO_EMAILS = [
    {
        "id": "demo1", "sender": "hr@techcorp-careers.com",
        "subject": "Interview Confirmation - Software Engineer Role",
        "snippet": "We'd like to confirm your interview scheduled for Thursday at 3 PM. Please bring...",
    },
    {
        "id": "demo2", "sender": "no-reply@promo-deals.biz",
        "subject": "CONGRATULATIONS! You have won a FREE iPhone - Click here now",
        "snippet": "You have been selected to win a free prize! Act now, limited time offer, click here...",
    },
    {
        "id": "demo3", "sender": "professor.smith@university.edu",
        "subject": "Assignment deadline extended to Friday",
        "snippet": "Hi all, due to requests, the deadline for the final project has been extended...",
    },
    {
        "id": "demo4", "sender": "newsletter@devweekly.com",
        "subject": "This week in tech: 10 new frameworks you should know",
        "snippet": "Here's your weekly roundup of the latest in web development...",
    },
    {
        "id": "demo5", "sender": "billing@cloudhost.com",
        "subject": "Payment due: Invoice #4521 - Action Required",
        "snippet": "Your invoice of $12.00 is due on the 20th. Please make payment to avoid...",
    },
    {
        "id": "demo6", "sender": "lottery-winner@free-cash-now.ru",
        "subject": "You have won the lottery - risk free claim your money",
        "snippet": "Dear winner, congratulations you have been selected for a cash prize, 100% free...",
    },
]


def _keyword_classify(subject: str, snippet: str) -> str:
    text = f"{subject} {snippet}".lower()
    if any(k in text for k in SPAM_KEYWORDS):
        return "SPAM"
    if any(k in text for k in IMPORTANT_HINTS):
        return "IMPORTANT"
    return "NORMAL"


def _llm_classify(sender: str, subject: str, snippet: str) -> str:
    system = (
        "You are an email triage assistant. Classify the email into exactly "
        "one word: IMPORTANT, NORMAL, or SPAM. SPAM = scams, phishing, fake "
        "prizes, suspicious links. IMPORTANT = deadlines, interviews, "
        "payments due, official notices, anything needing action. "
        "NORMAL = everything else (newsletters, casual updates). "
        "Reply with just the single word."
    )
    user = f"From: {sender}\nSubject: {subject}\nPreview: {snippet}"
    fallback = _keyword_classify(subject, snippet)
    label = safe_ask(system, user, fallback=fallback, max_tokens=5, temperature=0.0)
    label = label.strip().upper()
    if label not in ("IMPORTANT", "NORMAL", "SPAM"):
        label = fallback
    return label


def _get_gmail_service():
    """Lazily build an authenticated Gmail API client. Returns None if
    Gmail isn't configured/enabled, so callers fall back to demo mode."""
    if not GMAIL_ENABLED:
        return None
    try:
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build
        import os

        SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]
        creds = None
        if os.path.exists(GMAIL_TOKEN_FILE):
            creds = Credentials.from_authorized_user_file(GMAIL_TOKEN_FILE, SCOPES)
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(GMAIL_CREDENTIALS_FILE):
                    return None
                flow = InstalledAppFlow.from_client_secrets_file(
                    GMAIL_CREDENTIALS_FILE, SCOPES)
                creds = flow.run_local_server(port=0)
            with open(GMAIL_TOKEN_FILE, "w") as f:
                f.write(creds.to_json())
        return build("gmail", "v1", credentials=creds)
    except Exception:
        return None


def _fetch_real_emails(service, max_results=10):
    results = service.users().messages().list(
        userId="me", maxResults=max_results, labelIds=["INBOX"]
    ).execute()
    messages = results.get("messages", [])
    emails = []
    for m in messages:
        msg = service.users().messages().get(
            userId="me", id=m["id"], format="metadata",
            metadataHeaders=["From", "Subject"]
        ).execute()
        headers = {h["name"]: h["value"] for h in msg["payload"].get("headers", [])}
        emails.append({
            "id": m["id"],
            "sender": headers.get("From", "unknown"),
            "subject": headers.get("Subject", "(no subject)"),
            "snippet": msg.get("snippet", ""),
        })
    return emails


def analyze_inbox(max_results: int = 10, auto_delete_spam: bool = True) -> dict:
    """
    Main entry point. Fetches emails (real or demo), classifies each,
    deletes spam automatically, and returns a summary for the dashboard.
    """
    service = _get_gmail_service()
    live = service is not None

    if live:
        try:
            emails = _fetch_real_emails(service, max_results)
        except Exception:
            emails, live = DEMO_EMAILS, False
    else:
        emails = DEMO_EMAILS

    important, normal, spam = [], [], []
    for e in emails:
        label = _llm_classify(e["sender"], e["subject"], e["snippet"])
        e["label"] = label
        if label == "SPAM":
            spam.append(e)
        elif label == "IMPORTANT":
            important.append(e)
        else:
            normal.append(e)

    deleted = []
    if auto_delete_spam and spam:
        for e in spam:
            if live:
                try:
                    service.users().messages().trash(userId="me", id=e["id"]).execute()
                    deleted.append(e["id"])
                except Exception:
                    pass
            else:
                deleted.append(e["id"])  # demo mode: pretend it's deleted

    return {
        "mode": "live" if live else "demo",
        "total_scanned": len(emails),
        "important": important,
        "normal": normal,
        "spam": spam,
        "deleted_count": len(deleted),
        "notifications": [
            f"Important: \"{e['subject']}\" from {parseaddr(e['sender'])[1] or e['sender']}"
            for e in important
        ],
    }
