"""Small, deterministic retrieval of trusted Finnvest lesson explanations.

This is not training: it supplies context from the authored lessons to a
trained local model, improving factual grounding without sending user records.
Quiz answers and private data are never retrieved.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "app" / "content"
STOP = frozenset("what why how when where which who does did can you me my the a an is are to for in of on and or with about explain help please do i money financial learn".split())


def _tokens(text: str) -> set[str]:
    return {word for word in re.findall(r"[a-z]{3,}", text.lower()) if word not in STOP}


@lru_cache(maxsize=1)
def _lessons() -> list[dict]:
    titles = json.loads((CONTENT / "_lesson_titles.json").read_text(encoding="utf-8"))
    out = []
    for number in range(1, 51):
        content = json.loads((CONTENT / f"lesson_{number:03d}.json").read_text(encoding="utf-8"))
        title = titles[str(number)]
        searchable = " ".join([title, content["summary"]] + [s["heading"] + " " + s["takeaway"] for s in content["sections"]])
        out.append({"number": number, "title": title, "tokens": _tokens(searchable),
                    "title_tokens": _tokens(title), "summary": content["summary"],
                    "sections": content["sections"]})
    return out


def lesson_reference(question: str, max_chars: int = 1700) -> str:
    words = _tokens(question)
    if not words:
        return ""
    ranked = []
    for lesson in _lessons():
        overlap = words & lesson["tokens"]
        score = len(overlap) + 3 * len(words & lesson["title_tokens"])
        if score >= 2:
            ranked.append((score, lesson))
    ranked.sort(key=lambda pair: (-pair[0], pair[1]["number"]))
    parts = []
    for _, lesson in ranked[:2]:
        # Reference is from trusted lesson explanation, never from answer keys.
        part = f"Lesson {lesson['number']}: {lesson['title']}. {lesson['summary']}"
        for section in lesson["sections"]:
            if words & _tokens(section["heading"] + " " + section["takeaway"]):
                part += f" {section['heading']}: {section['takeaway']}"
                break
        parts.append(part)
    return "\n".join(parts)[:max_chars]
