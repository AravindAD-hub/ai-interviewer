const state = {
  candidateId: null,
  resumeId: null,
  interviewId: null,
  mode: "text",
  questionCount: 8,
  report: null,
  mediaStream: null,
  recognition: null,
  speaking: false,
  timerId: null,
  elapsedSeconds: 0,
  token: localStorage.getItem("ai_interviewer_token") || null,
  account: JSON.parse(localStorage.getItem("ai_interviewer_account") || "null"),
};

const views = [...document.querySelectorAll(".view")];
const viewOrder = ["landing", "candidate", "resume", "mode", "interview", "results", "history"];

function showView(id) {
  views.forEach(view => view.classList.toggle("active", view.id === id));
  document.body.dataset.page = id;
  window.scrollTo({top: 0, behavior: "smooth"});
  updateHeader();
}

async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (state.token) headers.set("Authorization", `Bearer ${state.token}`);
  const response = await fetch(path, {...options, headers});
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "The request could not be completed.");
  return data;
}

function escapeHtml(value) {
  const element = document.createElement("div");
  element.textContent = String(value);
  return element.innerHTML;
}

const supportAnswers = [
  {
    terms: ["your name", "who are you", "what is your name", "what's your name", "who is this"],
    answer: "Hi, my name is Luffy! 😊 I'm the AI Interviewer help assistant. I can help you with sign up, log in, the demo, resume upload, interview modes, and reports.",
  },
  {
    terms: ["create", "sign up", "signup", "register", "account", "new account"],
    answer: "To create an account, click “Sign up”, enter your name, email address, and a password of at least 8 characters, then select “Create account”.",
  },
  {
    terms: ["log in", "login", "sign in", "password", "forgot", "incorrect"],
    answer: "Use “Log in” and enter the same email and password you used during sign up. For security, I cannot show or reveal any user's password. If login fails, check your spelling or create a new account.",
  },
  {
    terms: ["demo", "try", "hr", "guest", "one click"],
    answer: "The “Open demo” or “Try demo” button starts a prepared practice account instantly. You do not need to sign up or remember login details to test the project.",
  },
  {
    terms: ["resume", "upload", "pdf", "file", "cv"],
    answer: "Choose “Start your interview”, enter a name and role, then upload a text-based PDF resume no larger than 5 MB. The app will extract and show a profile for you to confirm.",
  },
  {
    terms: ["text", "type", "written", "chat"],
    answer: "Text interview lets you think and type each answer at your own pace. It is the most reliable option if a camera or microphone is unavailable.",
  },
  {
    terms: ["video", "camera", "microphone", "mic", "speak", "speech"],
    answer: "Video interview asks for camera and microphone permission in your browser. Camera support depends on your device. Audio speech input may work independently, and Text mode is always available as a fallback.",
  },
  {
    terms: ["question", "questions", "length", "5", "8", "10", "12"],
    answer: "You can choose 5, 8, 10, or 12 questions. The interview asks one question at a time and may add useful follow-ups within the selected length.",
  },
  {
    terms: ["report", "score", "result", "feedback", "evaluation"],
    answer: "After the interview ends, the report shows an overall practice score, category scores, strengths, improvement areas, recommended topics, and an interview summary.",
  },
  {
    terms: ["how", "works", "start", "begin", "practice"],
    answer: "The flow is simple: enter your details, upload a PDF resume, confirm the extracted profile, choose Text or Video, complete the interview, and review your report.",
  },
  {
    terms: ["privacy", "data", "resume", "record", "recording"],
    answer: "Your API keys stay on the backend. Uploaded resumes are processed for interview preparation, and the prototype does not enable video or audio recording.",
  },
];

