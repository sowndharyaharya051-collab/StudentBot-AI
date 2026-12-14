let currentUser = null;
let currentSessionId = null;
let allSessions = [];
let supportRowsCache = [];

// --- Theme ---
(function initTheme() {
    const saved = localStorage.getItem("theme") || "light";
    if (saved === "dark") document.documentElement.setAttribute("data-theme", "dark");
})();

function toggleTheme() {
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    const next = isDark ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("theme", next);
}

function toggleSidebar() {
    const sb = document.getElementById("sidebar");
    if (sb) sb.classList.toggle("collapsed");
}

function showToast(message, type = "info") {
    const container = document.getElementById("toastContainer");
    if (!container) return;
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 3500);
}

async function logout() {
    await fetch("/api/auth/logout", { method: "POST" });
    window.location.href = "/login.html";
}

async function checkAuth() {
    const res = await fetch("/api/auth/me");
    if (!res.ok) {
        window.location.href = "/login.html";
        return null;
    }
    const data = await res.json();
    currentUser = data.user;
    return currentUser;
}

// --- Chat Page Logic ---
async function initChatPage() {
    if (typeof lucide !== "undefined") lucide.createIcons();
    const user = await checkAuth();
    if (!user) return;

    document.getElementById("userName").textContent = user.full_name;
    document.getElementById("userRole").textContent = user.role;
    document.getElementById("userAvatar").textContent = (user.full_name || "U")[0].toUpperCase();

    if (user.role === "faculty") {
        document.getElementById("facultyUploadWrap").style.display = "block";
    }

    await loadSessions();

    const textarea = document.getElementById("chatInput");
    textarea.addEventListener("input", () => {
        textarea.style.height = "auto";
        textarea.style.height = Math.min(textarea.scrollHeight, 140) + "px";
    });
    textarea.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            document.getElementById("chatForm").dispatchEvent(new Event("submit"));
        }
    });

    document.getElementById("chatForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        const msg = textarea.value.trim();
        if (!msg) return;
        textarea.value = "";
        textarea.style.height = "auto";
        await sendMessage(msg);
    });

    // Drag-and-drop support
    const chatBox = document.getElementById("chatContainer");
    chatBox.addEventListener("dragover", (e) => {
        e.preventDefault();
        chatBox.classList.add("drag-over");
    });
    chatBox.addEventListener("dragleave", () => chatBox.classList.remove("drag-over"));
    chatBox.addEventListener("drop", async (e) => {
        e.preventDefault();
        chatBox.classList.remove("drag-over");
        if (e.dataTransfer.files.length > 0) {
            await handleChatFileSelect(e.dataTransfer.files[0]);
        }
    });
}

async function loadSessions() {
    const res = await fetch("/api/chat/sessions");
    const data = await res.json();
    allSessions = data.sessions || [];
    renderSessions(allSessions);
}

function renderSessions(sessions) {
    const list = document.getElementById("historyList");
    if (!list) return;
    list.innerHTML = "";
    sessions.forEach((s) => {
        const div = document.createElement("div");
        div.className = "history-item" + (s.id === currentSessionId ? " active" : "");
        div.innerHTML = `<i data-lucide="message-circle" size="14"></i><span>${s.title}</span>`;
        div.onclick = () => loadSessionMessages(s.id);
        list.appendChild(div);
    });
    if (typeof lucide !== "undefined") lucide.createIcons();
}

function filterHistory(query) {
    const q = (query || "").toLowerCase();
    renderSessions(allSessions.filter((s) => s.title.toLowerCase().includes(q)));
}

async function loadSessionMessages(sessionId) {
    currentSessionId = sessionId;
    const res = await fetch(`/api/chat/sessions/${sessionId}`);
    const data = await res.json();
    const container = document.getElementById("chatContainer");
    container.innerHTML = "";
    (data.messages || []).forEach((m) => {
        appendMessage(m.sender, m.message, m.metadata);
    });
    renderSessions(allSessions);
}

