// ==========================================================
// NEXUS frontend — talks to the Flask API for all 5 agents
// ==========================================================

// ---------- Navigation ----------
const hubItems = document.querySelectorAll(".hub-item");
const views = document.querySelectorAll(".view");

hubItems.forEach(item => {
  item.addEventListener("click", () => {
    hubItems.forEach(i => i.classList.remove("active"));
    views.forEach(v => v.classList.remove("active"));
    item.classList.add("active");
    document.getElementById("view-" + item.dataset.view).classList.add("active");
  });
});

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str ?? "";
  return div.innerHTML;
}

async function postJSON(url, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  return res.json();
}

async function getJSON(url) {
  const res = await fetch(url);
  return res.json();
}

// ==========================================================
// HOME / DIGEST
// ==========================================================
let homePressure = "medium";

document.querySelectorAll("#view-home .pressure-toggle button").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("#view-home .pressure-toggle button").forEach(b => b.classList.remove("selected"));
    btn.classList.add("selected");
    homePressure = btn.dataset.pressure;
  });
});

async function loadDigest() {
  document.getElementById("digestNotifs").innerHTML = '<p class="loading">Agents working…</p>';
  document.getElementById("digestPlan").textContent = "Generating…";
  document.getElementById("digestPlan").classList.remove("empty");

  const data = await getJSON("/api/digest?pressure=" + homePressure);

  // Notifications
  const notifWrap = document.getElementById("digestNotifs");
  if (data.notifications && data.notifications.length) {
    notifWrap.innerHTML = "<ul class='notif-list'>" +
      data.notifications.map(n => `<li>${escapeHtml(n)}</li>`).join("") + "</ul>";
  } else {
    notifWrap.innerHTML = "<ul class='notif-list'><li class='empty'>No urgent notifications right now.</li></ul>";
  }

  // Tiles
  const tiles = document.getElementById("digestTiles");
  tiles.innerHTML = `
    <div class="digest-tile">
      <div class="label">MAIL AGENT</div>
      <div class="big">${data.mail.important.length}</div>
      <div>important · ${data.mail.deleted_count} spam auto-deleted</div>
    </div>
    <div class="digest-tile">
      <div class="label">PLANNER AGENT</div>
      <div class="big">${data.plan.pending_tasks.length}</div>
      <div>tasks pending today</div>
    </div>
    <div class="digest-tile">
      <div class="label">LEARNING AGENT</div>
      <div class="big">💡</div>
      <div>${escapeHtml(data.fact.fact).slice(0, 60)}…</div>
    </div>
  `;

  document.getElementById("digestPlan").textContent = data.plan.plan;
}

document.getElementById("refreshDigest").addEventListener("click", loadDigest);
loadDigest();

// ==========================================================
// 01 — MAIL AGENT
// ==========================================================
document.getElementById("scanMail").addEventListener("click", async () => {
  const wrap = document.getElementById("mailResults");
  wrap.innerHTML = '<p class="loading">Scanning inbox…</p>';
  const data = await getJSON("/api/mail/analyze");

  const all = [...data.important, ...data.spam, ...data.normal];
  let html = `<p class="hint">Mode: ${data.mode.toUpperCase()} · Scanned ${data.total_scanned} · Auto-deleted ${data.deleted_count} spam</p>`;
  html += all.map(e => `
    <div class="mail-item">
      <span class="mail-badge ${e.label}">${e.label}</span>
      <div class="mail-text">
        <div class="subject">${escapeHtml(e.subject)}</div>
        <div class="sender">${escapeHtml(e.sender)}</div>
      </div>
    </div>
  `).join("");
  wrap.innerHTML = html;
});

// ==========================================================
// 02 — PLANNER AGENT
// ==========================================================
async function refreshTasks() {
  const tasks = await getJSON("/api/planner/tasks");
  const wrap = document.getElementById("taskList");
  if (!tasks.length) {
    wrap.innerHTML = '<p class="loading">No tasks yet.</p>';
    return;
  }
  wrap.innerHTML = tasks.map((t, i) => `
    <div class="task-item ${t.done ? "done" : ""}">
      <input type="checkbox" ${t.done ? "checked" : ""} onchange="toggleTask(${i})">
      <span class="task-text">${escapeHtml(t.text)} <em style="color:#a3aec5;">(${t.priority})</em></span>
      <button class="danger" onclick="deleteTask(${i})">Remove</button>
    </div>
  `).join("");
}

