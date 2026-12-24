"""
Interview sessions, stored as one JSON file per session under sessions/.

Each file looks like:
{
  "session_id": "...",
  "topic": "Python basics",
  "total_questions": 5,
  "qa": [
    {"question": "...", "answer": "..."},
    ...
  ],
  "pending_question": "...",   // the question the user hasn't answered yet
  "report": { ... }            // filled in once /interview-report runs
}

Using plain JSON files (rather than only Mongo) so each interview's
question/answer transcript is easy to inspect, re-score, or hand to a
different AI call later.
"""

import json
import uuid
from pathlib import Path

SESSIONS_DIR = Path("sessions")
SESSIONS_DIR.mkdir(exist_ok=True)

DEFAULT_TOTAL_QUESTIONS = 5


def _path(session_id: str) -> Path:
    return SESSIONS_DIR / f"{session_id}.json"


def create_session(topic: str, first_question: str, total_questions: int, difficulty: str = "beginner") -> str:
    session_id = uuid.uuid4().hex
    data = {
        "session_id": session_id,
        "topic": topic,
        "difficulty": difficulty,
        "total_questions": total_questions,
        "qa": [],
        "pending_question": first_question,
        "report": None,
    }
    _path(session_id).write_text(json.dumps(data, indent=2))
    return session_id


def load_session(session_id: str) -> dict:
    path = _path(session_id)
    if not path.exists():
        raise FileNotFoundError(f"No interview session '{session_id}'")
    return json.loads(path.read_text())


def save_session(data: dict) -> None:
    _path(data["session_id"]).write_text(json.dumps(data, indent=2))


def record_answer_and_set_next(session_id: str, answer: str, next_question: str | None) -> dict:
    """Pair the pending question with the given answer, then either store
    the next question as pending, or clear it if the interview is done."""
    data = load_session(session_id)
    data["qa"].append({"question": data["pending_question"], "answer": answer})
    data["pending_question"] = next_question
    save_session(data)
    return data


def is_complete(data: dict) -> bool:
    return len(data["qa"]) >= data["total_questions"]


def end_early(session_id: str) -> dict:
    """Lock in whatever's been answered so far as the full interview,
    so is_complete() becomes true even before reaching total_questions."""
    data = load_session(session_id)
    data["total_questions"] = len(data["qa"])
    data["pending_question"] = None
    save_session(data)
    return data