function newChat() {
    currentSessionId = null;
    clearAttachedFile();
    const container = document.getElementById("chatContainer");
    container.innerHTML = `
        <div id="welcomeBox" class="welcome-container">
            <h1>New Conversation</h1>
            <p>Ask about attendance, internal marks, predictions, or drop a CSV, Excel, PDF, TXT, or DOCX file.</p>
        </div>
    `;
    renderSessions(allSessions);
}

function sendSuggestion(text) {
    sendMessage(text);
}

async function sendMessage(text) {
    const welcome = document.getElementById("welcomeBox");
    if (welcome) welcome.remove();

    appendMessage("user", text);
    const sendBtn = document.getElementById("sendBtn");
    sendBtn.disabled = true;

    const loadingRow = appendLoadingRow();

    try {
        const res = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: text, session_id: currentSessionId })
        });
        const data = await res.json();
        loadingRow.remove();
        if (data.success) {
            currentSessionId = data.session_id;
            appendMessage("bot", data.reply, { sources: data.sources, chart_data: data.chart_data });
            await loadSessions();
        } else {
            appendMessage("bot", `**Error:** ${data.error || "Something went wrong."}`);
        }
    } catch {
        loadingRow.remove();
        appendMessage("bot", "**Network Error:** Unable to reach the server.");
    } finally {
        sendBtn.disabled = false;
    }
}

function appendLoadingRow() {
    const container = document.getElementById("chatContainer");
    const row = document.createElement("div");
    row.className = "msg-row bot";
    row.innerHTML = `
        <div class="msg-avatar bot"><i data-lucide="bot" size="16"></i></div>
        <div class="msg-bubble" style="color:var(--text-secondary);">Thinking...</div>
    `;
    container.appendChild(row);
    container.scrollTop = container.scrollHeight;
    if (typeof lucide !== "undefined") lucide.createIcons();
    return row;
}

function appendMessage(sender, text, metadata = null) {
    const container = document.getElementById("chatContainer");
    const row = document.createElement("div");
    row.className = `msg-row ${sender}`;

    const avatar = document.createElement("div");
    avatar.className = `msg-avatar ${sender}`;
    avatar.innerHTML = `<i data-lucide="${sender === 'bot' ? 'bot' : 'user'}" size="16"></i>`;

    const bubble = document.createElement("div");
    bubble.className = "msg-bubble";

    if (sender === "bot" && typeof marked !== "undefined") {
        bubble.innerHTML = marked.parse(text);
        if (typeof hljs !== "undefined") {
            bubble.querySelectorAll("pre code").forEach((el) => hljs.highlightElement(el));
        }
    } else {
        bubble.textContent = text;
    }

    if (metadata && metadata.chart_data && typeof Chart !== "undefined") {
        const wrap = document.createElement("div");
        wrap.className = "chart-box";
        const canvas = document.createElement("canvas");
        wrap.appendChild(canvas);
        bubble.appendChild(wrap);
        new Chart(canvas, {
            type: metadata.chart_data.type || "bar",
            data: {
                labels: metadata.chart_data.labels,
                datasets: [{
                    label: metadata.chart_data.title,
                    data: metadata.chart_data.values,
                    backgroundColor: "rgba(79, 70, 229, 0.75)",
                    borderRadius: 6
                }]
            },
            options: { responsive: true, scales: { y: { beginAtZero: true, max: 100 } } }
        });
    }

    if (sender === "bot") {
        const actions = document.createElement("div");
        actions.className = "msg-actions";

        const copyBtn = document.createElement("button");
        copyBtn.className = "btn btn-ghost btn-sm";
        copyBtn.innerHTML = `<i data-lucide="copy" size="13"></i> Copy`;
        copyBtn.onclick = () => {
            navigator.clipboard.writeText(text);
            showToast("Response copied to clipboard", "success");
        };
        actions.appendChild(copyBtn);

        if (metadata && metadata.sources && metadata.sources.length > 0) {
            const unique = [...new Set(metadata.sources.map((s) => `${s.source} (${s.page})`))];
            const srcSpan = document.createElement("span");
            srcSpan.textContent = "Sources: " + unique.join(", ");
            actions.appendChild(srcSpan);
        }
        bubble.appendChild(actions);
    }

    row.appendChild(avatar);
    row.appendChild(bubble);
    container.appendChild(row);
    container.scrollTop = container.scrollHeight;
    if (typeof lucide !== "undefined") lucide.createIcons();
}

