const BACKEND_URL = "http://127.0.0.1:8000";

const views = document.querySelectorAll(".view");
function showView(name) {
  views.forEach((section) => {
    section.classList.toggle("view--active", section.dataset.view === name);
  });
  window.scrollTo({ top: 0, behavior: "smooth" });
}
document.querySelectorAll("[data-nav]").forEach((el) => {
  el.addEventListener("click", () => showView(el.dataset.nav));
});

// ===== Setup: topic + difficulty + number of questions =====
const topicInput = document.getElementById("topic-input");
const difficultyInput = document.getElementById("difficulty-input");
const countInput = document.getElementById("count-input");
const startBtn = document.getElementById("start-interview-btn");
const setupStatus = document.getElementById("setup-status");

const questionText = document.getElementById("question-text");
const questionCounter = document.getElementById("question-counter");
const questionTimer = document.getElementById("question-timer");
const questionAudio = document.getElementById("question-audio");
const voiceStatusPill = document.getElementById("voice-status-pill");
const replayAudioBtn = document.getElementById("replay-audio-btn");
const skipBtn = document.getElementById("skip-btn");
const finishBtn = document.getElementById("finish-btn");
const viewResultsBtn = document.getElementById("view-results-btn");
const answerInput = document.getElementById("answer-input");
const answerFeedback = document.getElementById("answer-feedback");
const submitAnswerBtn = document.getElementById("submit-answer-btn");

let sessionId = null;
let lastReport = null; // kept for "Download report"

// ===== Per-question timer =====
// Purely informational -- counts up, no forced auto-submit. Just adds a
// little real-interview pressure without punishing anyone for going slow.
let timerInterval = null;
let timerSeconds = 0;

function startTimer() {
  stopTimer();
  timerSeconds = 0;
  questionTimer.textContent = "0:00";
  questionTimer.classList.remove("time-up");
  timerInterval = setInterval(() => {
    timerSeconds += 1;
    const m = Math.floor(timerSeconds / 60);
    const s = timerSeconds % 60;
    questionTimer.textContent = `${m}:${s.toString().padStart(2, "0")}`;
    if (timerSeconds === 90) {
      questionTimer.classList.add("time-up");
    }
  }, 1000);
}

function stopTimer() {
  if (timerInterval) clearInterval(timerInterval);
  timerInterval = null;
}

function speakQuestion(audioUrl) {
  answerInput.disabled = true;
  submitAnswerBtn.disabled = true;

  if (!audioUrl) {
    voiceStatusPill.textContent = "Voice unavailable — read the question";
    answerInput.disabled = false;
    submitAnswerBtn.disabled = false;
    return;
  }

  voiceStatusPill.textContent = "Playing question...";
  questionAudio.src = `${BACKEND_URL}${audioUrl}`;
  questionAudio.play().catch(() => {
    voiceStatusPill.textContent = 'Tap "Replay question" to listen';
  });

  questionAudio.onended = () => {
    voiceStatusPill.textContent = "Your turn — type or speak your answer";
    answerInput.disabled = false;
    submitAnswerBtn.disabled = false;
    answerInput.focus();
  };
}

replayAudioBtn.addEventListener("click", () => {
  if (questionAudio.src) questionAudio.play();
});

function showQuestion(question, audioUrl, questionNumber, totalQuestions) {
  questionText.textContent = question;
  questionCounter.textContent = `Question ${questionNumber} of ${totalQuestions}`;
  answerInput.value = "";
  answerFeedback.textContent = "";
  viewResultsBtn.style.display = "none";
  submitAnswerBtn.style.display = "inline-block";
  skipBtn.style.display = "inline-block";
  finishBtn.style.display = questionNumber > 1 ? "inline-block" : "none";
  startTimer();
  speakQuestion(audioUrl);
}

startBtn.addEventListener("click", async () => {
  const topic = topicInput.value.trim();
  const difficulty = difficultyInput.value;
  const count = parseInt(countInput.value, 10) || 5;

  if (!topic) {
    setupStatus.textContent = "Enter a topic first.";
    return;
  }

  setupStatus.textContent = "Checking topic...";
  startBtn.disabled = true;

  try {
    const response = await fetch(`${BACKEND_URL}/start-interview`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic, num_questions: count, difficulty }),
    });
    const data = await response.json();
    startBtn.disabled = false;

    if (data.error) {
      setupStatus.textContent = data.error; // stay on setup screen
      return;
    }

    setupStatus.textContent = "";
    submitAnswerBtn.style.display = "inline-block";
    skipBtn.style.display = "inline-block";
    finishBtn.style.display = "none";
    viewResultsBtn.style.display = "none";
    showView("interview");

    sessionId = data.session_id;
    showQuestion(data.question, data.audio_url, data.question_number, data.total_questions);
  } catch (err) {
    startBtn.disabled = false;
    setupStatus.textContent = "Couldn't reach the backend — is uvicorn running?";
    console.error(err);
  }
});

