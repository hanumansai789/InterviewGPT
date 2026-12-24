# InterviewGPT — Windows Setup

A voice-driven mock interview web app. Pick a role, get asked 10 questions
one at a time — read aloud with **Piper TTS** — type your answers, and get
an overall score once you're done.

**Stack:** FastAPI (backend) · MongoDB via pymongo (users + final reports) ·
Groq (`llama-3.3-70b-versatile`, via the OpenAI-compatible client) for
question generation and scoring · Piper TTS for voice · plain HTML/CSS/JS
frontend, no build step.

All commands below are for **PowerShell** (or Command Prompt where noted).

---

## How it works

1. `POST /start-interview` — creates a session (`sessions\<id>.json`),
   generates question 1, synthesizes it to speech, returns the question +
   audio URL.
2. The frontend plays the audio and unlocks the answer box once playback
   ends.
3. `POST /next-answer` — pairs your typed answer with the pending
   question, appends `{question, answer}` to the session's JSON file,
   and returns question N+1 (+ audio) — or `{"complete": true}` after 10.
4. `GET /interview-report/{session_id}` — once all 10 are answered, reads
   the JSON transcript and asks the AI to grade the whole interview in
   one pass: overall score, technical/communication/confidence, and
   strengths/improvements. Also saved to MongoDB (`attempts` collection).

---

## Setup

### 1. Install Python
Get Python 3.10+ from https://www.python.org/downloads/windows/
During install, check **"Add python.exe to PATH"**.

Verify:
```powershell
python --version
```

### 2. Install project dependencies
```powershell
cd C:\path\to\project
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
You should see `(venv)` at the start of your prompt once activated.

> If PowerShell blocks the activation script with an execution-policy
> error, run this once (as your normal user, not admin):
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
> ```

### 3. Install and start MongoDB
Download the MongoDB Community installer from
https://www.mongodb.com/try/download/community and run it — choose
**"Install as a Windows Service"** during setup so it starts
automatically and listens on `mongodb://localhost:27017`.

Check it's running:
```powershell
Get-Service -Name MongoDB
```

Alternative (no install): use Docker Desktop for Windows:
```powershell
docker run -d -p 27017:27017 mongo
```

### 4. Add your Groq API key
Create a file named `.env` in the project folder (same folder as
`main.py`) containing:
```
GROQ_API_KEY=your_groq_key_here
```
Get a free key at https://console.groq.com

> Windows Notepad may save this as `.env.txt`. In File Explorer, turn on
> **View → Show → File name extensions** so you can confirm/rename it to
> exactly `.env`.

### 5. Download the Piper voice model (one-time)
```powershell
mkdir voices
cd voices
python -m piper.download_voices en_US-lessac-medium
cd ..
```
This creates `voices\en_US-lessac-medium.onnx` and `.onnx.json`, which is
where `tts.py` looks by default. Override the path with the
`PIPER_MODEL_PATH` environment variable if you keep voices elsewhere. If
the model isn't found, the app still works — questions just won't have
audio (check the terminal for a `TTS skipped` message).

### 6. Run the backend
```powershell
uvicorn main:app --reload
```
Check `http://127.0.0.1:8000` in a browser — you should see
`{"message": "InterviewGPT Backend Running"}`.

Keep this terminal window open while you use the app.

### 7. Open the frontend
No build step needed. Either double-click `index.html` in File Explorer,
or serve it from a second terminal (new PowerShell window, dependencies
already installed so no need to activate the venv here):
```powershell
cd C:\path\to\project
python -m http.server 5500
```
then visit `http://127.0.0.1:5500/index.html`.

If your backend runs somewhere other than `127.0.0.1:8000`, update
`BACKEND_URL` near the top of `script.js` to match.

---

## Using it

Log in (or **Skip to dashboard (demo)**) → pick a role → **Start
interview**. The question plays as audio automatically; once it finishes,
the answer box unlocks. Answer all 10, then click **View results**.

---

## Project structure

```
main.py            FastAPI app — all routes
ai.py               Groq calls: generate_question, evaluate_answer, evaluate_full_interview
tts.py              Piper TTS wrapper — text -> WAV file
sessions.py         JSON-file session store (one file per interview)
database.py         MongoDB connection (users, attempts collections)
index.html/js/css   Frontend (static, no build step)
requirements.txt    Python dependencies
sessions\           Auto-created — one JSON transcript per interview
audio\              Auto-created — generated question WAV files
voices\             You create this — Piper voice model files
```

---

## Troubleshooting (Windows-specific)

- **`python` not recognized** — Python wasn't added to PATH during
  install. Re-run the installer and check "Add python.exe to PATH", or
  add it manually via System Properties → Environment Variables.
- **PowerShell won't run `venv\Scripts\activate`** — run
  `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then retry.
  In plain Command Prompt (`cmd.exe`) instead, use
  `venv\Scripts\activate.bat`.
- **MongoDB connection refused** — check the service is running with
  `Get-Service -Name MongoDB`; start it with
  `Start-Service -Name MongoDB` if it's stopped.
- **No audio plays / "Replay question" needed** — browsers (including
  Edge/Chrome on Windows) often block autoplay until you've interacted
  with the page once. Click Replay once; it plays fine after that.
- **"Couldn't reach the backend"** — confirm the `uvicorn` terminal is
  still open and `BACKEND_URL` in `script.js` matches its address.
- **"TTS skipped" in the terminal** — the Piper voice model isn't in
  `voices\` (or `PIPER_MODEL_PATH` is wrong). Re-run the download step.
- **Antivirus/Windows Defender flags the Piper `.onnx` download** — this
  is a common false positive for ML model files; allow it or add an
  exclusion for the `voices\` folder.
