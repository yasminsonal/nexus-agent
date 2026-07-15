"""
app.py - NEXUS main Flask application.

Routes are grouped by agent. Run with: python app.py
Then open http://localhost:5000
"""
from flask import Flask, render_template, request, jsonify
from config import FLASK_SECRET_KEY, PORT
from agents import mail_agent, planner_agent, resume_agent, learning_agent, meeting_agent, orchestrator
from agents.llm_client import is_live

app = Flask(__name__)
app.secret_key = FLASK_SECRET_KEY


@app.route("/")
def home():
    return render_template("index.html", llm_live=is_live())


# ---------------------------------------------------------------
# Dashboard / Orchestrator
# ---------------------------------------------------------------
@app.route("/api/digest")
def api_digest():
    pressure = request.args.get("pressure", "medium")
    return jsonify(orchestrator.daily_digest(pressure=pressure))


# ---------------------------------------------------------------
# Agent 1: Mail Agent
# ---------------------------------------------------------------
@app.route("/api/mail/analyze")
def api_mail_analyze():
    return jsonify(mail_agent.analyze_inbox())


# ---------------------------------------------------------------
# Agent 2: Planner Agent
# ---------------------------------------------------------------
@app.route("/api/planner/tasks", methods=["GET"])
def api_get_tasks():
    return jsonify(planner_agent.get_tasks())


@app.route("/api/planner/tasks", methods=["POST"])
def api_add_task():
    data = request.get_json(force=True)
    tasks = planner_agent.add_task(data.get("text", ""), data.get("priority", "medium"))
    return jsonify(tasks)


@app.route("/api/planner/tasks/<int:index>/toggle", methods=["POST"])
def api_toggle_task(index):
    return jsonify(planner_agent.toggle_task(index))


@app.route("/api/planner/tasks/<int:index>/delete", methods=["POST"])
def api_delete_task(index):
    return jsonify(planner_agent.delete_task(index))


@app.route("/api/planner/plan", methods=["POST"])
def api_generate_plan():
    data = request.get_json(force=True)
    plan = planner_agent.generate_daily_plan(
        pressure=data.get("pressure", "medium"),
        extra_notes=data.get("notes", ""),
    )
    return jsonify(plan)


# ---------------------------------------------------------------
# Agent 3: Resume Agent
# ---------------------------------------------------------------
@app.route("/api/resume/analyze", methods=["POST"])
def api_resume_analyze():
    job_description = request.form.get("job_description", "")
    file = request.files.get("resume")
    if not file:
        return jsonify({"error": "No resume file uploaded"}), 400
    text = resume_agent.extract_text(file.read(), file.filename)
    result = resume_agent.analyze_resume(text, job_description)
    return jsonify(result)


# ---------------------------------------------------------------
# Agent 4: Learning Agent
# ---------------------------------------------------------------
@app.route("/api/learning/fact")
def api_learning_fact():
    return jsonify(learning_agent.get_fact_of_the_day())


@app.route("/api/learning/explain", methods=["POST"])
def api_learning_explain():
    data = request.get_json(force=True)
    result = learning_agent.explain_topic(
        data.get("topic", ""), data.get("level", "simple")
    )
    return jsonify(result)


@app.route("/api/learning/quiz", methods=["POST"])
def api_learning_quiz():
    data = request.get_json(force=True)
    result = learning_agent.generate_quiz_question(data.get("topic", "general knowledge"))
    return jsonify(result)


# ---------------------------------------------------------------
# Agent 5: Meeting & Event Agent
# ---------------------------------------------------------------
@app.route("/api/meeting/summarize", methods=["POST"])
def api_meeting_summarize():
    data = request.get_json(force=True)
    return jsonify(meeting_agent.summarize_meeting(data.get("notes", "")))


@app.route("/api/meeting/checklist", methods=["POST"])
def api_meeting_checklist():
    data = request.get_json(force=True)
    result = meeting_agent.generate_event_checklist(
        data.get("event_type", "General Event"),
        int(data.get("days_left", 3)),
        data.get("notes", ""),
    )
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True, port=PORT)
