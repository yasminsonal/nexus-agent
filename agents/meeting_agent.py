"""
agents/meeting_agent.py

Meeting & Event Agent responsibilities:
  - Summarize raw meeting notes/transcripts into key points + action items
  - Generate a prep checklist for an upcoming event or hackathon
"""
from agents.llm_client import safe_ask


def _fallback_summary(notes: str) -> str:
    lines = [l.strip() for l in notes.splitlines() if l.strip()]
    preview = lines[:5] if lines else ["(no content provided)"]
    return (
        "Meeting Summary (offline mode - add GROQ_API_KEY for full AI summary)\n\n"
        "Key lines detected:\n- " + "\n- ".join(preview) +
        "\n\nAction items: review notes manually and list follow-ups."
    )


def summarize_meeting(notes: str) -> dict:
    system = (
        "You summarize meeting notes/transcripts. Output exactly: "
        "1) 'Key Points:' with 3-6 bullet points, "
        "2) 'Action Items:' with owner + task if identifiable, "
        "3) 'Decisions Made:' if any. Plain text, no markdown symbols."
    )
    user = f"Meeting notes:\n{notes}"
    fallback = _fallback_summary(notes)
    summary = safe_ask(system, user, fallback=fallback, max_tokens=500)
    return {"summary": summary}


def _fallback_event_checklist(event_type: str, days_left: int) -> str:
    base = [
        "Confirm venue/platform and timing",
        "Prepare/print required documents (ID, registration confirmation)",
        "Charge laptop and devices, pack charger",
        "Prepare pitch/README/slides if presenting",
        "Set reminders for key deadlines",
        "Plan travel/commute or test video call setup",
        "Get a good night's sleep before the event",
    ]
    if "hackathon" in event_type.lower():
        base.insert(1, "Form/confirm team and assign roles")
        base.insert(2, "Set up project repo and dev environment in advance")
        base.insert(3, "Prepare a rough problem statement / idea outline")
    header = f"Prep Checklist: {event_type} ({days_left} day(s) left)\n"
    return header + "\n".join(f"[ ] {item}" for item in base)


def generate_event_checklist(event_type: str, days_left: int = 3, notes: str = "") -> dict:
    system = (
        "You create a practical, prioritized prep checklist for an "
        "upcoming event. Tailor it to the event type and days remaining. "
        "Output as a checklist, one item per line starting with '[ ] '. "
        "8-12 items max, most time-sensitive items first."
    )
    user = (
        f"Event type: {event_type}\n"
        f"Days left: {days_left}\n"
        f"Extra context: {notes or 'none'}"
    )
    fallback = _fallback_event_checklist(event_type, days_left)
    checklist = safe_ask(system, user, fallback=fallback, max_tokens=400)
    return {"event_type": event_type, "days_left": days_left, "checklist": checklist}
