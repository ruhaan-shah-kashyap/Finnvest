"""Read-only diagnostic for an installed Finnvest project; never opens user data."""
import argparse
from importlib.util import find_spec
from pathlib import Path
import re
import shutil

REQUIRED = (
    "app/database.py", "app/config.py", "app/security.py", "app/bank.py",
    "app/money.py", "app/badges.py", "app/guardian.py",
    "app/routers/badges.py", "app/routers/friends.py", "app/routers/store.py",
    "app/routers/tracker.py", "app/routers/daily.py", "app/routers/voice.py",
    "app/content/practice_sims.json", "app/content/_lesson_titles.json",
    "app/content/adult_curriculum.json", "requirements.txt",
    "RUN-FINNVEST-MAC.command", "frontend/index.html",
)

def inspect_project(root: Path):
    missing = {name for name in REQUIRED if not (root / name).is_file()}
    index = root / "frontend/index.html"
    if index.is_file():
        for asset in re.findall(r'(?:src|href)="(/app-ui/[^"?]+)', index.read_text(encoding="utf-8")):
            relative = "frontend/" + asset.removeprefix("/app-ui/")
            if not (root / relative).is_file():
                missing.add(relative)
    child_count = sum((root / f"app/content/lesson_{n:03d}.json").is_file() for n in range(1, 51))
    fixtures = (root / "tests/conftest.py").is_file() or (root / "conftest.py").is_file()
    return sorted(missing), child_count, fixtures

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", type=Path, default=Path(__file__).resolve().parents[1])
    root = parser.parse_args().project.resolve()
    missing, child_count, fixtures = inspect_project(root)
    print("Finnvest installation readiness (read-only)")
    print("Source:", root)
    print("Missing required source/assets:", len(missing))
    for name in missing:
        print("  -", name)
    print(f"Child lesson source files: {child_count}/50")
    print("Integration test fixtures:", "present" if fixtures else "missing")
    dependencies = [name for name in ("fastapi", "sqlalchemy", "pydantic", "pytest") if find_spec(name) is None]
    print("Python modules missing in current environment:", ", ".join(dependencies) or "none of those checked")
    print("Node:", "available" if shutil.which("node") else "not found")
    if missing or child_count != 50 or not fixtures or dependencies:
        print("NOT READY for full verification. Use the complete original installation and its environment.")
        return 1
    print("Readiness checks passed. This does not verify application startup or integration tests.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