async function toggleTask(i) {
  await postJSON(`/api/planner/tasks/${i}/toggle`, {});
  refreshTasks();
}
async function deleteTask(i) {
  await postJSON(`/api/planner/tasks/${i}/delete`, {});
  refreshTasks();
}
window.toggleTask = toggleTask;
window.deleteTask = deleteTask;

document.getElementById("addTaskBtn").addEventListener("click", async () => {
  const text = document.getElementById("taskInput").value.trim();
  const priority = document.getElementById("taskPriority").value;
  if (!text) return;
  await postJSON("/api/planner/tasks", { text, priority });
  document.getElementById("taskInput").value = "";
  refreshTasks();
});

let plannerPressure = "medium";
document.querySelectorAll("#plannerPressure button").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("#plannerPressure button").forEach(b => b.classList.remove("selected"));
    btn.classList.add("selected");
    plannerPressure = btn.dataset.pressure;
  });
});

document.getElementById("generatePlanBtn").addEventListener("click", async () => {
  const out = document.getElementById("plannerOutput");
  out.classList.remove("empty");
  out.textContent = "Generating your schedule…";
  const notes = document.getElementById("plannerNotes").value;
  const data = await postJSON("/api/planner/plan", { pressure: plannerPressure, notes });
  out.textContent = data.plan;
});

refreshTasks();

// ==========================================================
// 03 — RESUME AGENT
// ==========================================================
document.getElementById("analyzeResumeBtn").addEventListener("click", async () => {
  const fileInput = document.getElementById("resumeFile");
  const out = document.getElementById("resumeOutput");
  if (!fileInput.files.length) {
    out.classList.remove("empty");
    out.textContent = "Please choose a .pdf or .docx resume file first.";
    return;
  }
  out.classList.remove("empty");
  out.textContent = "Analyzing your resume…";

  const formData = new FormData();
  formData.append("resume", fileInput.files[0]);
  formData.append("job_description", document.getElementById("jobDesc").value);

  const res = await fetch("/api/resume/analyze", { method: "POST", body: formData });
  const data = await res.json();
  out.textContent = data.review || data.error || "Something went wrong.";
});

// ==========================================================
// 04 — LEARNING AGENT
// ==========================================================
document.getElementById("factBtn").addEventListener("click", async () => {
  const out = document.getElementById("factOutput");
  out.classList.remove("empty");
  out.textContent = "Fetching…";
  const data = await getJSON("/api/learning/fact");
  out.textContent = data.fact;
});

document.getElementById("quizBtn").addEventListener("click", async () => {
  const out = document.getElementById("quizOutput");
  out.classList.remove("empty");
  out.textContent = "Generating…";
  const topic = document.getElementById("quizTopic").value.trim() || "general knowledge";
  const data = await postJSON("/api/learning/quiz", { topic });
  out.textContent = data.question;
});

let explainLevel = "simple";
document.querySelectorAll("#view-learning .pressure-toggle button").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("#view-learning .pressure-toggle button").forEach(b => b.classList.remove("selected"));
    btn.classList.add("selected");
    explainLevel = btn.dataset.level;
  });
});

document.getElementById("explainBtn").addEventListener("click", async () => {
  const topic = document.getElementById("explainTopic").value.trim();
  const out = document.getElementById("explainOutput");
  if (!topic) {
    out.classList.remove("empty");
    out.textContent = "Type a topic first.";
    return;
  }
  out.classList.remove("empty");
  out.textContent = "Thinking…";
  const data = await postJSON("/api/learning/explain", { topic, level: explainLevel });
  out.textContent = data.explanation;
});

// ==========================================================
// 05 — MEETING & EVENT AGENT
// ==========================================================
document.getElementById("summarizeBtn").addEventListener("click", async () => {
  const notes = document.getElementById("meetingNotes").value.trim();
  const out = document.getElementById("meetingOutput");
  if (!notes) {
    out.classList.remove("empty");
    out.textContent = "Paste some meeting notes first.";
    return;
  }
  out.classList.remove("empty");
  out.textContent = "Summarizing…";
  const data = await postJSON("/api/meeting/summarize", { notes });
  out.textContent = data.summary;
});

document.getElementById("checklistBtn").addEventListener("click", async () => {
  const event_type = document.getElementById("eventType").value.trim() || "General Event";
  const days_left = document.getElementById("daysLeft").value.trim() || "3";
  const notes = document.getElementById("eventNotes").value.trim();
  const out = document.getElementById("checklistOutput");
  out.classList.remove("empty");
  out.textContent = "Building checklist…";
  const data = await postJSON("/api/meeting/checklist", { event_type, days_left, notes });
  out.textContent = data.checklist;
});
