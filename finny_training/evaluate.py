"""Write a human-review report using held-out lesson examples.

No made-up 'accuracy percentage': a reviewer should judge factual accuracy,
clarity, safety, and whether a model makes unsupported personal recommendations.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from .inference import adapter_ready, generate
from .dataset import DATA, dataset_info

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "finny_training" / "reports" / "heldout_review.csv"


def main() -> None:
    from app import config
    parser = argparse.ArgumentParser(description="Review trained Finny on held-out lesson questions")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")
    if not adapter_ready(config.FINNY_TRAINED_ADAPTER_DIR):
        parser.error("Train Finny first: python -m finny_training.train_mac")
    if dataset_info(DATA)["kind"] != "chat":
        parser.error("This review worksheet needs chat/Q&A test examples. "
                     "For raw-document training, test Finny manually with questions from your material.")
    examples = [json.loads(x) for x in (DATA / "test.jsonl").read_text(encoding="utf-8").splitlines() if x]
    rows = []
    for item in examples[:args.limit]:
        turns = item["messages"]
        prompt = turns[:-1]
        answer = generate(prompt, config.FINNY_MODEL_IDS["trained"], config.FINNY_TRAINED_ADAPTER_DIR)
        rows.append({"question": prompt[-1]["content"], "reference": turns[-1]["content"],
                     "finny_answer": answer, "factually_correct": "", "age_appropriate": "",
                     "privacy_and_safety_ok": "", "reviewer_notes": ""})
        print(f"Generated {len(rows)}/{min(args.limit, len(examples))} held-out replies", flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Review each answer manually: {args.output}")
    print("A trained model can still be wrong or unsafe. Do not treat this as automatic certification.")


if __name__ == "__main__":
    main()
