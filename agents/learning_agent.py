"""
agents/learning_agent.py

Learning Agent responsibilities:
  - Serve a "fact / trivia of the day" from a free public API
    (uselessfacts.jsph.pl - no key required)
  - Act as a general-knowledge tutor: user asks "explain X" and gets
    a short, clear explanation (LLM-powered, with an offline fallback)
"""
import random
import requests
from agents.llm_client import safe_ask

FACT_API = "https://uselessfacts.jsph.pl/api/v2/facts/random?language=en"

OFFLINE_FACTS = [
    "Honey never spoils - archaeologists have found 3000-year-old honey in Egyptian tombs that's still edible.",
    "Octopuses have three hearts and blue blood.",
    "A day on Venus is longer than a year on Venus.",
    "Bananas are berries, but strawberries aren't.",
    "The Great Wall of China is not visible from space with the naked eye.",
    "Sharks existed before trees appeared on Earth.",
    "The shortest war in history lasted about 38 minutes (Britain vs Zanzibar, 1896).",
    "A group of flamingos is called a 'flamboyance'.",
]


def get_fact_of_the_day() -> dict:
    try:
        resp = requests.get(FACT_API, timeout=6)
        resp.raise_for_status()
        data = resp.json()
        return {"fact": data.get("text", random.choice(OFFLINE_FACTS)), "source": "live"}
    except Exception:
        return {"fact": random.choice(OFFLINE_FACTS), "source": "offline"}


def _fallback_explanation(topic: str) -> str:
    return (
        f"(Offline mode - add GROQ_API_KEY in .env for full AI explanations)\n\n"
        f"'{topic}' is your topic. In offline mode I can't generate a live "
        f"explanation, but here's how to explore it: search '{topic} explained "
        f"simply' or check a trusted source like Khan Academy, Wikipedia, or "
        f"a subject-specific YouTube channel. Once you add a free Groq API "
        f"key, this agent will explain any topic directly here."
    )


def explain_topic(topic: str, level: str = "simple") -> dict:
    """
    level: 'simple' (like explaining to a beginner) or 'detailed'
    """
    depth = "in simple terms, like explaining to a curious beginner" if level == "simple" \
        else "with more technical depth, assuming some background knowledge"
    system = (
        f"You are a friendly, knowledgeable tutor. Explain topics clearly "
        f"and concisely, {depth}. Use short paragraphs or bullet points. "
        f"Keep it under 200 words unless the topic truly needs more."
    )
    user = f"Explain: {topic}"
    fallback = _fallback_explanation(topic)
    explanation = safe_ask(system, user, fallback=fallback, max_tokens=400)
    return {"topic": topic, "explanation": explanation, "level": level}


def generate_quiz_question(topic: str = "general knowledge") -> dict:
    system = (
        "Generate exactly one multiple-choice trivia question with 4 options "
        "(A-D) and clearly mark the correct answer at the end as "
        "'Answer: X'. Keep it fun and not too obscure. Plain text only."
    )
    user = f"Topic: {topic}"
    fallback = (
        "Q: What is the capital of Japan?\n"
        "A) Seoul  B) Tokyo  C) Beijing  D) Bangkok\n"
        "Answer: B"
    )
    question = safe_ask(system, user, fallback=fallback, max_tokens=200, temperature=0.8)
    return {"topic": topic, "question": question}