async function handleChatFileSelect(file) {
    if (!file) return;
    const previewBar = document.getElementById("filePreviewBar");
    const previewText = document.getElementById("filePreviewText");
    previewBar.style.display = "flex";
    previewText.textContent = `Uploading ${file.name}...`;

    const formData = new FormData();
    formData.append("file", file);
    if (currentSessionId) formData.append("session_id", currentSessionId);

    try {
        const res = await fetch("/api/chat/upload", { method: "POST", body: formData });
        const data = await res.json();
        if (data.success) {
            currentSessionId = data.session_id;
            const info = data.file_type === "structured"
                ? `${data.preview.row_count} rows, ${data.preview.columns.length} cols`
                : `${data.preview.chunk_count} chunks indexed`;
            previewText.textContent = `${data.original_name} (${info})`;
            showToast(`Attached ${data.original_name}`, "success");
            await loadSessions();
        } else {
            previewText.textContent = `Upload failed: ${data.error}`;
            showToast(data.error || "Upload failed", "error");
        }
    } catch {
        previewText.textContent = "Network error while uploading file.";
        showToast("Network error while uploading file.", "error");
    }
}

function clearAttachedFile() {
    const bar = document.getElementById("filePreviewBar");
    if (bar) bar.style.display = "none";
    const txt = document.getElementById("filePreviewText");
    if (txt) txt.textContent = "";
    const inp = document.getElementById("chatFileInput");
    if (inp) inp.value = "";
}

async function uploadDocument() {
    const input = document.getElementById("docFileInput");
    if (!input.files.length) return;
    const formData = new FormData();
    formData.append("file", input.files[0]);

    const res = await fetch("/api/documents/upload", { method: "POST", body: formData });
    const data = await res.json();
    showToast(data.success ? data.message : `Upload failed: ${data.error}`, data.success ? "success" : "error");
    input.value = "";
}

// --- Dashboard Page Logic ---
async function initDashboardPage() {
    if (typeof lucide !== "undefined") lucide.createIcons();
    const user = await checkAuth();
    if (!user) return;
    document.getElementById("dashRoleBadge").textContent = `${user.full_name} · ${user.role}`;

    if (user.role === "faculty") {
        await loadFacultyDashboard();
    } else {
        await loadStudentDashboard(user.register_number);
    }
}

