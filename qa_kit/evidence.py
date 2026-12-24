"""Evidence files. Each one is stored with its fingerprint, so a later change is noticed."""

import hashlib
import json
import re


def keep(build, name, content):
    """Save text, bytes or anything JSON can hold. Returns the entry for the result row."""
    if not isinstance(content, (str, bytes)):
        content = json.dumps(content, ensure_ascii=False, indent=2)
    data = content.encode() if isinstance(content, str) else content
    path = build / "evidence" / _file_name(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return {"file": path.relative_to(build).as_posix(), "sha256": hashlib.sha256(data).hexdigest()}


def _file_name(name):
    """A safe name that no other test shares.

    Two tests can differ only in letter case, and a Mac or Windows disk takes those for one file.
    """
    stem, dot, kind = name.rpartition(".")
    readable = re.sub(r"[^\w-]+", "-", stem.rpartition("::")[2]).strip("-")[:60]
    return f"{readable}-{hashlib.sha256(name.encode()).hexdigest()[:8]}{dot}{kind}"


def problem(build, entry):
    """Why this evidence can't be trusted, or None."""
    path = build / entry["file"]
    if not path.exists():
        return f"{entry['file']} is missing"
    if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
        return f"{entry['file']} was changed after the test"
    return None
