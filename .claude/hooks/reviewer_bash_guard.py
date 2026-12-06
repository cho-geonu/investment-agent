import json
import re
import sys

ALLOWED = re.compile(r"^git (diff|log|show|status|merge-base|ls-files|rev-parse|blame)( [^;&|<>`$\n]*)?$")
WRITING_OPTIONS = re.compile(r"(^|\s)--(output|ext-diff|textconv)\b")


def main():
    command = json.load(sys.stdin).get("tool_input", {}).get("command", "").strip()
    if ALLOWED.match(command) and not WRITING_OPTIONS.search(command):
        return 0
    print(
        "리뷰어는 코드를 바꾸거나 실행하지 않습니다. 읽기 전용 git 명령 하나만 쓸 수 있습니다: "
        "diff, log, show, status, merge-base, ls-files, rev-parse, blame. 파이프와 명령 연결은 막혀 있습니다.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
