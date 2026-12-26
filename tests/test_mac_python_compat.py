"""Regression checks for Mac users whose venv was created with older Python."""
from pathlib import Path
from app import chatbot


def test_finny_annotations_are_postponed_for_older_python():
    # On Python 3.9, evaluating `dict | None` during import would raise TypeError.
    assert isinstance(chatbot._local_request.__annotations__["payload"], str)
    assert isinstance(chatbot.generate_reply.__annotations__["history"], str)


def test_mac_launcher_and_troubleshooting_guide_exist():
    root = Path(__file__).resolve().parents[1]
    launcher = (root / "RUN-FINNVEST-MAC.command").read_text(encoding="utf-8")
    assert "python3.12" in launcher  # preferred, but newer installed versions work too
    assert '"$python_bin" -m venv --system-site-packages .venv-arm64' in launcher
    assert "python -m uvicorn app.main:app --reload" in launcher
    assert "mv .venv" in launcher
    assert (root / "MAC-PYTHON-FIX.md").is_file()