function getSupportAnswer(message) {
  const normalized = message.toLowerCase();
  const match = supportAnswers.find(item =>
    item.terms.some(term => normalized.includes(term))
  );
  if (match) return match.answer;
  if (normalized.includes("hello") || normalized.includes("hi") || normalized.includes("hey")) {
    return "Hello! 😊 I’m happy to help. Ask me about sign up, log in, the demo, resume upload, interview modes, or reports.";
  }
  if (normalized.includes("thank")) {
    return "You're very welcome! 😊 I’m here if you have another question.";
  }
  return "I can help with sign up, log in, the demo, resume upload, interview modes, and reports. Could you tell me which of those you need help with?";
}

function openChat() {
  const windowElement = document.getElementById("chatWindow");
  windowElement.hidden = false;
  document.getElementById("chatLauncher").setAttribute("aria-expanded", "true");
  document.getElementById("chatInput").focus();
}

function closeChat() {
  document.getElementById("chatWindow").hidden = true;
  document.getElementById("chatLauncher").setAttribute("aria-expanded", "false");
  document.getElementById("chatLauncher").focus();
}

function addChatMessage(text, sender) {
  const messages = document.getElementById("chatMessages");
  const bubble = document.createElement("div");
  bubble.className = `chat-bubble ${sender}`;
  bubble.textContent = text;
  messages.appendChild(bubble);
  messages.scrollTop = messages.scrollHeight;
  return bubble;
}

function answerChat(message) {
  addChatMessage(message, "user");
  const messages = document.getElementById("chatMessages");
  const typing = document.createElement("div");
  typing.className = "chat-bubble bot typing";
  typing.innerHTML = "<i></i><i></i><i></i>";
  typing.setAttribute("aria-label", "Assistant is replying");
  messages.appendChild(typing);
  messages.scrollTop = messages.scrollHeight;
  window.setTimeout(() => {
    typing.remove();
    addChatMessage(getSupportAnswer(message), "bot");
  }, 520);
}

document.getElementById("chatLauncher").addEventListener("click", () => {
  const windowElement = document.getElementById("chatWindow");
  windowElement.hidden ? openChat() : closeChat();
});
document.getElementById("chatClose").addEventListener("click", closeChat);
document.getElementById("chatForm").addEventListener("submit", event => {
  event.preventDefault();
  const input = document.getElementById("chatInput");
  const message = input.value.trim();
  if (!message) return;
  input.value = "";
  answerChat(message);
});
document.querySelectorAll("[data-question]").forEach(button => {
  button.addEventListener("click", () => answerChat(button.dataset.question));
});

function saveAuth(result) {
  state.token = result.token;
  state.account = result.account;
  localStorage.setItem("ai_interviewer_token", result.token);
  localStorage.setItem("ai_interviewer_account", JSON.stringify(result.account));
  updateHeader();
}

function clearAuth() {
  state.token = null;
  state.account = null;
  localStorage.removeItem("ai_interviewer_token");
  localStorage.removeItem("ai_interviewer_account");
  updateHeader();
}

function updateHeader() {
  const header = document.getElementById("headerActions");
  if (!header) return;
  if (state.account) {
    header.innerHTML = `
      <button class="header-demo" type="button" data-demo>Try demo</button>
      <button class="header-login" type="button" data-view="history">My account</button>
      <button class="header-action" type="button" data-auth-logout>Log out</button>
    `;
  } else {
    header.innerHTML = `
      <button class="header-demo" type="button" data-demo>Try demo</button>
      <button class="header-login" type="button" data-view="login">Log in</button>
      <button class="header-action" type="button" data-view="signup">Sign up</button>
    `;
  }
  bindDynamicAuthControls();
}

function bindDynamicAuthControls() {
  document.querySelectorAll("[data-view]").forEach(button => {
    if (button.dataset.authBound) return;
    button.dataset.authBound = "true";
    button.addEventListener("click", event => {
      event.preventDefault();
      showView(button.dataset.view);
    });
  });
  document.querySelectorAll("[data-demo]").forEach(button => {
    if (button.dataset.authBound) return;
    button.dataset.authBound = "true";
    button.addEventListener("click", startDemo);
  });
  document.querySelectorAll("[data-auth-logout]").forEach(button => {
    if (button.dataset.authBound) return;
    button.dataset.authBound = "true";
    button.addEventListener("click", async () => {
      try {
        await api("/api/v1/auth/logout", {method: "POST"});
      } finally {
        clearAuth();
        showView("landing");
      }
    });
  });
}