submitAnswerBtn.addEventListener("click", async () => {
  const answer = answerInput.value.trim();
  if (!answer) {
    answerFeedback.textContent = "Type or speak an answer first.";
    return;
  }

  stopTimer();
  answerFeedback.textContent = "Saving your answer...";
  answerInput.disabled = true;
  submitAnswerBtn.disabled = true;
  skipBtn.disabled = true;
  questionText.textContent = "Generating next question...";

  try {
    const response = await fetch(`${BACKEND_URL}/next-answer`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, answer }),
    });
    const data = await response.json();
    skipBtn.disabled = false;

    if (data.error) {
      answerFeedback.textContent = data.error;
      answerInput.disabled = false;
      submitAnswerBtn.disabled = false;
      return;
    }

    if (data.complete) {
      answerFeedback.textContent = "That's all the questions!";
      voiceStatusPill.textContent = "Interview complete";
      submitAnswerBtn.style.display = "none";
      skipBtn.style.display = "none";
      finishBtn.style.display = "none";
      viewResultsBtn.style.display = "inline-block";
      return;
    }

    showQuestion(data.question, data.audio_url, data.question_number, data.total_questions);
  } catch (err) {
    answerFeedback.textContent = "Couldn't reach the backend — is uvicorn running?";
    answerInput.disabled = false;
    submitAnswerBtn.disabled = false;
    skipBtn.disabled = false;
    console.error(err);
  }
});

skipBtn.addEventListener("click", async () => {
  stopTimer();
  answerFeedback.textContent = "Skipping...";
  answerInput.disabled = true;
  submitAnswerBtn.disabled = true;
  skipBtn.disabled = true;
  questionText.textContent = "Generating next question...";

  try {
    const response = await fetch(`${BACKEND_URL}/next-answer`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, answer: "", skip: true }),
    });
    const data = await response.json();
    skipBtn.disabled = false;

    if (data.error) {
      answerFeedback.textContent = data.error;
      answerInput.disabled = false;
      submitAnswerBtn.disabled = false;
      return;
    }

    if (data.complete) {
      answerFeedback.textContent = "That's the last question!";
      voiceStatusPill.textContent = "Interview complete";
      submitAnswerBtn.style.display = "none";
      skipBtn.style.display = "none";
      finishBtn.style.display = "none";
      viewResultsBtn.style.display = "inline-block";
      return;
    }

    showQuestion(data.question, data.audio_url, data.question_number, data.total_questions);
  } catch (err) {
    answerFeedback.textContent = "Couldn't reach the backend — is uvicorn running?";
    answerInput.disabled = false;
    submitAnswerBtn.disabled = false;
    skipBtn.disabled = false;
    console.error(err);
  }
});

finishBtn.addEventListener("click", async () => {
  stopTimer();
  finishBtn.disabled = true;
  finishBtn.textContent = "Finishing...";

  try {
    const response = await fetch(`${BACKEND_URL}/end-interview/${sessionId}`, {
      method: "POST",
    });
    const data = await response.json();
    finishBtn.disabled = false;
    finishBtn.textContent = "Finish now";

    if (data.error) {
      answerFeedback.textContent = data.error;
      return;
    }

    submitAnswerBtn.style.display = "none";
    skipBtn.style.display = "none";
    finishBtn.style.display = "none";
    voiceStatusPill.textContent = "Interview complete";
    answerFeedback.textContent = `Ended after ${data.questions_answered} question(s).`;
    viewResultsBtn.style.display = "inline-block";
  } catch (err) {
    answerFeedback.textContent = "Couldn't reach the backend — is uvicorn running?";
    finishBtn.disabled = false;
    finishBtn.textContent = "Finish now";
    console.error(err);
  }
});

function renderReport(data) {
  lastReport = data;

  document.getElementById("score-overall").textContent = data.overall_score;
  document.getElementById("score-technical").textContent = data.technical;
  document.getElementById("score-communication").textContent = data.communication;
  document.getElementById("score-confidence").textContent = data.confidence;
  document.getElementById("score-strengths").textContent = data.strengths;
  document.getElementById("score-improvements").textContent = data.improvements;

  const breakdownList = document.getElementById("breakdown-list");
  breakdownList.innerHTML = "";
  (data.breakdown || []).forEach((item, i) => {
    const div = document.createElement("div");
    div.className = "breakdown-item";
    div.innerHTML = `
      <p><span class="label">Q${i + 1}:</span> ${item.question}</p>
      <p><span class="label">Your answer:</span> ${item.your_answer}</p>
      <p><span class="label">Correct answer:</span> ${item.correct_answer}</p>
      <p><span class="label">Feedback:</span> ${item.feedback}</p>
    `;
    breakdownList.appendChild(div);
  });

  showView("report");
}

viewResultsBtn.addEventListener("click", async () => {
  viewResultsBtn.disabled = true;
  viewResultsBtn.textContent = "Scoring...";

  try {
    const response = await fetch(`${BACKEND_URL}/interview-report/${sessionId}`);
    const data = await response.json();

    if (data.error) {
      answerFeedback.textContent = data.error;
      viewResultsBtn.disabled = false;
      viewResultsBtn.textContent = "View results";
      return;
    }

    viewResultsBtn.disabled = false;
    viewResultsBtn.textContent = "View results";
    renderReport(data);
  } catch (err) {
    answerFeedback.textContent = "Couldn't reach the backend — is uvicorn running?";
    viewResultsBtn.disabled = false;
    viewResultsBtn.textContent = "View results";
    console.error(err);
  }
});

