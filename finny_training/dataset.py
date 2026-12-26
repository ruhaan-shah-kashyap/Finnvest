"""Verify Finny's user-supplied MLX-LM datasets without mutating them."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


class DatasetError(ValueError):
    """A training file needs editing before it is safe to send to a trainer."""


def check_record(row: object, location: str = "record") -> str:
    if not isinstance(row, dict):
        raise DatasetError(f"{location}: expected a JSON object")
    if "messages" in row:
        turns = row["messages"]
        if not isinstance(turns, list) or len(turns) < 2:
            raise DatasetError(f"{location}: messages must have at least user and assistant turns")
        roles = [turn.get("role") for turn in turns if isinstance(turn, dict)]
        if len(roles) != len(turns) or roles[-1] != "assistant":
            raise DatasetError(f"{location}: last message must be from assistant")
        if roles[0] == "system":
            roles = roles[1:]
        if not roles or any(role != ("user" if i % 2 == 0 else "assistant")
                            for i, role in enumerate(roles)):
            raise DatasetError(f"{location}: expected alternating user / assistant messages")
        if not all(isinstance(t.get("content"), str) and t["content"].strip() for t in turns):
            raise DatasetError(f"{location}: all messages need nonempty text content")
        return "chat"
    if "text" in row:
        if not isinstance(row["text"], str) or not row["text"].strip():
            raise DatasetError(f"{location}: text must be nonempty")
        return "text"
    raise DatasetError(f"{location}: use messages (chat) or text (plain documents)")


def dataset_info(data_dir: Path = DATA, *, require_test: bool = True) -> dict:
    """Return counts/format; fail if files are missing, mixed, or invalid."""
    counts: dict[str, int] = {}
    kind: str | None = None
    for split in ("train", "valid", "test"):
        path = data_dir / f"{split}.jsonl"
        if not path.is_file():
            if split == "test" and not require_test:
                counts[split] = 0
                continue
            raise DatasetError(f"Missing {path.name} in {data_dir}. Add YOUR content first.")
        count = 0
        with path.open("r", encoding="utf-8") as stream:
            for line_no, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise DatasetError(f"{path.name}:{line_no} is not valid JSON: {exc.msg}") from exc
                this_kind = check_record(record, f"{path.name}:{line_no}")
                if kind and kind != this_kind:
                    raise DatasetError("Chat examples and raw documents cannot be mixed in one training run."
                                       " Import one kind at a time.")
                kind = this_kind
                count += 1
        if count == 0 and not (split == "test" and not require_test):
            raise DatasetError(f"{path.name} is empty")
        counts[split] = count
    return {"counts": counts, "kind": kind}


def validate_dataset(data_dir: Path = DATA) -> dict[str, int]:
    """Backwards-compatible count-only interface for older Finnvest helpers."""
    return dataset_info(data_dir)["counts"]
