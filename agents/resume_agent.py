"""
agents/resume_agent.py

Resume Agent responsibilities:
  - Extract text from an uploaded resume (.pdf or .docx)
  - Analyze it (ATS-style scoring, missing sections, weak phrasing)
  - Rewrite/tailor it against a target job description, if provided
"""
import io
from agents.llm_client import safe_ask


def extract_text(file_bytes: bytes, filename: str) -> str:
    filename = filename.lower()
    try:
        if filename.endswith(".pdf"):
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(file_bytes))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        elif filename.endswith(".docx"):
            import docx
            document = docx.Document(io.BytesIO(file_bytes))
            return "\n".join(p.text for p in document.paragraphs)
        else:
            return file_bytes.decode("utf-8", errors="ignore")
    except Exception as e:
        return f"[Could not parse file: {e}]"


def _fallback_analysis(resume_text: str) -> str:
    word_count = len(resume_text.split())
    has_email = "@" in resume_text
    has_phone = any(ch.isdigit() for ch in resume_text)
    sections = ["experience", "education", "skills", "project"]
    found = [s for s in sections if s.lower() in resume_text.lower()]
    missing = [s for s in sections if s not in found]

    lines = [
        "Resume Analysis (offline mode - add GROQ_API_KEY for deeper AI review)",
        "",
        f"- Word count: {word_count} ({'looks reasonable' if 200 < word_count < 900 else 'consider adjusting length'})",
        f"- Contact info detected: {'yes' if has_email else 'no email found - add one'}",
        f"- Sections found: {', '.join(found) if found else 'none clearly detected'}",
    ]
    if missing:
        lines.append(f"- Sections possibly missing: {', '.join(missing)}")
    lines.append("- Tip: lead bullet points with strong action verbs (Built, Led, Optimized, Reduced).")
    lines.append("- Tip: quantify results wherever possible (%, $, time saved, users impacted).")
    return "\n".join(lines)


def analyze_resume(resume_text: str, job_description: str = "") -> dict:
    """
    If job_description is provided, gives a tailored gap analysis.
    Otherwise gives a general resume review.
    """
    if job_description.strip():
        system = (
            "You are an expert resume reviewer and ATS specialist. Compare "
            "the resume against the target job description. Give: "
            "1) a match score out of 100, 2) key missing keywords/skills, "
            "3) 3-5 concrete bullet-point rewrites the user can paste in, "
            "4) one overall tip. Be concise and specific. Plain text, no markdown."
        )
        user = f"JOB DESCRIPTION:\n{job_description}\n\nRESUME:\n{resume_text}"
    else:
        system = (
            "You are an expert resume reviewer. Review this resume for "
            "clarity, impact, structure, and ATS-friendliness. Give: "
            "1) an overall score out of 100, 2) top 3 weaknesses, "
            "3) 3-5 concrete rewritten bullet-point examples, "
            "4) one overall tip. Be concise and specific. Plain text, no markdown."
        )
        user = f"RESUME:\n{resume_text}"

    fallback = _fallback_analysis(resume_text)
    review = safe_ask(system, user, fallback=fallback, max_tokens=700)

    return {
        "review": review,
        "tailored": bool(job_description.strip()),
    }
