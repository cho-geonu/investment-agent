import json
import os
import sys

import review_state


def main():
    hook_input = json.load(sys.stdin)
    if hook_input.get("agent_type") != "reviewer":
        return 0
    os.chdir(os.environ["CLAUDE_PROJECT_DIR"])
    current = review_state.fingerprint()
    if current is None:
        return 0
    session_id = hook_input.get("session_id", "default")
    state = review_state.load(session_id)
    state["reviews"] += 1
    state["reviewed"].append(current)
    review_state.save(session_id, state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
