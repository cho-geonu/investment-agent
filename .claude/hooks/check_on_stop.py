import json
import os
import subprocess
import sys


def git_lines(*args):
    result = subprocess.run(["git", *args], capture_output=True, text=True)
    if result.returncode != 0:
        return None
    return result.stdout.splitlines()


def changed_files():
    files = git_lines("diff", "--name-only", "HEAD")
    if files is None:
        files = git_lines("ls-files") or []
    files += git_lines("ls-files", "--others", "--exclude-standard") or []
    return sorted(set(files))


def main():
    hook_input = json.load(sys.stdin)
    if hook_input.get("stop_hook_active"):
        return 0

    os.chdir(os.environ["CLAUDE_PROJECT_DIR"])
    files = changed_files()
    if not files:
        return 0

    result = subprocess.run(
        [sys.executable, "scripts/check.py", *files], capture_output=True, text=True
    )
    if result.returncode != 0:
        print("검사를 통과하지 못했습니다. 아래를 고친 뒤 마치세요.", file=sys.stderr)
        print(result.stdout + result.stderr, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
