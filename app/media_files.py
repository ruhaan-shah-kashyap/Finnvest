"""Read-only discovery of owner-supplied numbered lesson videos."""
from pathlib import Path

EXTENSIONS = (".mp4", ".webm", ".mov", ".m4v")
MEDIA_TYPES = {
    ".mp4": "video/mp4", ".webm": "video/webm",
    ".mov": "video/quicktime", ".m4v": "video/mp4",
}

def find_video(directory: Path, ordinal: int, maximum: int) -> Path | None:
    if type(ordinal) is not int or not 1 <= ordinal <= maximum:
        return None
    for extension in EXTENSIONS:
        candidate = directory / f"lesson_{ordinal:02d}{extension}"
        try:
            if candidate.is_file() and candidate.stat().st_size > 0:
                return candidate
        except OSError:
            continue
    return None
