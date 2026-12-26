"""Bounded, editorial-only financial concept reference for the local tutor."""
from functools import lru_cache
from pathlib import Path
import json
import re

@lru_cache(maxsize=1)
def _cards():
    return tuple(json.loads((Path(__file__).parent / "content" / "academy_reference.json").read_text(encoding="utf-8")))

def _normalize(value):
    return " ".join(re.findall(r"[a-z0-9]+", str(value).lower()))

def relevant_cards(message, maximum=3):
    """Only return curated cards; never echo the original user message."""
    normalized = " " + _normalize(str(message)[:2000]) + " "
    matches = []
    for index, card in enumerate(_cards()):
        scores = [len(_normalize(alias).split()) * 100 + len(alias)
                  for alias in card["aliases"] if " " + _normalize(alias) + " " in normalized]
        if scores:
            matches.append((-max(scores), index, card))
    # More specific phrases take precedence, stable tie-breaking.
    matches.sort(key=lambda item: (item[0], item[1]))
    return tuple(card for _, _, card in matches[:max(0, min(3, maximum))])

def reference_context(message, assessment=False):
    cards = relevant_cards(message)
    if not cards:
        return ""
    lines = ["\nEditorial financial-literacy reference. Explain the concept in your own words. These cards do not establish current rates or individualized advice."]
    for card in cards:
        lines.append(f'{card["title"]}: {card["definition"]}')
        if not assessment:
            lines.append("Fictional example: " + card["example"])
    if assessment:
        lines.append("During assessment, give a different illustrative example, never the answer.")
    return "\n".join(lines)[:3000]
