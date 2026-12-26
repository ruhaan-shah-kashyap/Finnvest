"""Bring-your-own-data importer. Never fabricates answers or rewrites source text.

Supported sources: chat JSONL/JSON, question/answer CSV, raw TXT/MD/DOCX/PDF.
Text documents train with MLX's text format, while chat pairs use supervised
chat fine-tuning. Those two modes cannot be mixed in one training session.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from pathlib import Path

from .dataset import DATA, DatasetError, check_record, dataset_info

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "my_content"
EXTENSIONS = {".jsonl", ".json", ".csv", ".txt", ".md", ".docx", ".pdf"}
SPLIT_SEED = 20261113


def _str(row: dict, names: tuple[str, ...]) -> str | None:
    for name in names:
        value = row.get(name)
        if isinstance(value, str) and value.strip():
            return value
    return None


def _normalize(item: object, path: Path) -> dict:
    if not isinstance(item, dict):
        raise DatasetError(f"{path.name}: expected an object, not {type(item).__name__}")
    if "messages" in item or "text" in item:
        record = {"messages": item["messages"]} if "messages" in item else {"text": item["text"]}
        check_record(record, str(path))
        return record
    prompt = _str(item, ("question", "prompt", "instruction", "user"))
    answer = _str(item, ("answer", "completion", "response", "output", "assistant"))
    if not prompt or not answer:
        raise DatasetError(f"{path.name}: expected messages, text, or question/answer columns")
    # Use the words from the user's file exactly; create only the conversation envelope.
    record = {"messages": [{"role": "user", "content": prompt},
                           {"role": "assistant", "content": answer}]}
    check_record(record, str(path))
    return record


def _docx_text(path: Path) -> str:
    try:
        from docx import Document
    except ImportError as exc:
        raise DatasetError("DOCX import needs: python -m pip install python-docx") from exc
    document = Document(path)
    # Walk paragraphs and tables in their actual document order.
    from docx.oxml.ns import qn
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    parts = []
    for element in document.element.body.iterchildren():
        if element.tag == qn("w:p"):
            text = Paragraph(element, document).text
            if text.strip():
                parts.append(text)
        elif element.tag == qn("w:tbl"):
            table = Table(element, document)
            for row in table.rows:
                text = " | ".join(cell.text for cell in row.cells)
                if text.strip():
                    parts.append(text)
    return "\n\n".join(parts)


def _pdf_text(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise DatasetError("PDF import needs: python -m pip install pypdf") from exc
    reader = PdfReader(path)
    text = "\n\n".join((page.extract_text() or "") for page in reader.pages)
    if not text.strip():
        raise DatasetError(f"{path.name}: no selectable text found. Scanned PDFs need manual text extraction.")
    return text


def _chunks(text: str, max_chars: int = 2400) -> list[str]:
    """Split only at original paragraph/sentence boundaries; don't invent content."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        # Long blocks can have line breaks that help splitting without rewriting.
        segments = paragraph.splitlines() if len(paragraph) > max_chars else [paragraph]
        for segment in segments:
            segment = segment.strip()
            while len(segment) > max_chars:
                if current:
                    chunks.append(current)
                    current = ""
                # Last resort: retain exact characters even when hard-splitting huge blocks.
                chunks.append(segment[:max_chars])
                segment = segment[max_chars:]
            if not segment:
                continue
            next_value = f"{current}\n\n{segment}" if current else segment
            if len(next_value) > max_chars:
                if current:
                    chunks.append(current)
                current = segment
            else:
                current = next_value
    if current:
        chunks.append(current)
    return chunks


