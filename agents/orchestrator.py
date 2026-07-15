"""
agents/orchestrator.py

The Orchestrator is NEXUS's coordination layer. It doesn't do any
task itself -- it calls the 5 specialist agents and combines their
output into a single "daily digest" for the dashboard home screen,
which is the core NEXUS idea: one place instead of five.
"""
from agents import mail_agent, planner_agent, learning_agent
from agents.llm_client import is_live


def daily_digest(pressure: str = "medium") -> dict:
    mail_summary = mail_agent.analyze_inbox(max_results=10, auto_delete_spam=True)
    plan = planner_agent.generate_daily_plan(pressure=pressure)
    fact = learning_agent.get_fact_of_the_day()

    notifications = list(mail_summary["notifications"])
    if mail_summary["deleted_count"]:
        notifications.append(
            f"Auto-deleted {mail_summary['deleted_count']} spam email(s)."
        )

    return {
        "llm_live": is_live(),
        "mail": mail_summary,
        "plan": plan,
        "fact": fact,
        "notifications": notifications,
    }