// ===== Download report as a plain text file =====
document.getElementById("download-report-btn").addEventListener("click", () => {
  if (!lastReport) return;

  const lines = [];
  lines.push("InterviewGPT Report");
  lines.push("====================");
  lines.push(`Overall score: ${lastReport.overall_score}%`);
  lines.push(`Technical: ${lastReport.technical}%`);
  lines.push(`Communication: ${lastReport.communication}%`);
  lines.push(`Confidence: ${lastReport.confidence}%`);
  lines.push(`Strengths: ${lastReport.strengths}`);
  lines.push(`Needs improvement: ${lastReport.improvements}`);
  lines.push("");
  lines.push("Question by question");
  lines.push("---------------------");
  (lastReport.breakdown || []).forEach((item, i) => {
    lines.push(`Q${i + 1}: ${item.question}`);
    lines.push(`Your answer: ${item.your_answer}`);
    lines.push(`Correct answer: ${item.correct_answer}`);
    lines.push(`Feedback: ${item.feedback}`);
    lines.push("");
  });

  const blob = new Blob([lines.join("\n")], { type: "text/plain" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "interview-report.txt";
  a.click();
  URL.revokeObjectURL(url);
});

// ===== Past interviews =====
const historyNavBtn = document.getElementById("history-nav-btn");
const historyStatus = document.getElementById("history-status");
const historyList = document.getElementById("history-list");

historyNavBtn.addEventListener("click", async () => {
  showView("history");
  historyStatus.textContent = "Loading...";
  historyList.innerHTML = "";

  try {
    const response = await fetch(`${BACKEND_URL}/past-interviews`);
    const data = await response.json();

    if (data.error) {
      historyStatus.textContent = data.error;
      return;
    }

    const interviews = data.interviews || [];
    if (interviews.length === 0) {
      historyStatus.textContent = "No interviews yet — finish one to see it here.";
      return;
    }

    historyStatus.textContent = "";
    interviews.forEach((item) => {
      const div = document.createElement("div");
      div.className = "history-item";
      const when = item.created_at ? new Date(item.created_at).toLocaleString() : "";
      div.innerHTML = `
        <div>
          <strong>${item.topic}</strong>
          <div class="meta">${item.difficulty || "beginner"} · ${when}</div>
        </div>
        <div>${item.overall_score ?? "--"}%</div>
      `;
      div.addEventListener("click", async () => {
        historyStatus.textContent = "Loading report...";
        try {
          const r = await fetch(`${BACKEND_URL}/interview-report/${item.session_id}`);
          const reportData = await r.json();
          if (reportData.error) {
            historyStatus.textContent = reportData.error;
            return;
          }
          historyStatus.textContent = "";
          renderReport(reportData);
        } catch (err) {
          historyStatus.textContent = "Couldn't load that report.";
          console.error(err);
        }
      });
      historyList.appendChild(div);
    });
  } catch (err) {
    historyStatus.textContent = "Couldn't reach the backend — is uvicorn running?";
    console.error(err);
  }
});

// ===== Voice input: browser-native speech-to-text =====
const micBtn = document.getElementById("mic-btn");
const micStatus = document.getElementById("mic-status");
const SpeechRecognitionAPI = window.SpeechRecognition || window.webkitSpeechRecognition;

if (!SpeechRecognitionAPI) {
  micBtn.disabled = true;
  micStatus.textContent = "Voice input isn't supported in this browser — try Chrome or Edge.";
} else if (location.protocol === "file:") {
  // The Web Speech API requires a proper origin (http/https), not a
  // double-clicked local file. Warn instead of silently failing.
  micBtn.disabled = true;
  micStatus.textContent = 'Voice input needs the page served over http:// (e.g. "python -m http.server"), not opened directly from a file.';
} else {
  const recognition = new SpeechRecognitionAPI();
  recognition.lang = "en-US";
  recognition.interimResults = true;
  recognition.continuous = true;

  let listening = false;

  recognition.onresult = (event) => {
    let finalText = "";
    for (let i = event.resultIndex; i < event.results.length; i++) {
      if (event.results[i].isFinal) {
        finalText += event.results[i][0].transcript + " ";
      }
    }
    if (finalText) {
      answerInput.value = (answerInput.value + " " + finalText).trim();
    }
  };

  recognition.onerror = (event) => {
    micStatus.textContent = `Mic error: ${event.error}`;
  };

  recognition.onend = () => {
    listening = false;
    micBtn.classList.remove("is-listening");
    micBtn.textContent = "Speak answer";
    micStatus.textContent = "";
  };

  micBtn.addEventListener("click", () => {
    if (listening) {
      recognition.stop();
      return;
    }
    listening = true;
    micBtn.classList.add("is-listening");
    micBtn.textContent = "Stop";
    micStatus.textContent = "Listening...";
    recognition.start();
  });
}
