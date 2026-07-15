"""
agents/planner_agent.py

Planner Agent responsibilities:
  - Keep a running list of the user's tasks (added via dashboard)
  - Given a self-reported "work pressure" level (low/medium/high) and
    the current task list, generate a realistic daily schedule
  - Persist tasks to a small JSON file so they survive restarts
"""
import json
import os
from datetime import datetime

from config import TASKS_FILE
from agents.llm_client import safe_ask

PRESSURE_BLOCKS = {
    "low": {"work_hours": 4, "breaks": "long", "tone": "relaxed, room for learning/rest"},
    "medium": {"work_hours": 6, "breaks": "normal", "tone": "steady, focused work blocks"},
    "high": {"work_hours": 9, "breaks": "short", "tone": "tight, deep-focus sprints, minimal context switching"},
}


def _load_tasks() -> list:
    if os.path.exists(TASKS_FILE):
        try:
            with open(TASKS_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return []
    return []


def _save_tasks(tasks: list):
    with open(TASKS_FILE, "w") as f:
        json.dump(tasks, f, indent=2)


def add_task(text: str, priority: str = "medium") -> list:
    tasks = _load_tasks()
    tasks.append({
        "text": text.strip(),
        "priority": priority,
        "added": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "done": False,
    })
    _save_tasks(tasks)
    return tasks


def toggle_task(index: int) -> list:
    tasks = _load_tasks()
    if 0 <= index < len(tasks):
        tasks[index]["done"] = not tasks[index]["done"]
        _save_tasks(tasks)
    return tasks


def delete_task(index: int) -> list:
    tasks = _load_tasks()
    if 0 <= index < len(tasks):
        tasks.pop(index)
        _save_tasks(tasks)
    return tasks


def get_tasks() -> list:
    return _load_tasks()


def _fallback_schedule(pressure: str, tasks: list) -> str:
    """Simple rule-based schedule used when no LLM key is configured."""
    cfg = PRESSURE_BLOCKS.get(pressure, PRESSURE_BLOCKS["medium"])
    pending = [t["text"] for t in tasks if not t.get("done")]
    lines = [f"Daily Plan ({pressure.upper()} pressure day - {cfg['tone']})", ""]
    lines.append("07:00 - Wake up & light morning routine")
    lines.append("07:30 - Breakfast")
    start = 9
    if not pending:
        pending = ["Deep work / catch-up block", "Review goals for the week"]
    slot_len = max(1, cfg["work_hours"] // max(1, len(pending)))
    hour = start
    for task in pending:
        end = hour + slot_len
        lines.append(f"{hour:02d}:00 - {end:02d}:00  {task}")
        hour = end
        if cfg["breaks"] != "long":
            lines.append(f"{end:02d}:00 - {end:02d}:15  Short break")
        else:
            lines.append(f"{end:02d}:00 - {end:02d}:30  Break")
    lines.append(f"{hour:02d}:30 - {hour+1:02d}:30  Learning Agent: general knowledge session")
    lines.append(f"{hour+1:02d}:30 onward - Wind down, dinner, rest")
    return "\n".join(lines)


def generate_daily_plan(pressure: str = "medium", extra_notes: str = "") -> dict:
    """
    pressure: 'low' | 'medium' | 'high'
    extra_notes: free text the user adds, e.g. "have a client call at 2pm"
    """
    pressure = pressure if pressure in PRESSURE_BLOCKS else "medium"
    tasks = _load_tasks()
    pending = [t for t in tasks if not t.get("done")]
    cfg = PRESSURE_BLOCKS[pressure]

    task_lines = "\n".join(f"- {t['text']} (priority: {t['priority']})" for t in pending) or "- (no tasks added yet)"

    system = (
        "You are a productivity planning assistant. Build a realistic, "
        "hour-by-hour daily schedule for the user given their reported "
        "work-pressure level and current task list. Keep it practical: "
        "include meals, short breaks, and one slot for general learning. "
        "Respect the target total work hours. Output plain text, "
        "one line per time block, no markdown."
    )
    user = (
        f"Work pressure today: {pressure} (~{cfg['work_hours']} focused work hours, "
        f"breaks should be {cfg['breaks']}).\n"
        f"Extra notes from user: {extra_notes or 'none'}\n"
        f"Current tasks:\n{task_lines}"
    )
    fallback = _fallback_schedule(pressure, tasks)
    plan_text = safe_ask(system, user, fallback=fallback, max_tokens=500)

    return {
        "pressure": pressure,
        "plan": plan_text,
        "pending_tasks": pending,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
