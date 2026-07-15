   # NEXUS — Your Own Agent

A 5-agent Python system with one navy-blue/white dashboard. Built with
Flask, a free Groq LLM API, and the free Gmail API.

## The 5 agents

| # | Agent | What it does |
|---|-------|---------------|
| 1 | **Mail Agent** | Reads your inbox, flags important mail as notifications, auto-deletes spam |
| 2 | **Planner Agent** | Builds a daily schedule from your task list + reported work pressure (low/medium/high) |
| 3 | **Resume Agent** | Analyzes your resume (.pdf/.docx); tailors it against a job description if you give one |
| 4 | **Learning Agent** | Daily general-knowledge fact, quiz questions, and an "explain anything" tutor |
| 5 | **Meeting & Event Agent** | Summarizes meeting notes into key points + action items; builds prep checklists for events/hackathons |

An **Orchestrator** combines all 5 into one "Daily Digest" home screen.

## Quick start (works immediately, no API keys needed)

```bash
cd nexus-agent
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

Open **http://localhost:5000**. Every agent works out of the box in
**offline/demo mode** — the Mail Agent uses realistic sample emails,
and the other agents use rule-based fallbacks instead of AI text.
This means you can demo the whole system before setting up any keys.

## Turning on real AI (free, ~2 minutes)

1. Go to https://console.groq.com/keys and create a free account + API key.
2. Open `.env` and set:
   ```
   GROQ_API_KEY=your_key_here
   ```
3. Restart the app. The status pill in the top bar switches to
   "AI brain: live (Groq)", and every agent now uses real LLM
   reasoning (email classification, resume review, explanations,
   summaries, checklists) instead of the offline fallback text.

Groq's free tier is generous and needs no credit card — good for a
student project or a live demo.

## Turning on real Gmail access (optional, free)

By default the Mail Agent uses demo emails so you can show it working
immediately. To connect your real inbox:

1. Go to https://console.cloud.google.com/ and create a project.
2. In "APIs & Services" → "Library", enable the **Gmail API**.
3. In "APIs & Services" → "Credentials", create an **OAuth client ID**
   of type **Desktop app**.
4. Download the JSON file, rename it to `credentials.json`, and put
   it in the project root (next to `app.py`).
5. In `.env`, set `GMAIL_ENABLED=true`.
6. Run the app and click "Scan inbox now" — the first time, a browser
   window opens asking you to sign in and authorize NEXUS. After that,
   a `token.json` is saved so you won't need to log in again.

The Mail Agent only requests `gmail.modify` scope (needed to move
spam to Trash) — it never sends mail on your behalf.

## Project structure

```
nexus-agent/
├── app.py                    # Flask app, all routes
├── config.py                 # env/config loader
├── agents/
│   ├── llm_client.py         # shared Groq client + offline fallback
│   ├── mail_agent.py         # Agent 1
│   ├── planner_agent.py      # Agent 2
│   ├── resume_agent.py       # Agent 3
│   ├── learning_agent.py     # Agent 4
│   ├── meeting_agent.py      # Agent 5
│   └── orchestrator.py       # combines all 5 for the dashboard
├── templates/index.html      # dashboard UI (single page)
├── static/css/style.css      # navy blue & white theme
├── static/js/app.js          # frontend logic
├── data/                     # tasks.json gets created here
├── requirements.txt
└── .env.example
```

## Notes on the "5th agent"

Your brief asked for mail, planner, resume, and learning agents, plus
"anything else that's useful." I added a **Meeting & Event Agent**
because your original NEXUS slides already talk about meeting
summaries, event planning, and hackathon prep — this agent covers all
three and rounds the system out to a complete "manage my work life"
suite, which matches the pitch in your problem statement slide.

## Extending it further (good "Future Goal" talking points for your deck)

- Swap demo Mail Agent classification for a fine-tuned spam model
- Add push notifications (browser Notification API or a Telegram bot — both free)
- Deploy on Render/Railway free tier for a live demo link
- Add a login screen (Flask-Login) if multiple people will use it
- Mobile-friendly PWA wrapper