async function loadFacultyDashboard() {
    document.getElementById("facultyPanels").style.display = "block";
    const res = await fetch("/api/analysis/class");
    const data = await res.json();
    const a = data.analytics;

    document.getElementById("statsGrid").innerHTML = `
        <div class="stat-card"><div class="stat-label">Total Students</div><div class="stat-value">${a.total_students}</div></div>
        <div class="stat-card"><div class="stat-label">Average Attendance</div><div class="stat-value">${a.average_attendance}%</div></div>
        <div class="stat-card"><div class="stat-label">Average Internal Marks</div><div class="stat-value">${a.average_internal_marks}</div></div>
        <div class="stat-card"><div class="stat-label">Students Needing Support</div><div class="stat-value">${a.students_needing_support.length}</div></div>
    `;

    new Chart(document.getElementById("chart1"), {
        type: "bar",
        data: {
            labels: a.subject_performance.map((s) => s.subject),
            datasets: [{ label: "Average Marks", data: a.subject_performance.map((s) => s.average), backgroundColor: "rgba(79, 70, 229, 0.78)", borderRadius: 6 }]
        },
        options: { scales: { y: { beginAtZero: true, max: 100 } } }
    });

    document.getElementById("chart2Title").textContent = "Attendance Trend (%)";
    new Chart(document.getElementById("chart2"), {
        type: "line",
        data: {
            labels: a.attendance_trends.map((t) => t.date),
            datasets: [{ label: "Attendance %", data: a.attendance_trends.map((t) => t.percentage), borderColor: "#16A34A", tension: 0.25 }]
        },
        options: { scales: { y: { beginAtZero: true, max: 100 } } }
    });

    supportRowsCache = a.students_needing_support || [];
    renderSupportTable(supportRowsCache);
    await loadPendingRegistrations();
    await loadKnowledgeBase();

    document.getElementById("addStudentForm").onsubmit = async (e) => {
        e.preventDefault();
        const r = await fetch("/api/students", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                name: document.getElementById("stName").value,
                register_number: document.getElementById("stReg").value,
                department: document.getElementById("stDept").value,
                year: document.getElementById("stYear").value
            })
        });
        const d = await r.json();
        showToast(d.success ? d.message : d.error, d.success ? "success" : "error");
        if (d.success) e.target.reset();
    };

    document.getElementById("attForm").onsubmit = async (e) => {
        e.preventDefault();
        const r = await fetch("/api/attendance", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                register_number: document.getElementById("attReg").value,
                subject: document.getElementById("attSubj").value,
                date: document.getElementById("attDate").value,
                status: document.getElementById("attStatus").value
            })
        });
        const d = await r.json();
        showToast(d.success ? d.message : d.error, d.success ? "success" : "error");
    };

    document.getElementById("marksForm").onsubmit = async (e) => {
        e.preventDefault();
        const r = await fetch("/api/marks", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                register_number: document.getElementById("mkReg").value,
                subject: document.getElementById("mkSubj").value,
                internal_mark: document.getElementById("mkScore").value
            })
        });
        const d = await r.json();
        showToast(d.success ? d.message : d.error, d.success ? "success" : "error");
    };
}

function renderSupportTable(rows) {
    const tbody = document.getElementById("supportTableBody");
    tbody.innerHTML = rows.map((s) => `
        <tr><td>${s.register_number}</td><td>${s.name}</td><td>${s.department || "-"}</td><td>${s.reasons.join("; ")}</td></tr>
    `).join("") || "<tr><td colspan='4' style='color:var(--text-secondary);'>No students flagged.</td></tr>";
}

function filterSupportTable(query) {
    const q = (query || "").toLowerCase();
    renderSupportTable(supportRowsCache.filter((s) =>
        s.name.toLowerCase().includes(q) || s.register_number.toLowerCase().includes(q)
    ));
}

async function loadKnowledgeBase() {
    const res = await fetch("/api/knowledge-base");
    if (!res.ok) return;
    const data = await res.json();
    const tbody = document.getElementById("kbTableBody");
    if (!tbody) return;
    tbody.innerHTML = (data.files || []).map((f) => `
        <tr>
            <td>${f.filename}</td>
            <td>${f.file_type}</td>
            <td>${f.status}</td>
            <td>${f.chunk_count}</td>
            <td>${f.updated_at || "-"}</td>
        </tr>
    `).join("") || "<tr><td colspan='5' style='color:var(--text-secondary);'>No files in documents/knowledge_base/ yet.</td></tr>";
}

async function syncKnowledgeBase() {
    const res = await fetch("/api/knowledge-base/sync", { method: "POST" });
    const data = await res.json();
    if (data.success) {
        const s = data.summary;
        showToast(`Synced: ${s.added} added, ${s.updated} updated, ${s.deleted} deleted, ${s.unchanged} unchanged`, "success");
        await loadKnowledgeBase();
    } else {
        showToast(data.error || "Sync failed.", "error");
    }
}

