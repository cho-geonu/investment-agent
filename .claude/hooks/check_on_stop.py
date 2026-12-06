import json
import os
import subprocess
import sys

import review_state

REVIEW_REQUEST = (
    "바뀐 코드가 아직 독립 리뷰를 거치지 않았습니다. 마치기 전에 reviewer 서브에이전트를 호출하세요. "
    "기능 충족을 판정할 수 있도록 프롬프트에 사용자 요청 원문과 완료 조건을 넣습니다. "
    "막는 문제가 나오면 고친 뒤 마치세요. 이 세션에서 남은 리뷰 요구는 {left}회입니다."
)


def run_checks(retrying, state, current):
    if retrying and state.get("check_failed") == current:
        return 0
    files = review_state.changed_since_base()
    result = subprocess.run(
        [sys.executable, "scripts/check.py", *files], capture_output=True, text=True
    )
    if result.returncode == 0:
        return 0
    state["check_failed"] = current
    print("검사를 통과하지 못했습니다. 아래를 고친 뒤 마치세요.", file=sys.stderr)
    print(result.stdout + result.stderr, file=sys.stderr)
    return 2


def require_review(retrying, state, current):
    if current in state["reviewed"]:
        return 0
    left = review_state.MAX_REVIEWS_PER_SESSION - state["reviews"]
    if left <= 0:
        return 0
    if retrying and state.get("review_requested") == current:
        return 0
    state["review_requested"] = current
    print(REVIEW_REQUEST.format(left=left), file=sys.stderr)
    return 2


def main():
    hook_input = json.load(sys.stdin)
    os.chdir(os.environ["CLAUDE_PROJECT_DIR"])
    current = review_state.fingerprint()
    if current is None:
        return 0

    session_id = hook_input.get("session_id", "default")
    retrying = bool(hook_input.get("stop_hook_active"))
    state = review_state.load(session_id)
    try:
        if run_checks(retrying, state, current) != 0:
            return 2
        return require_review(retrying, state, current)
    finally:
        review_state.save(session_id, state)


if __name__ == "__main__":
    sys.exit(main())