def _records(path: Path) -> list[dict]:
    ext = path.suffix.lower()
    if ext in (".txt", ".md", ".docx", ".pdf"):
        if ext == ".docx":
            text = _docx_text(path)
        elif ext == ".pdf":
            text = _pdf_text(path)
        else:
            text = path.read_text(encoding="utf-8")
        # Content only. We never make up prompts/answers from uploaded documents.
        return [{"text": part} for part in _chunks(text)]
    if ext == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            rows = list(reader)
    elif ext == ".jsonl":
        rows = []
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise DatasetError(f"{path.name}:{line_no}: {exc.msg}") from exc
    elif ext == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = data.get("examples", []) if isinstance(data, dict) else data
    else:
        raise DatasetError(f"Unsupported file type: {path.name}")
    if not isinstance(rows, list):
        raise DatasetError(f"{path.name}: expected an array of records")
    return [_normalize(item, path) for item in rows]


def import_content(source_dir: Path = SOURCE, data_dir: Path = DATA, *, replace: bool = False,
                   seed: int = SPLIT_SEED) -> dict:
    """Convert ONLY user files, with fail-closed overwrite protection."""
    files = sorted(p for p in source_dir.rglob("*") if p.is_file() and p.suffix.lower() in EXTENSIONS)
    if not files:
        raise DatasetError(f"No training material in {source_dir}. Place YOUR files there first.")
    outputs = [data_dir / f"{name}.jsonl" for name in ("train", "valid", "test")]
    if not replace and any(p.exists() for p in outputs):
        raise DatasetError("Prepared dataset exists. It was NOT changed. To replace it after backing it up,"
                           " run: python -m finny_training.import_content --replace")
    source_groups: list[tuple[Path, list[dict]]] = []
    kinds = set()
    digest = hashlib.sha256()
    for path in files:
        raw = path.read_bytes()
        digest.update(str(path.relative_to(source_dir)).encode() + b"\0" + raw)
        examples = _records(path)
        if not examples:
            raise DatasetError(f"{path.name} is empty. Add content or remove the empty file.")
        kinds.update(check_record(row, path.name) for row in examples)
        source_groups.append((path, examples))
    if len(kinds) != 1:
        raise DatasetError("Your folder mixes Q&A/chat examples with raw documents."
                           " Train these separately: keep only one kind in my_content at a time.")
    # Each source file gets one split when possible, to avoid leaking sections
    # of the same document into both the validation and training set.
    rng = random.Random(seed)
    groups = [items for _, items in source_groups]
    if len(groups) >= 3:
        rng.shuffle(groups)
        combined: dict[str, list[dict]] = {name: [] for name in ("train", "valid", "test")}
        combined["valid"].extend(groups[0])
        combined["test"].extend(groups[1])
        for group in groups[2:]:
            combined["train"].extend(group)
    else:
        records = [row for group in groups for row in group]
        if len(records) < 3:
            raise DatasetError("Need at least 3 examples/chunks for training, validation and testing.")
        rng.shuffle(records)
        n = len(records)
        valid_count = max(1, int(n * .1))
        test_count = max(1, int(n * .1))
        combined = {"test": records[:test_count],
                    "valid": records[test_count:test_count + valid_count],
                    "train": records[test_count + valid_count:]}
    # Construct in memory before writing to prevent partial output on malformed sources.
    for split in combined:
        if not combined[split]:
            raise DatasetError(f"Unable to make nonempty {split} set; add more training material")
    data_dir.mkdir(parents=True, exist_ok=True)
    for split, records in combined.items():
        path = data_dir / f"{split}.jsonl"
        path.write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in records),
                        encoding="utf-8")
    info = dataset_info(data_dir)
    manifest = {"source": "User-supplied Finny training materials (no generated answers)",
                "kind": info["kind"], "counts": info["counts"],
                "source_files": [str(p.relative_to(source_dir)) for p in files],
                "source_sha256": digest.hexdigest(), "seed": seed,
                "note": "Review content and verify you have rights to train on it."}
    (data_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Import YOUR own training material for Finny")
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--replace", action="store_true", help="Explicitly overwrite prepared data")
    args = parser.parse_args()
    try:
        manifest = import_content(args.source, args.data, replace=args.replace)
    except (OSError, DatasetError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Imported your {manifest['kind']} material into train / valid / test: {manifest['counts']}")
    print("No fabricated training conversations were added. Originals were not edited.")


if __name__ == "__main__":
    main()