async function startDemo() {
  try {
    const result = await api("/api/v1/auth/demo", {method: "POST"});
    saveAuth(result);
    state.candidateId = result.candidate_id;
    state.resumeId = result.resume_id;
    document.getElementById("name").value = "Demo Candidate";
    document.getElementById("role").value = "Python Developer";
    showView("mode");
  } catch (err) {
    alert(err.message);
  }
}

document.querySelectorAll("[data-password-toggle]").forEach(button => {
  button.addEventListener("click", () => {
    const input = document.getElementById(button.dataset.passwordToggle);
    const show = input.type === "password";
    input.type = show ? "text" : "password";
    button.textContent = show ? "Hide" : "Show";
    button.setAttribute("aria-label", show ? "Hide password" : "Show password");
  });
});

document.getElementById("signupForm").addEventListener("submit", async event => {
  event.preventDefault();
  const error = document.getElementById("signupError");
  error.textContent = "";
  try {
    const result = await api("/api/v1/auth/signup", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({
        name: document.getElementById("signupName").value,
        email: document.getElementById("signupEmail").value,
        password: document.getElementById("signupPassword").value,
      }),
    });
    saveAuth(result);
    showView("candidate");
  } catch (err) {
    error.textContent = err.message;
  }
});

document.getElementById("loginForm").addEventListener("submit", async event => {
  event.preventDefault();
  const error = document.getElementById("loginError");
  error.textContent = "";
  try {
    const result = await api("/api/v1/auth/login", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({
        email: document.getElementById("loginEmail").value,
        password: document.getElementById("loginPassword").value,
      }),
    });
    saveAuth(result);
    showView("candidate");
  } catch (err) {
    error.textContent = err.message;
  }
});

document.querySelectorAll("[data-view]").forEach(button => {
  button.addEventListener("click", event => {
    event.preventDefault();
    showView(button.dataset.view);
  });
});

document.querySelectorAll("[data-next]").forEach(button => {
  button.addEventListener("click", () => {
    if (button.dataset.next === "candidate" && !state.token) {
      showView("signup");
    } else {
      showView(button.dataset.next);
    }
  });
});

document.querySelectorAll("[data-scroll]").forEach(button => {
  button.addEventListener("click", () => {
    if (!document.getElementById("landing").classList.contains("active")) showView("landing");
    window.setTimeout(() => {
      document.getElementById(button.dataset.scroll)?.scrollIntoView({behavior: "smooth"});
    }, 30);
  });
});

document.querySelectorAll("[data-role]").forEach(button => {
  button.addEventListener("click", () => {
    document.getElementById("role").value = button.dataset.role;
  });
});

document.getElementById("candidateForm").addEventListener("submit", async event => {
  event.preventDefault();
  const error = document.getElementById("candidateError");
  error.textContent = "";
  try {
    const candidate = await api("/api/v1/candidates", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({
        name: document.getElementById("name").value,
        target_role: document.getElementById("role").value,
      }),
    });
    state.candidateId = candidate.id;
    showView("resume");
  } catch (err) {
    error.textContent = err.message;
  }
});

const resumeFile = document.getElementById("resumeFile");
const dropzone = document.getElementById("dropzone");

resumeFile.addEventListener("change", () => updateSelectedFile());

["dragenter", "dragover"].forEach(type => {
  dropzone.addEventListener(type, event => {
    event.preventDefault();
    dropzone.classList.add("dragging");
  });
});

["dragleave", "drop"].forEach(type => {
  dropzone.addEventListener(type, event => {
    event.preventDefault();
    dropzone.classList.remove("dragging");
  });
});

