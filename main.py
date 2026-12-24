from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from database import attempts_collection
from ai import generate_question, evaluate_full_interview, is_valid_topic
from tts import synthesize_to_file
import sessions

app = FastAPI()

# Without this, the browser blocks requests from your frontend
# because it's a different origin than the backend (127.0.0.1:8000).
# allow_origins=["*"] is fine for local development, not for production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serves every generated question's WAV file at http://127.0.0.1:8000/audio/<file>.wav
app.mount("/audio", StaticFiles(directory="audio"), name="audio")


@app.get("/")
def read_root():
    return {"message": "InterviewGPT Backend Running"}


@app.get("/ping")
def ping():
    return {"status": "ok"}


def _speak(text: str):
    """Try to synthesize `text` with Piper. Returns an /audio/... URL, or
    None if the voice model isn't set up yet -- callers degrade to
    text-only rather than failing the whole request."""
    try:
        filename = synthesize_to_file(text)
        return f"/audio/{filename}"
    except Exception as e:
        print(f"TTS skipped: {e}")
        return None


VALID_DIFFICULTIES = {"beginner", "intermediate", "advanced"}


class StartInterviewRequest(BaseModel):
    topic: str
    num_questions: int = sessions.DEFAULT_TOTAL_QUESTIONS
    difficulty: str = "beginner"


# Start a full voice interview on a user-chosen topic, difficulty, and
# number of questions. Creates a session JSON file, generates question 1,
# synthesizes it to speech, and hands back everything the frontend needs
# to play it and start listening for an answer.
@app.post("/start-interview")
def start_interview(req: StartInterviewRequest):
    num_questions = max(1, min(req.num_questions, 25))  # sane bounds
    difficulty = req.difficulty if req.difficulty in VALID_DIFFICULTIES else "beginner"

    try:
        if not is_valid_topic(req.topic):
            return {
                "error": (
                    "That doesn't look like a technical or communication-"
                    "skills topic. Try something like 'Python', 'SQL "
                    "joins', 'system design basics', or 'HR interview "
                    "questions'."
                )
            }
        question = generate_question(req.topic, difficulty=difficulty)
    except Exception as e:
        return {"error": f"AI request failed: {e}"}

    session_id = sessions.create_session(req.topic, question, num_questions, difficulty)

    return {
        "session_id": session_id,
        "question": question,
        "audio_url": _speak(question),
        "question_number": 1,
        "total_questions": num_questions,
    }


class NextAnswerRequest(BaseModel):
    session_id: str
    answer: str
    skip: bool = False


# The user's answer to the *current* pending question. We pair it with
# that question and append {question, answer} to the session's JSON
# file. If fewer than total_questions have been answered, generate +
# speak the next one; otherwise tell the frontend the interview is done.
@app.post("/next-answer")
def next_answer(req: NextAnswerRequest):
    try:
        data = sessions.load_session(req.session_id)
    except FileNotFoundError as e:
        return {"error": str(e)}

    topic = data["topic"]
    difficulty = data.get("difficulty", "beginner")
    answered_so_far = len(data["qa"]) + 1  # this answer included
    answer_text = "(Skipped — no answer provided)" if req.skip else req.answer

    # Every question asked so far, including the one just answered/skipped,
    # so the next question generated doesn't repeat any of them.
    previous_questions = [pair["question"] for pair in data["qa"]]
    if data.get("pending_question"):
        previous_questions.append(data["pending_question"])

    if answered_so_far >= data["total_questions"]:
        sessions.record_answer_and_set_next(req.session_id, answer_text, None)
        return {"complete": True, "question_number": answered_so_far}

    try:
        next_question = generate_question(topic, previous_questions, difficulty=difficulty)
    except Exception as e:
        return {"error": f"AI request failed: {e}"}

    sessions.record_answer_and_set_next(req.session_id, answer_text, next_question)

    return {
        "complete": False,
        "question": next_question,
        "audio_url": _speak(next_question),
        "question_number": answered_so_far + 1,
        "total_questions": data["total_questions"],
    }


# Lets the user stop before finishing all the questions and still get a
# report, scored only on whatever was actually answered.
@app.post("/end-interview/{session_id}")
def end_interview(session_id: str):
    try:
        data = sessions.end_early(session_id)
    except FileNotFoundError as e:
        return {"error": str(e)}
    return {"message": "Interview ended early.", "questions_answered": len(data["qa"])}


# Once all questions are answered, read the session's JSON transcript and
# ask the AI to grade the whole interview in one pass -- overall scores
# plus a per-question breakdown with correct answers. Cached back into
# the same JSON file, and also saved to MongoDB (with a timestamp so it
# can show up in /past-interviews).
@app.get("/interview-report/{session_id}")
def interview_report(session_id: str):
    try:
        data = sessions.load_session(session_id)
    except FileNotFoundError as e:
        return {"error": str(e)}

    if not sessions.is_complete(data):
        return {"error": f"Only {len(data['qa'])}/{data['total_questions']} questions answered so far."}

    if data.get("report"):
        return data["report"]

    try:
        report = evaluate_full_interview(data["topic"], data["qa"])
    except Exception as e:
        return {"error": f"AI request failed: {e}"}

    data["report"] = report
    sessions.save_session(data)

    attempts_collection.insert_one({
        "session_id": session_id,
        "topic": data["topic"],
        "difficulty": data.get("difficulty", "beginner"),
        "qa": data["qa"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        **report,
    })

    return report


# A simple list of past interviews for the "Past interviews" screen --
# just enough to show and let you reopen a full report.
@app.get("/past-interviews")
def past_interviews():
    docs = attempts_collection.find(
        {},
        {"_id": 0, "session_id": 1, "topic": 1, "difficulty": 1, "overall_score": 1, "created_at": 1},
    ).sort("created_at", -1).limit(20)
    return {"interviews": list(docs)}
