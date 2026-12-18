const API_BASE = "http://127.0.0.1:8000";
let monacoEditor = null;

// ========================
// AUTH HELPERS
// ========================
function getToken() {
  return localStorage.getItem("token");
}

function authHeaders(isJson = true) {
  const headers = { Authorization: `Bearer ${getToken()}` };
  if (isJson) headers["Content-Type"] = "application/json";
  return headers;
}

function switchAuthTab(tab) {
  const loginForm = document.getElementById("loginForm");
  const registerForm = document.getElementById("registerForm");
  const loginTabBtn = document.getElementById("loginTabBtn");
  const registerTabBtn = document.getElementById("registerTabBtn");
  document.getElementById("authMessage").textContent = "";

  if (tab === "login") {
    loginForm.classList.remove("hidden");
    registerForm.classList.add("hidden");
    loginTabBtn.classList.add("active");
    registerTabBtn.classList.remove("active");
  } else {
    loginForm.classList.add("hidden");
    registerForm.classList.remove("hidden");
    loginTabBtn.classList.remove("active");
    registerTabBtn.classList.add("active");
  }
}

async function handleRegister() {
  const name = document.getElementById("regName").value.trim();
  const email = document.getElementById("regEmail").value.trim();
  const password = document.getElementById("regPassword").value;
  const msgEl = document.getElementById("authMessage");

  msgEl.style.color = "#dc2626";
  if (!name || !email || password.length < 8) {
    msgEl.textContent = "Please enter name, valid email, and password (min 8 chars).";
    return;
  }

  try {
    const res = await fetch(`${API_BASE}/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, email, password }),
    });
    const data = await res.json();

    if (!res.ok) {
      msgEl.textContent = data.detail || "Registration failed.";
      return;
    }

    msgEl.style.color = "#15803d";
    msgEl.textContent = "Account created! Please login now.";
    document.getElementById("loginEmail").value = email;
    document.getElementById("loginPassword").value = password;
    setTimeout(() => switchAuthTab("login"), 1000);
  } catch (err) {
    msgEl.textContent = "Cannot connect to server. Make sure uvicorn is running.";
  }
}

async function handleLogin() {
  const email = document.getElementById("loginEmail").value.trim();
  const password = document.getElementById("loginPassword").value;
  const msgEl = document.getElementById("authMessage");
  msgEl.style.color = "#dc2626";
  msgEl.textContent = "";

  if (!email || !password) {
    msgEl.textContent = "Please enter email and password.";
    return;
  }

  try {
    const res = await fetch(`${API_BASE}/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    const data = await res.json();

    if (!res.ok) {
      msgEl.textContent = data.detail || "Invalid email or password.";
      return;
    }

    localStorage.setItem("token", data.access_token);
    if (data.name) localStorage.setItem("studentName", data.name);
    await enterApp();
  } catch (err) {
    msgEl.textContent = "Cannot connect to server. Make sure uvicorn is running.";
  }
}

function handleLogout() {
  localStorage.removeItem("token");
  localStorage.removeItem("studentName");
  document.getElementById("appScreen").classList.add("hidden");
  document.getElementById("authScreen").classList.remove("hidden");
}

async function enterApp() {
  const token = getToken();
  if (!token) return;

  try {
    const res = await fetch(`${API_BASE}/me`, { headers: authHeaders(false) });
    if (res.status === 401) {
      handleLogout();
      return;
    }
    if (res.ok) {
      const me = await res.json();
      document.getElementById("sidebarName").textContent = me.name || "Student";
      document.getElementById("sidebarLevel").textContent = me.skill_level || "Beginner";
    }
  } catch (err) {
    document.getElementById("sidebarName").textContent =
      localStorage.getItem("studentName") || "Student";
  }

  document.getElementById("authScreen").classList.add("hidden");
  document.getElementById("appScreen").classList.remove("hidden");
}

// ========================
// NAVIGATION & MONACO INIT
// ========================
function showSection(sectionId, btnElement) {
  document.querySelectorAll(".panel").forEach((panel) => panel.classList.add("hidden"));
  document.getElementById(sectionId).classList.remove("hidden");

  document.querySelectorAll(".nav-btn").forEach((btn) => btn.classList.remove("active"));
  if (btnElement) btnElement.classList.add("active");

  if (sectionId === "editorSection") {
    initMonacoEditor();
    if (monacoEditor) {
      setTimeout(() => monacoEditor.layout(), 50);
    }
  }

  if (sectionId === "progressSection") {
    loadProgress();
  }
}

function initMonacoEditor() {
  if (monacoEditor) return;
  if (typeof require === "undefined") {
    document.getElementById("debugOutput").textContent =
      "Monaco Editor failed to load. Check internet connection.";
    return;
  }

  require.config({
    paths: {
      vs: "https://cdnjs.cloudflare.com/ajax/libs/monaco-editor/0.45.0/min/vs",
    },
  });

  require(["vs/editor/editor.main"], function () {
    monacoEditor = monaco.editor.create(document.getElementById("monacoContainer"), {
      value: [
        "#include <stdio.h>",
        "",
        "int main() {",
        "    int *p;",
        "    *p = 10;",
        '    printf("%d\\n", *p);',
        "    return 0;",
        "}",
      ].join("\n"),
      language: "c",
      theme: "vs-dark",
      automaticLayout: true,
      fontSize: 14,
      minimap: { enabled: false },
    });
  });
}

// ========================
// 1. AI TUTOR & RAG CHAT
// ========================
function appendMessage(text, sender) {
  const chatBox = document.getElementById("chatBox");
  const div = document.createElement("div");
  div.className = `msg ${sender}`;
  div.textContent = text;
  chatBox.appendChild(div);
  chatBox.scrollTop = chatBox.scrollHeight;
  return div;
}

async function sendChatMessage() {
  const input = document.getElementById("chatInput");
  const text = input.value.trim();
  if (!text) return;

  const mode = document.querySelector('input[name="chatMode"]:checked').value;
  appendMessage(text, "user");
  input.value = "";

  const loadingText =
    mode === "compare"
      ? "Running Gemini & Groq in parallel..."
      : "Thinking...";
  const loadingMsg = appendMessage(loadingText, "bot");

  const escapeHtml = (str) =>
    String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");

  try {
    let url = `${API_BASE}/ask`;
    let payload = { question: text, top_k: 4 };

    if (mode === "chat") {
      url = `${API_BASE}/chat`;
      payload = { message: text };
    } else if (mode === "compare") {
      url = `${API_BASE}/compare_ask`;
      payload = { question: text, top_k: 4 };
    }

    const res = await fetch(url, {
      method: "POST",
      headers: authHeaders(true),
      body: JSON.stringify(payload),
    });

    if (res.status === 401) {
      handleLogout();
      return;
    }

    const data = await res.json();
    if (!res.ok) {
      loadingMsg.textContent = `Error: ${data.detail || "Request failed."}`;
      return;
    }

    if (mode === "compare") {
      const g = data.comparison.gemini;
      const q = data.comparison.groq;

      const geminiText =
        g.status === "success" ? g.response : `Error: ${g.error}`;
      const groqText =
        q.status === "success" ? q.response : `Error: ${q.error}`;

      loadingMsg.style.maxWidth = "100%";
      loadingMsg.innerHTML = `
        <strong>Parallel Model Comparison</strong>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:12px; margin-top:10px;">
          <div style="background:#ffffff; border:1px solid #93c5fd; border-radius:8px; padding:10px;">
            <div style="font-weight:700; color:#1d4ed8; margin-bottom:6px;">
              Google Gemini (${escapeHtml(g.model)})<br/>
              <small>Time: ${g.latency_sec}s | Words: ${g.word_count || 0}</small>
            </div>
            <div style="white-space:pre-wrap; font-size:13px;">${escapeHtml(geminiText)}</div>
          </div>
          <div style="background:#ffffff; border:1px solid #fca5a5; border-radius:8px; padding:10px;">
            <div style="font-weight:700; color:#b91c1c; margin-bottom:6px;">
              Groq (${escapeHtml(q.model)})<br/>
              <small>Time: ${q.latency_sec}s | Words: ${q.word_count || 0}</small>
            </div>
            <div style="white-space:pre-wrap; font-size:13px;">${escapeHtml(groqText)}</div>
          </div>
        </div>
      `;
    } else if (mode === "ask") {
      let reply = data.answer || "No answer returned.";
      if (data.sources && data.sources.length > 0) {
        const cites = data.sources
          .map((s) => `${s.filename} (Page ${s.page})`)
          .filter((v, i, arr) => arr.indexOf(v) === i);
        reply += `\n\nSources: ${cites.join(", ")}`;
      }
      loadingMsg.textContent = reply;
    } else {
      loadingMsg.textContent =
        data.reply || data.response || data.answer || JSON.stringify(data, null, 2);
    }

    const chatBox = document.getElementById("chatBox");
    if (chatBox) chatBox.scrollTop = chatBox.scrollHeight;
  } catch (err) {
    loadingMsg.textContent = "Error connecting to backend server.";
  }
}

// ========================
// 2. LIVE CODE DEBUGGER
// ========================
async function debugCode() {
  const topic = document.getElementById("debugTopic").value.trim() || "General";
  const errorMessage =
    document.getElementById("debugError").value.trim() || "Code is not working as expected";
  const code = monacoEditor ? monacoEditor.getValue() : "";
  const outputEl = document.getElementById("debugOutput");

  if (!code.trim()) {
    outputEl.textContent = "Please write some code in the editor first.";
    return;
  }

  outputEl.textContent = "Analyzing your code with AI Tutor...";

  try {
    const res = await fetch(`${API_BASE}/debug_code`, {
      method: "POST",
      headers: authHeaders(true),
      body: JSON.stringify({
        topic,
        code,
        error_message: errorMessage,
      }),
    });

    if (res.status === 401) {
      handleLogout();
      return;
    }

    const data = await res.json();
    if (!res.ok) {
      outputEl.textContent = `Error: ${data.detail || "Debugging failed."}`;
      return;
    }

    outputEl.textContent = data.feedback || JSON.stringify(data, null, 2);
  } catch (err) {
    outputEl.textContent = "Cannot connect to server.";
  }
}

// ========================
// 3. QUIZ GENERATOR
// ========================
async function generateQuiz() {
  const topic = document.getElementById("quizTopic").value.trim();
  const numQuestions = parseInt(document.getElementById("quizCount").value, 10) || 3;
  const outputEl = document.getElementById("quizOutput");

  if (!topic) {
    outputEl.textContent = "Please enter a topic first (e.g., Pointers, Loops).";
    return;
  }

  outputEl.textContent = "Generating personalized quiz from course materials...";

  try {
    const res = await fetch(`${API_BASE}/generate_quiz`, {
      method: "POST",
      headers: authHeaders(true),
      body: JSON.stringify({
        topic,
        num_questions: numQuestions,
      }),
    });

    if (res.status === 401) {
      handleLogout();
      return;
    }

    const data = await res.json();
    if (!res.ok) {
      outputEl.textContent = `Error: ${data.detail || "Quiz generation failed."}`;
      return;
    }

    if (typeof data.quiz === "string") {
      outputEl.textContent = data.quiz;
    } else {
      outputEl.textContent = JSON.stringify(data, null, 2);
    }
  } catch (err) {
    outputEl.textContent = "Cannot connect to server.";
  }
}

// ========================
// 4. PDF UPLOAD & INGEST
// ========================
async function uploadAndIngestPDF() {
  const fileInput = document.getElementById("pdfFile");
  const outputEl = document.getElementById("uploadOutput");

  if (!fileInput.files || fileInput.files.length === 0) {
    outputEl.textContent = "Please select a PDF file first.";
    return;
  }

  const file = fileInput.files[0];
  const formData = new FormData();
  formData.append("file", file);

  outputEl.textContent = `Uploading "${file.name}"...`;

  try {
    // Step 1: Upload PDF
    const uploadRes = await fetch(`${API_BASE}/upload_material`, {
      method: "POST",
      headers: authHeaders(false),
      body: formData,
    });

    if (uploadRes.status === 401) {
      handleLogout();
      return;
    }

    const uploadData = await uploadRes.json();
    if (!uploadRes.ok) {
      outputEl.textContent = `Upload Error: ${uploadData.detail || "Failed to upload PDF."}`;
      return;
    }

    const uploadedName = uploadData.filename || file.name;
    outputEl.textContent = `Uploaded "${uploadedName}". Indexing into ChromaDB (RAG + OCR)...`;

    // Step 2: Ingest PDF
    const ingestRes = await fetch(
      `${API_BASE}/ingest_material/${encodeURIComponent(uploadedName)}`,
      {
        method: "POST",
        headers: authHeaders(false),
      }
    );

    const ingestData = await ingestRes.json();
    if (!ingestRes.ok) {
      outputEl.textContent = `Ingest Error: ${ingestData.detail || "Failed to index PDF."}`;
      return;
    }

    outputEl.textContent =
      `Success! "${ingestData.filename}" indexed into ChromaDB.\n` +
      `Pages: ${ingestData.pages} | OCR Pages: ${ingestData.ocr_pages} | Chunks: ${ingestData.chunks}`;
  } catch (err) {
    outputEl.textContent = "Cannot connect to server.";
  }
}

// ========================
// 5. PROGRESS DASHBOARD
// ========================
async function loadProgress() {
  const chartImg = document.getElementById("progChartImg");
  const chartStatus = document.getElementById("progChartStatus");
  const listEl = document.getElementById("progErrorList");

  chartStatus.textContent = "Loading progress...";

  try {
    const progRes = await fetch(`${API_BASE}/progress`, {
      headers: authHeaders(false),
    });

    if (progRes.status === 401) {
      handleLogout();
      return;
    }

    const progData = await progRes.json();
    document.getElementById("progSkill").textContent = progData.skill_level || "-";
    document.getElementById("progTotal").textContent = progData.total_errors ?? 0;
    document.getElementById("progWeakest").textContent = progData.weakest_topic || "None";

    listEl.innerHTML = "";
    if (!progData.recent_errors || progData.recent_errors.length === 0) {
      listEl.innerHTML = "<li>No errors logged yet.</li>";
    } else {
      progData.recent_errors.forEach((item) => {
        const li = document.createElement("li");
        li.innerHTML = `<strong>${item.topic}:</strong> ${item.error_message}`;
        listEl.appendChild(li);
      });
    }

    const chartRes = await fetch(`${API_BASE}/progress/chart`, {
      headers: authHeaders(false),
    });

    if (chartRes.ok) {
      const blob = await chartRes.blob();
      chartImg.src = URL.createObjectURL(blob);
      chartImg.classList.remove("hidden");
      chartStatus.textContent = "";
    } else {
      chartImg.classList.add("hidden");
      chartStatus.textContent = "No errors logged yet to generate a chart.";
    }
  } catch (err) {
    chartStatus.textContent = "Error loading progress data.";
  }
}

// ========================
// INITIALIZATION
// ========================
document.addEventListener("DOMContentLoaded", () => {
  const chatInput = document.getElementById("chatInput");
  if (chatInput) {
    chatInput.addEventListener("keypress", (e) => {
      if (e.key === "Enter") sendChatMessage();
    });
  }

  if (getToken()) {
    enterApp();
  }
});

async function compareDebugCode() {
  const topic = document.getElementById("debugTopic").value.trim() || "General";
  const errorMsg =
    document.getElementById("debugError").value.trim() || "Runtime error";
  const outputPre = document.getElementById("debugOutput");
  const compareDiv = document.getElementById("debugCompareOutput");

  const code =
    typeof monacoEditor !== "undefined" && monacoEditor
      ? monacoEditor.getValue().trim()
      : typeof editor !== "undefined" && editor
      ? editor.getValue().trim()
      : "";

  if (!code) {
    outputPre.textContent = "Please write or paste some code in the editor first.";
    compareDiv.innerHTML = "";
    return;
  }

  outputPre.textContent = "Running Gemini & Groq Debugger in parallel...";
  compareDiv.innerHTML = "";

  const escapeHtml = (str) =>
    String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");

  try {
    const res = await fetch(`${API_BASE}/compare_debug`, {
      method: "POST",
      headers: authHeaders(true),
      body: JSON.stringify({
        topic: topic,
        code: code,
        error_message: errorMsg,
      }),
    });

    if (res.status === 401) {
      handleLogout();
      return;
    }

    const data = await res.json();
    if (!res.ok) {
      outputPre.textContent = `Error: ${data.detail || "Comparison failed."}`;
      return;
    }

    const g = data.comparison.gemini;
    const q = data.comparison.groq;
    const geminiText = g.status === "success" ? g.response : `Error: ${g.error}`;
    const groqText = q.status === "success" ? q.response : `Error: ${q.error}`;

    outputPre.textContent = `Parallel Debugger Comparison — Topic: ${data.topic} | Skill Level: ${data.skill_level}`;
    compareDiv.innerHTML = `
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:12px;">
        <div style="background:#ffffff; border:1px solid #93c5fd; border-radius:8px; padding:12px;">
          <div style="font-weight:700; color:#1d4ed8; margin-bottom:6px;">
            Google Gemini (${escapeHtml(g.model)})<br/>
            <small>Time: ${g.latency_sec}s | Words: ${g.word_count || 0}</small>
          </div>
          <div style="white-space:pre-wrap; font-size:13px;">${escapeHtml(geminiText)}</div>
        </div>
        <div style="background:#ffffff; border:1px solid #fca5a5; border-radius:8px; padding:12px;">
          <div style="font-weight:700; color:#b91c1c; margin-bottom:6px;">
            Groq (${escapeHtml(q.model)})<br/>
            <small>Time: ${q.latency_sec}s | Words: ${q.word_count || 0}</small>
          </div>
          <div style="white-space:pre-wrap; font-size:13px;">${escapeHtml(groqText)}</div>
        </div>
      </div>
    `;
  } catch (err) {
    outputPre.textContent = "Error connecting to backend server.";
  }
}