dropzone.addEventListener("drop", event => {
  const file = event.dataTransfer?.files?.[0];
  if (!file) return;
  const transfer = new DataTransfer();
  transfer.items.add(file);
  resumeFile.files = transfer.files;
  updateSelectedFile();
});

function updateSelectedFile() {
  const file = resumeFile.files[0];
  document.getElementById("fileName").textContent = file
    ? `${file.name} · ${formatFileSize(file.size)}`
    : "Choose a PDF or drop it here";
}

function formatFileSize(bytes) {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

document.getElementById("resumeForm").addEventListener("submit", async event => {
  event.preventDefault();
  const error = document.getElementById("resumeError");
  const progress = document.getElementById("uploadProgress");
  error.textContent = "";
  if (!resumeFile.files[0]) {
    error.textContent = "Choose a PDF resume before continuing.";
    return;
  }
  progress.hidden = false;
  document.getElementById("uploadProgressLabel").textContent = "Uploading and analysing resume…";
  try {
    const form = new FormData();
    form.append("candidate_id", state.candidateId);
    form.append("file", resumeFile.files[0]);
    const resume = await api("/api/v1/resumes", {method: "POST", body: form});
    state.resumeId = resume.id;
    progress.hidden = true;
    document.getElementById("profilePreview").hidden = false;
    document.getElementById("profileSummary").textContent =
      resume.profile?.professional_summary || "Resume details were extracted for interview planning.";
    document.getElementById("profileSkills").innerHTML =
      (resume.profile?.skills || []).map(skill => `<span class="skill-chip">${escapeHtml(skill)}</span>`).join("");
  } catch (err) {
    progress.hidden = true;
    error.textContent = err.message;
  }
});

document.getElementById("confirmProfile").addEventListener("click", () => showView("mode"));

document.querySelectorAll(".mode-card").forEach(card => {
  card.addEventListener("click", () => {
    document.querySelectorAll(".mode-card").forEach(item => {
      item.classList.remove("selected");
      item.setAttribute("aria-pressed", "false");
    });
    card.classList.add("selected");
    card.setAttribute("aria-pressed", "true");
    state.mode = card.dataset.mode;
  });
});

document.getElementById("beginInterview").addEventListener("click", async () => {
  state.questionCount = Number(document.getElementById("questionCount").value);
  if (state.mode === "video") {
    await startMedia();
  }
  try {
    const interview = await api("/api/v1/interviews", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({
        candidate_id: state.candidateId,
        resume_id: state.resumeId,
        mode: state.mode,
        question_count: state.questionCount,
      }),
    });
    state.interviewId = interview.id;
    setChatStatus("thinking", "Preparing your first question");
    const started = await api(`/api/v1/interviews/${state.interviewId}/start`, {method: "POST"});
    document.getElementById("interviewRole").textContent = document.getElementById("role").value.trim();
    document.getElementById("interviewMode").textContent =
      state.mode === "text" ? "Text interview" : "Video interview";
    document.getElementById("progressText").textContent = `1 / ${state.questionCount}`;
    document.getElementById("answerCount").textContent = "0 answers submitted";
    document.getElementById("chatHistory").innerHTML = "";
    document.getElementById("videoStage").hidden = state.mode !== "video";
    renderProgress(0);
    addMessage("interviewer", started.question);
    setChatStatus("responding", "AI interviewer is ready");
    startTimer();
    showView("interview");
  } catch (err) {
    alert(err.message);
  }
});

function setChatStatus(status, text) {
  const element = document.getElementById("chatStatus");
  element.className = `chat-status ${status}`;
  element.innerHTML = `<span class="status-dot"></span><span>${escapeHtml(text)}</span>`;
}

function addMessage(speaker, text) {
  const message = document.createElement("div");
  message.className = `message ${speaker}`;
  message.textContent = text;
  const history = document.getElementById("chatHistory");
  history.appendChild(message);
  history.scrollTop = history.scrollHeight;
}

