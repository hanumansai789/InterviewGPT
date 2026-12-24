import os
import re
import json
import random
from dotenv import load_dotenv
from openai import OpenAI

# Groq's API speaks the same "shape" as OpenAI's, so we reuse the
# OpenAI client, just point it at Groq's URL and use a Groq API key.
load_dotenv()
client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)


def _extract_json(raw: str) -> dict:
    """Try to parse `raw` as JSON. If the model wrapped it in extra text
    (e.g. "Sure! {...}"), pull out the first {...} block and parse that
    instead. Raises json.JSONDecodeError if nothing usable is found.
    """
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            raise
        return json.loads(match.group(0))


def _chat_json(messages: list, temperature: float = 0) -> dict:
    """Call the model expecting a JSON reply, with one retry if the first
    attempt doesn't parse (models occasionally add stray text)."""
    for attempt in range(2):
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            temperature=temperature,
            messages=messages,
        )
        raw = response.choices[0].message.content.strip()
        try:
            return _extract_json(raw)
        except json.JSONDecodeError:
            if attempt == 1:
                raise ValueError(f"AI didn't return valid JSON: {raw[:200]}")
            # Retry once, reminding it more forcefully.
            messages = messages + [
                {"role": "assistant", "content": raw},
                {"role": "user", "content": "That wasn't valid JSON. Reply with ONLY the JSON object, nothing else."},
            ]


def is_valid_topic(topic: str) -> bool:
    """Ask the AI whether `topic` is a reasonable subject for a technical
    or professional-communication mock interview (e.g. "Python", "SQL
    joins", "public speaking", "behavioral interview questions") as
    opposed to something unrelated (a language to learn, a hobby, a
    general knowledge subject, etc).
    """
    try:
        result = _chat_json([
            {
                "role": "system",
                "content": (
                    "You decide whether a topic is appropriate for a "
                    "TECHNICAL or PROFESSIONAL-COMMUNICATION mock job "
                    "interview. Valid examples: programming languages/"
                    "frameworks, databases, cloud platforms, computer "
                    "science fundamentals, system design, HR/behavioral "
                    "interview questions, English communication skills, "
                    "public speaking, workplace scenarios. NOT valid: "
                    "unrelated languages to learn (e.g. Hindi, Spanish "
                    "as a language), hobbies, general trivia, entertainment, "
                    "or anything unrelated to technical or professional "
                    "interview prep. Reply with ONLY valid JSON, no other "
                    'text: {"valid": true} or {"valid": false}'
                ),
            },
            {"role": "user", "content": f"Topic: {topic}"},
        ])
        return bool(result.get("valid", False))
    except (json.JSONDecodeError, ValueError):
        return False


DIFFICULTY_GUIDANCE = {
    "beginner": (
        "BASIC, foundational questions -- the kind a beginner studying "
        "this topic would be able to answer. Avoid advanced or tricky "
        "questions."
    ),
    "intermediate": (
        "MODERATE-difficulty questions -- assume the candidate has some "
        "hands-on experience, but keep it short of expert-level edge "
        "cases."
    ),
    "advanced": (
        "CHALLENGING questions that would come up in a senior-level "
        "interview -- deeper trade-offs, edge cases, and design "
        "decisions are fair game."
    ),
}


def generate_question(
    topic: str,
    previous_questions: list[str] | None = None,
    difficulty: str = "beginner",
) -> str:
    """Ask the AI for a single interview question on the given topic, at
    the requested difficulty level.

    previous_questions: questions already asked this session, so the AI
    doesn't repeat itself.

    A random seed number is slipped into the prompt (and the model is run
    at a higher temperature) purely to stop it from defaulting to the same
    "obvious" first question every time a fresh session starts.
    """
    previous_questions = previous_questions or []
    difficulty_note = DIFFICULTY_GUIDANCE.get(difficulty, DIFFICULTY_GUIDANCE["beginner"])

    avoid_note = ""
    if previous_questions:
        already_asked = "\n".join(f"- {q}" for q in previous_questions)
        avoid_note = (
            "\n\nQuestions already asked this session (do NOT repeat these "
            f"or ask something nearly identical):\n{already_asked}"
        )

    seed = random.randint(1, 100000)

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        temperature=1.1,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a friendly interviewer conducting a practice "
                    "(mock) interview. Ask exactly one clear question "
                    f"about the given topic. {difficulty_note} Vary which "
                    "question you pick each time rather than always "
                    "choosing the single most common one. Keep it concise "
                    "and answerable in a few sentences. Return only the "
                    "question, nothing else." + avoid_note
                ),
            },
            {
                "role": "user",
                "content": f"Topic: {topic}\n(session token: {seed})",
            },
        ],
    )
    return response.choices[0].message.content.strip()


def evaluate_full_interview(topic: str, qa_pairs: list) -> dict:
    """Ask the AI to grade an entire finished interview and return a full
    report, including the ideal/correct answer for each question.

    Returns a dict shaped like:
    {
      "overall_score": 82,
      "technical": 80,
      "communication": 75,
      "confidence": 85,
      "strengths": "...",
      "improvements": "...",
      "breakdown": [
        {
          "question": "...",
          "your_answer": "...",
          "correct_answer": "...",
          "feedback": "..."
        },
        ...
      ]
    }
    """
    transcript = "\n\n".join(
        f"Q{i+1}: {pair['question']}\nA{i+1}: {pair['answer']}"
        for i, pair in enumerate(qa_pairs)
    )

    return _chat_json([
        {
            "role": "system",
            "content": (
                "You are an interviewer reviewing a full transcript of "
                f"{len(qa_pairs)} interview questions and answers on "
                f"the topic '{topic}'. Some answers may be marked as "
                "skipped -- treat those as unanswered, not wrong, and "
                "don't heavily penalize confidence/communication for "
                "a skip. For EACH question, also write a short, "
                "correct model answer a beginner could learn from. "
                "Reply with ONLY valid JSON, no other text, in this "
                'exact shape: {"overall_score": <integer 0-100>, '
                '"technical": <integer 0-100>, "communication": '
                '<integer 0-100>, "confidence": <integer 0-100>, '
                '"strengths": "<one short sentence>", "improvements": '
                '"<one short sentence>", "breakdown": [{"question": '
                '"<the question>", "your_answer": "<the candidate\'s '
                'answer, or (Skipped) if skipped>", "correct_answer": '
                '"<short correct/ideal answer>", "feedback": "<one '
                'short sentence>"}, ...one entry per question...]}'
            ),
        },
        {"role": "user", "content": transcript},
    ])
