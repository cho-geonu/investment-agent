import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
WEB = ROOT / "web"

WEB_EXTENSIONS = (".ts", ".tsx", ".js", ".jsx", ".mjs")


def split_by_project(files):
    py, ts = [], []
    for name in files:
        if not (ROOT / name).is_file():
            continue
        if name.startswith("backend/") and name.endswith(".py"):
            py.append(name.removeprefix("backend/"))
        elif name.startswith("web/") and name.endswith(WEB_EXTENSIONS):
            ts.append(name.removeprefix("web/"))
    return py, ts


def run(command, cwd):
    return subprocess.run(command, cwd=cwd).returncode == 0


def main(files):
    if files:
        py, ts = split_by_project(files)
    else:
        py, ts = ["."], ["."]

    ok = run([sys.executable, "scripts/no_comments.py", *files], ROOT)
    if py:
        ok &= run(["uv", "run", "--quiet", "ruff", "check", "--quiet", *py], BACKEND)
        ok &= run(["uv", "run", "--quiet", "pyright"], BACKEND)
        ok &= run(["uv", "run", "--quiet", "pytest", "-q"], BACKEND)
    if ts:
        ok &= run(["npx", "--no-install", "eslint", *ts], WEB)
        ok &= run(["npx", "--no-install", "tsc", "--noEmit"], WEB)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