function renderProgress(answered) {
  document.getElementById("progressText").textContent =
    `${Math.min(answered + 1, state.questionCount)} / ${state.questionCount}`;
  document.getElementById("progressList").innerHTML =
    Array.from({length: state.questionCount}, (_, index) =>
      `<span class="${index < answered ? "complete" : ""}"></span>`
    ).join("");
}

function startTimer() {
  state.elapsedSeconds = 0;
  window.clearInterval(state.timerId);
  state.timerId = window.setInterval(() => {
    state.elapsedSeconds += 1;
    const minutes = String(Math.floor(state.elapsedSeconds / 60)).padStart(2, "0");
    const seconds = String(state.elapsedSeconds % 60).padStart(2, "0");
    document.getElementById("elapsedTime").textContent = `${minutes}:${seconds}`;
  }, 1000);
}

function stopTimer() {
  window.clearInterval(state.timerId);
  state.timerId = null;
}

document.getElementById("answerForm").addEventListener("submit", async event => {
  event.preventDefault();
  const input = document.getElementById("answerInput");
  const answer = input.value.trim();
  const error = document.getElementById("answerError");
  if (!answer) return;
  error.textContent = "";
  addMessage("candidate", answer);
  input.value = "";
  const sendButton = document.querySelector(".send-button");
  sendButton.disabled = true;
  setChatStatus("thinking", "Listening to your answer, then preparing the next question");
  try {
    const result = await api(`/api/v1/interviews/${state.interviewId}/turns`, {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({
        answer,
        client_turn_id: globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random()}`,
      }),
    });
    sendButton.disabled = false;
    document.getElementById("answerCount").textContent =
      `${result.progress} answer${result.progress === 1 ? "" : "s"} submitted`;
    renderProgress(result.progress);
    if (result.completed) {
      await finishInterview();
    } else {
      setChatStatus("responding", "Preparing interviewer response");
      window.setTimeout(() => {
        addMessage("interviewer", result.next_question);
        setChatStatus("responding", "AI interviewer is ready");
      }, 180);
    }
  } catch (err) {
    sendButton.disabled = false;
    setChatStatus("responding", "The answer could not be submitted");
    error.textContent = `${err.message} Your answer remains in the conversation.`;
  }
});

document.getElementById("endInterview").addEventListener("click", () => {
  document.getElementById("confirmModal").hidden = false;
});
document.getElementById("cancelEnd").addEventListener("click", () => {
  document.getElementById("confirmModal").hidden = true;
});
document.getElementById("confirmEnd").addEventListener("click", async () => {
  document.getElementById("confirmModal").hidden = true;
  await finishInterview();
});

async function finishInterview() {
  stopMedia();
  stopTimer();
  setChatStatus("thinking", "Evaluating your interview");
  try {
    await api(`/api/v1/interviews/${state.interviewId}/end`, {method: "POST"});
    const report = await api(`/api/v1/interviews/${state.interviewId}/report`);
    state.report = report;
    renderReport(report);
    showView("results");
  } catch (err) {
    document.getElementById("answerError").textContent = err.message;
  }
}

function renderReport(report) {
  document.getElementById("overallScore").textContent = report.overall_score;
  document.getElementById("scoreLabel").textContent =
    report.overall_score >= 80 ? "Strong practice performance" :
    report.overall_score >= 60 ? "Developing performance" : "Practice needed";
  document.getElementById("reportMeta").textContent =
    `${document.getElementById("role").value} · ${state.mode === "text" ? "Text interview" : "Video interview"} · ${new Date().toLocaleDateString()}`;
  const labels = {
    role_knowledge: "Technical knowledge",
    problem_solving: "Problem-solving",
    communication: "Communication",
    practical_experience: "Practical experience",
    adaptability: "Adaptability",
  };
  document.getElementById("categoryScores").innerHTML = Object.entries(report.category_scores).map(([key, item]) =>
    `<div class="category-row">
      <span>${escapeHtml(labels[key] || key)}</span>
      <div class="bar"><span style="width:${Math.max(0, Math.min(100, item.score / 5 * 100))}%"></span></div>
      <strong>${escapeHtml(item.score)}/5</strong>
      <small>${escapeHtml(item.reason)}</small>
    </div>`
  ).join("");
  const feedback = [
    `<h3 class="feedback-section-title">AI summary</h3><div class="feedback-item">${escapeHtml(report.summary)}</div>`,
    `<h3 class="feedback-section-title">Strengths</h3>${report.strengths.map(item => `<div class="feedback-item">${escapeHtml(item)}</div>`).join("")}`,
    `<h3 class="feedback-section-title">Areas to improve</h3>${report.improvements.map(item => `<div class="feedback-item">${escapeHtml(item)}</div>`).join("")}`,
    `<h3 class="feedback-section-title">Recommended topics</h3>${report.recommended_topics.map(item => `<div class="feedback-item">${escapeHtml(item)}</div>`).join("")}`,
  ];
  document.getElementById("feedbackSummary").innerHTML = feedback.join("");
}

function reportText() {
  if (!state.report) return "";
  return `AI Interviewer Report
Role: ${document.getElementById("role").value}
Mode: ${state.mode === "text" ? "Text" : "Video"}
Overall: ${state.report.overall_score}/100

Summary:
${state.report.summary}`;
}

document.getElementById("copyReport").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(reportText());
    document.getElementById("copyReport").textContent = "Copied";
  } catch {
    document.getElementById("copyReport").textContent = "Copy unavailable";
  }
});

document.getElementById("downloadReport").addEventListener("click", () => {
  const blob = new Blob([reportText()], {type: "text/plain"});
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "ai-interview-report.txt";
  link.click();
  URL.revokeObjectURL(url);
});

async function startMedia() {
  if (!navigator.mediaDevices?.getUserMedia) {
    setMediaStatus("Camera and microphone are not supported by this browser.", true);
    state.mode = "text";
    document.getElementById("videoStage").hidden = true;
    return false;
  }

  try {
    let stream = null;
    let cameraAvailable = false;
    let microphoneAvailable = false;

    try {
      stream = await navigator.mediaDevices.getUserMedia({
        video: {width: {ideal: 1280}, height: {ideal: 720}},
        audio: {echoCancellation: true, noiseSuppression: true, autoGainControl: true},
      });
      cameraAvailable = stream.getVideoTracks().length > 0;
      microphoneAvailable = stream.getAudioTracks().length > 0;
    } catch (combinedError) {
      if (combinedError.name === "NotFoundError" || combinedError.name === "NotAllowedError") {
        try {
          stream = await navigator.mediaDevices.getUserMedia({
            audio: {echoCancellation: true, noiseSuppression: true, autoGainControl: true},
          });
          microphoneAvailable = stream.getAudioTracks().length > 0;
        } catch (microphoneError) {
          try {
            stream = await navigator.mediaDevices.getUserMedia({
              video: {width: {ideal: 1280}, height: {ideal: 720}},
            });
            cameraAvailable = stream.getVideoTracks().length > 0;
          } catch {
            throw combinedError;
          }
        }
      } else {
        throw combinedError;
      }
    }

    if (!stream) throw new Error("No camera or microphone device is available.");
    state.mediaStream = stream;
    const preview = document.getElementById("cameraPreview");
    preview.srcObject = cameraAvailable ? stream : null;
    if (cameraAvailable) await preview.play().catch(() => {});
    if (cameraAvailable && microphoneAvailable) {
      setMediaStatus("Camera and microphone are active.", false);
    } else if (microphoneAvailable) {
      setMediaStatus("Microphone is active. Camera unavailable.", false);
    } else if (cameraAvailable) {
      setMediaStatus("Camera is active. Microphone unavailable.", false);
    }
    setupSpeechRecognition();
    document.getElementById("toggleCamera").textContent =
      cameraAvailable ? "Stop camera" : "Camera unavailable";
    document.getElementById("toggleMicrophone").textContent =
      state.recognition ? "Start speaking" : "Microphone";
    return true;
  } catch (error) {
    let message = "Camera and microphone are unavailable.";
    if (error.name === "NotAllowedError") {
      message = "Permission denied. Allow camera and microphone access, or use text mode.";
    } else if (error.name === "NotFoundError") {
      message = "No camera or microphone was found.";
    } else if (error.name === "NotReadableError") {
      message = "Your camera or microphone is busy in another application.";
    }
    setMediaStatus(message, true);
    state.mode = "text";
    document.getElementById("videoStage").hidden = true;
    return false;
  }
}

function setMediaStatus(message, error) {
  const status = document.getElementById("mediaStatus");
  status.innerHTML = `<span></span> ${escapeHtml(message)}`;
  status.classList.toggle("error", Boolean(error));
}

function setupSpeechRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) return;
  const recognition = new SpeechRecognition();
  recognition.continuous = true;
  recognition.interimResults = true;
  recognition.lang = "en-US";
  recognition.onstart = () => {
    state.speaking = true;
    document.getElementById("toggleMicrophone").textContent = "Stop speaking";
    setMediaStatus("Microphone is listening.", false);
  };
  recognition.onend = () => {
    state.speaking = false;
    document.getElementById("toggleMicrophone").textContent = "Start speaking";
  };
  recognition.onerror = event => {
    if (event.error === "not-allowed" || event.error === "service-not-allowed") {
      setMediaStatus("Speech recognition permission was denied. Type answers instead.", true);
    } else if (event.error !== "no-speech") {
      setMediaStatus("Speech recognition paused. You can retry or type answers.", true);
    }
  };
  recognition.onresult = event => {
    let finalText = "";
    for (let index = event.resultIndex; index < event.results.length; index++) {
      if (event.results[index].isFinal) finalText += event.results[index][0].transcript;
    }
    if (finalText) {
      const input = document.getElementById("answerInput");
      input.value = `${input.value.trim()} ${finalText.trim()}`.trim();
    }
  };
  state.recognition = recognition;
}

function stopMedia() {
  state.recognition?.stop();
  state.recognition = null;
  state.mediaStream?.getTracks().forEach(track => track.stop());
  state.mediaStream = null;
  state.speaking = false;
  const preview = document.getElementById("cameraPreview");
  preview.srcObject = null;
}

document.getElementById("toggleCamera").addEventListener("click", async () => {
  if (!state.mediaStream) {
    await startMedia();
    return;
  }
  const track = state.mediaStream.getVideoTracks()[0];
  if (!track) {
    setMediaStatus("No camera device is available.", true);
    return;
  }
  track.enabled = !track.enabled;
  document.getElementById("toggleCamera").textContent =
    track.enabled ? "Stop camera" : "Start camera";
  setMediaStatus(track.enabled ? "Camera is active." : "Camera is stopped.", false);
});

document.getElementById("toggleMicrophone").addEventListener("click", () => {
  if (!state.recognition) {
    setMediaStatus("Speech transcription is unavailable. You can type answers.", true);
    return;
  }
  if (state.speaking) {
    state.recognition.stop();
  } else {
    const track = state.mediaStream?.getAudioTracks()[0];
    if (!track) {
      setMediaStatus("No microphone is available.", true);
      return;
    }
    track.enabled = true;
    try {
      state.recognition.start();
    } catch {
      setMediaStatus("Speech recognition is already active.", false);
    }
  }
});

document.getElementById("videoFallback").addEventListener("click", () => {
  state.mode = "text";
  stopMedia();
  document.getElementById("videoStage").hidden = true;
  document.getElementById("interviewMode").textContent = "Text interview";
  setChatStatus("responding", "Text interview fallback active");
});

showView("landing");
