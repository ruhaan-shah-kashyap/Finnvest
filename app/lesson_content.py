"""
Lesson content schema + validation + loader.

Each lesson's content is stored as JSON on Lesson.content:

  {
    "intro": "optional short text shown before the questions",
    "questions": [
      {
        "id": "q1",
        "type": "multiple_choice",
        "prompt": "What is interest?",
        "choices": ["...", "...", "...", "..."],
        "answer": 2,                 # index into choices (NEVER sent to the client)
        "explanation": "shown after answering"
      }
    ]
  }

To add lessons: drop files named  lesson_001.json ... lesson_100.json  (number = global_order)
into app/content/ and restart. They are validated and loaded by seed().
See app/content/README.md.
"""
import json
from pathlib import Path
from typing import Annotated, Literal
from pydantic import BaseModel, Field, StrictInt, model_validator

ChoiceIndex = Annotated[StrictInt, Field(ge=0, le=5)]


CONTENT_DIR = Path(__file__).parent / "content"


class Question(BaseModel):
    id: str = Field(min_length=1, max_length=20)
    type: Literal["multiple_choice"] = "multiple_choice"
    prompt: str = Field(min_length=1, max_length=500)
    choices: list[str] = Field(min_length=2, max_length=6)
    answer: int
    explanation: str = Field(default="", max_length=600)

    @model_validator(mode="after")
    def _answer_in_range(self):
        if not 0 <= self.answer < len(self.choices):
            raise ValueError(f"question {self.id}: answer index out of range")
        return self


class LessonSection(BaseModel):
    heading: str = Field(min_length=3, max_length=120)
    body: str = Field(min_length=50, max_length=1800)
    takeaway: str = Field(min_length=10, max_length=240)


class LessonContent(BaseModel):
    intro: str = Field(default="", max_length=2000)
    sections: list[LessonSection] = Field(default_factory=list, max_length=8)
    example: str = Field(default="", max_length=1800)
    practice: str = Field(default="", max_length=1200)
    summary: str = Field(default="", max_length=600)
    questions: list[Question] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def _unique_ids(self):
        ids = [q.id for q in self.questions]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate question ids")
        return self


def questions_of(content: dict) -> list[dict]:
    return (content or {}).get("questions", []) or []


def public_view(content: dict) -> dict:
    """What the client may see: no answers, no explanations until graded."""
    if not content:
        return {}
    return {"adult_self_review": bool(content.get("adult_self_review")), "intro": content.get("intro", ""),
            "sections": content.get("sections", []),
            "example": content.get("example", ""),
            "practice": content.get("practice", ""),
            "summary": content.get("summary", ""),
            "questions": [{"id": q["id"], "type": q["type"], "prompt": q["prompt"],
                           "choices": q["choices"]} for q in questions_of(content)]}


def validate_answer_submission(content: dict, answers: dict[str, int]) -> None:
    """Reject malformed submitted answers; missing answers are permitted but score zero."""
    questions = {q["id"]: q for q in questions_of(content)}
    for question_id, choice in answers.items():
        if question_id not in questions:
            raise ValueError("Unknown question in submission")
        if type(choice) is not int or not 0 <= choice < len(questions[question_id]["choices"]):
            raise ValueError("Choice index out of range")


def grade(content: dict, answers: dict[str, int]) -> tuple[int, list[dict]]:
    """Returns (score 0-100, per-question feedback). Unanswered = wrong."""
    qs = questions_of(content)
    feedback, right = [], 0
    for q in qs:
        given = answers.get(q["id"])
        ok = type(given) is int and given == q["answer"]
        right += ok
        feedback.append({"id": q["id"], "correct": ok, "correct_answer": q["answer"],
                         "explanation": q.get("explanation", "")})
    return (round(100 * right / len(qs)) if qs else 0), feedback


def load_content_files() -> dict[int, dict]:
    """Reads app/content/lesson_NNN.json -> {global_order: validated content dict}."""
    out = {}
    for f in sorted(CONTENT_DIR.glob("lesson_*.json")):
        num = int(f.stem.split("_")[1])
        try:
            out[num] = LessonContent.model_validate(json.loads(f.read_text(encoding="utf-8"))).model_dump()
        except Exception as e:
            raise ValueError(f"{f.name}: {e}") from e
    return out
