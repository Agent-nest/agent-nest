"""Run one agent version once from the command line (used by GitHub Actions and for local tries).

    python -m agent_nest.cli <version-dir> '{"problem": "..."}'
"""
import json
import sys

from .config import load_version
from .langgraph_runner import run


def main() -> None:
    version = load_version(sys.argv[1])
    inputs = json.loads(sys.argv[2]) if len(sys.argv) > 2 else json.load(sys.stdin)
    print(json.dumps(run(version, inputs), indent=2))


if __name__ == "__main__":
    main()