async function loadPendingRegistrations() {
    const res = await fetch("/api/auth/pending");
    if (!res.ok) return;
    const data = await res.json();
    const tbody = document.getElementById("pendingTableBody");
    if (!tbody) return;
    tbody.innerHTML = (data.pending || []).map((u) => `
        <tr>
            <td>${u.username}</td>
            <td>${u.full_name}</td>
            <td>${u.register_number}</td>
            <td>${u.department || "-"} / Y${u.year || "-"} / S${u.semester || "-"}</td>
            <td style="display:flex; gap:6px;">
                <button class="btn btn-primary btn-sm" onclick="reviewReg(${u.id}, 'approve')">Approve</button>
                <button class="btn btn-danger-soft btn-sm" onclick="reviewReg(${u.id}, 'reject')">Reject</button>
            </td>
        </tr>
    `).join("") || "<tr><td colspan='5' style='color:var(--text-secondary);'>No pending registrations.</td></tr>";
}

async function reviewReg(userId, action) {
    const res = await fetch(`/api/auth/approve/${userId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action })
    });
    const d = await res.json();
    showToast(d.success ? d.message : (d.error || "Action failed."), d.success ? "success" : "error");
    if (d.success) await loadPendingRegistrations();
}

async function loadStudentDashboard(regNo) {
    document.getElementById("studentPanel").style.display = "block";
    const [anRes, predRes] = await Promise.all([
        fetch(`/api/analysis/student/${regNo}`),
        fetch(`/api/predict/${regNo}`)
    ]);
    const an = await anRes.json();
    const pred = await predRes.json();

    document.getElementById("statsGrid").innerHTML = `
        <div class="stat-card"><div class="stat-label">Overall Attendance</div><div class="stat-value">${an.attendance.overall.percentage}%</div></div>
        <div class="stat-card"><div class="stat-label">Average Internal Marks</div><div class="stat-value">${an.marks.average}</div></div>
        <div class="stat-card"><div class="stat-label">Estimated Future Score</div><div class="stat-value">${pred.success ? pred.estimated_overall_score : "N/A"}</div></div>
    `;

    new Chart(document.getElementById("chart1"), {
        type: "bar",
        data: {
            labels: an.marks.records.map((m) => m.subject),
            datasets: [{ label: "Internal Marks", data: an.marks.records.map((m) => m.internal_mark), backgroundColor: "rgba(79, 70, 229, 0.78)", borderRadius: 6 }]
        },
        options: { scales: { y: { beginAtZero: true, max: 100 } } }
    });

    new Chart(document.getElementById("chart2"), {
        type: "bar",
        data: {
            labels: an.attendance.subjects.map((s) => s.subject),
            datasets: [{ label: "Attendance %", data: an.attendance.subjects.map((s) => s.percentage), backgroundColor: "rgba(22, 163, 74, 0.78)", borderRadius: 6 }]
        },
        options: { scales: { y: { beginAtZero: true, max: 100 } } }
    });

    const predEl = document.getElementById("studentPredContent");
    if (pred.success) {
        predEl.innerHTML = `
            <p style="color:var(--text); margin-bottom:4px;"><strong>Model:</strong> ${pred.model_info.model_used} (${pred.model_info.prediction_type})</p>
            <p style="font-size:12.5px; margin-bottom:10px;">${pred.model_info.disclaimer}</p>
            <ul style="padding-left:20px; color:var(--text);">
                ${pred.recommendations.map((r) => `<li>${r}</li>`).join("")}
            </ul>
        `;
    } else {
        predEl.textContent = pred.error || "Prediction unavailable.";
    }
}

if (document.getElementById("chatForm")) {
    initChatPage();
} else if (document.getElementById("statsGrid")) {
    initDashboardPage();
}
