"""Verify files in an unpacked standalone release without opening account data."""
import hashlib
from pathlib import Path
import re

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()

def verify(root):
    seen = set()
    for line in (root/"STANDALONE-SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        checksum, separator, name = line.partition("  ")
        rel = Path(name)
        if not separator or not re.fullmatch(r"[0-9a-f]{64}", checksum) or rel.is_absolute() or ".." in rel.parts or name in seen:
            raise ValueError("Invalid checksum manifest")
        seen.add(name)
        file = root/rel
        if any(p.is_symlink() for p in [file,*file.parents] if p != root.parent and root in p.parents) or not file.is_file() or digest(file) != checksum:
            raise ValueError("Missing or changed release file: " + name)
    if not seen:
        raise ValueError("Empty checksum manifest")
    return len(seen)

if __name__ == "__main__":
    try:
        print("Standalone package integrity passed:", verify(Path(__file__).resolve().parent), "files.")
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc))
