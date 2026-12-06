import ast
import io
import subprocess
import sys
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

HASH_SUFFIXES = (".yml", ".yaml", ".toml", ".ini", ".mako", ".sh", ".cfg")
HASH_NAMES = ("Dockerfile", ".gitignore", ".dockerignore", ".env.example")
PYTHON_DIRECTIVES = ("noqa", "type:", "pragma:", "fmt:", "ruff:", "-*-")
HASH_DIRECTIVES = ("syntax=", "escape=")

GUIDANCE = (
    "이 프로젝트는 주석과 docstring을 쓰지 않습니다. 주석은 낡아 코드와 어긋납니다. "
    "의도는 이름으로, 지켜야 할 동작은 테스트로 드러내고, 그렇게 짠 이유는 커밋 메시지에 남기세요."
)


def is_shebang(comment: str, line_no: int) -> bool:
    return line_no == 1 and comment.startswith("#!")


def python_comments(source: str) -> list[int]:
    lines = []
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type != tokenize.COMMENT:
            continue
        body = token.string.lstrip("#").strip()
        if is_shebang(token.string, token.start[0]) or body.startswith(PYTHON_DIRECTIVES):
            continue
        lines.append(token.start[0])
    return lines


def python_docstrings(source: str) -> list[int]:
    owners = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    lines = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, owners) or not node.body:
            continue
        first = node.body[0]
        if (
            isinstance(first, ast.Expr)
            and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str)
        ):
            lines.append(first.lineno)
    return lines


def hash_comments(source: str) -> list[int]:
    lines = []
    for line_no, line in enumerate(source.splitlines(), start=1):
        text = line.strip()
        if not text.startswith("#") or is_shebang(text, line_no):
            continue
        if line_no == 1 and text.lstrip("#").strip().startswith(HASH_DIRECTIVES):
            continue
        lines.append(line_no)
    return lines


def violations_in(path: Path) -> list[str]:
    if path.suffix == ".py":
        source = path.read_text(encoding="utf-8")
        return [f"{line}: 주석" for line in python_comments(source)] + [
            f"{line}: docstring" for line in python_docstrings(source)
        ]
    if path.suffix in HASH_SUFFIXES or path.name in HASH_NAMES:
        return [f"{line}: 주석" for line in hash_comments(path.read_text(encoding="utf-8"))]
    return []


def line_of(violation: str) -> int:
    return int(violation.split(":")[0])


def project_files() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.splitlines()


def main(args: list[str]) -> int:
    violations = []
    for name in args or project_files():
        path = ROOT / name
        if path.is_file():
            violations += [f"{name}:{found}" for found in sorted(violations_in(path), key=line_of)]
    if not violations:
        return 0
    print("\n".join(violations))
    print(GUIDANCE)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
