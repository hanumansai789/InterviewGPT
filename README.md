# InterviewGPT

An AI-powered mock interview web app. FastAPI backend, MongoDB for storage,
vanilla HTML/CSS/JS frontend, Groq (Llama 3.3) for AI question generation
and answer scoring.

## Project structure

```
InterviewGPT/
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── backend/
│   ├── main.py          # FastAPI app and all API routes
│   ├── database.py       # MongoDB connection + collections
│   ├── ai.py              # Groq calls: generate_question, evaluate_answer
│   └── .env               # GROQ_API_KEY (never commit this)
├── uploads/                # for resume uploads (Phase 10, not built yet)
└── requirements.txt
```

## Setup

1. Install MongoDB and make sure it's running:
   ```powershell
   Get-Service -Name MongoDB
   Start-Service -Name MongoDB   # if it's stopped
   ```

2. Install Python packages:
   ```powershell
   pip install -r requirements.txt
   pip install --upgrade openai python-dotenv
   ```

3. Create `backend/.env` with your Groq API key
   (get one free at https://console.groq.com/keys):
   ```
   GROQ_API_KEY=your_key_here
   ```

4. Run the backend:
   ```powershell
   cd backend
   python -m uvicorn main:app --reload
   ```
   You should see `InterviewGPT Backend Running` at http://127.0.0.1:8000

5. Open `frontend/index.html` directly in your browser.

## What's built so far

- [x] Phase 0 — project structure
- [x] Phase 1 — static frontend (all 5 screens)
- [x] Phase 2 — FastAPI backend running
- [x] Phase 3 — frontend/backend connected via fetch()
- [x] Phase 4 — MongoDB: registration stores users (password hashed)
- [x] Phase 5 — real login, checked against MongoDB
- [x] Phase 6 — dashboard (role selection, personalized greeting)
- [x] Phase 7 — AI generates a real interview question per role (Groq)
- [x] Phase 8 — AI scores submitted answers, stored in MongoDB
- [ ] Phase 9 — final report screen shows real aggregated scores
- [ ] Phase 10 — resume upload
- [ ] Phase 11 — voice interview
- [ ] Phase 12 — UI polish

## API endpoints (backend/main.py)

| Method | Path                | Purpose                                  |
|--------|----------------------|-------------------------------------------|
| GET    | `/`                  | Health check                              |
| GET    | `/ping`              | Health check                              |
| POST   | `/register`          | Create a user (name, email, password)     |
| POST   | `/login`             | Check email/password against MongoDB      |
| POST   | `/generate-question` | Get an AI question for a role             |
| POST   | `/submit-answer`     | Score an answer, store it in MongoDB      |

## Known issues / things to debug

- Answer scoring can hang if the AI response isn't valid JSON, or if the
  Groq request is slow — check the uvicorn terminal for the actual error
  when this happens.

## Screenshot

![InterviewGPT](docs/screenshot.png)
