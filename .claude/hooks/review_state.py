import hashlib
import json
import os
import subprocess
from pathlib import Path

MAX_REVIEWS_PER_SESSION = 3
BASE_REFS = ("origin/main", "main")


def git(*args: str) -> str | None:
    result = subprocess.run(
        ["git", "-c", "core.quotePath=false", *args], capture_output=True, text=True
    )
    if result.returncode != 0:
        return None
    return result.stdout


def enter_session_repo(hook_input: dict) -> None:
    start = hook_input.get("cwd") or os.environ["CLAUDE_PROJECT_DIR"]
    os.chdir(start)
    top = git("rev-parse", "--show-toplevel")
    if top:
        os.chdir(top.strip())


def base_commit() -> str | None:
    for ref in BASE_REFS:
        found = git("merge-base", "HEAD", ref)
        if found:
            return found.strip()
    head = git("rev-parse", "--verify", "HEAD")
    return head.strip() if head else None


def changed_since_base() -> list[str]:
    base = base_commit()
    changed = (git("diff", "--name-only", base) or "").splitlines() if base else []
    untracked = (git("ls-files", "--others", "--exclude-standard") or "").splitlines()
    return sorted(set(changed + untracked))


def fingerprint() -> str | None:
    paths = changed_since_base()
    if not paths:
        return None
    digest = hashlib.sha256()
    for name in paths:
        path = Path(name)
        digest.update(name.encode() + b"\0")
        digest.update(path.read_bytes() if path.is_file() else b"\0deleted")
    return digest.hexdigest()


def state_file(session_id: str) -> Path:
    git_dir = (git("rev-parse", "--absolute-git-dir") or ".git").strip()
    return Path(git_dir) / "claude-review" / f"{session_id}.json"


def load(session_id: str) -> dict:
    path = state_file(session_id)
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"reviewed": [], "reviews": 0}


def save(session_id: str, state: dict) -> None:
    path = state_file(session_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state), encoding="utf-8")
