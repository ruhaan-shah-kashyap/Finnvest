"""Compatibility helper for older scripts; Finny now trains only on user data.

Use ``python -m finny_training.import_content`` after adding your own files.
No synthetic dataset generator is included or run automatically.
"""
from pathlib import Path
from .dataset import DATA, dataset_info, validate_dataset


def prepare(data_dir: Path = DATA) -> dict:
    info = dataset_info(data_dir)
    return {"source": "user-supplied", "counts": info["counts"], "kind": info["kind"]}


def main() -> None:
    print("Finny never generates replacement training content.")
    print("Place your files in finny_training/my_content/, then run:")
    print("  python -m finny_training.import_content")


if __name__ == "__main__":
    main()
