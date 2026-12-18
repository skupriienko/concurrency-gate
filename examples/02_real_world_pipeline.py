"""Real-world multi-agent swarm wave scheduling example."""

from __future__ import annotations

import json

from concurrency_gate import ConcurrencyGate, TaskSpec


def main() -> None:
    tasks = [
        TaskSpec(id="lint_docs", reads=frozenset({"README.md", "docs/api.md"})),
        TaskSpec(id="audit_api", reads=frozenset({"src/api.py", "docs/api.md"})),
        TaskSpec(
            id="patch_api", writes=frozenset({"src/api.py"}), reads=frozenset({"src/core.py"})
        ),
        TaskSpec(
            id="patch_tests",
            writes=frozenset({"tests/test_api.py"}),
            reads=frozenset({"src/api.py"}),
        ),
    ]
    result = ConcurrencyGate().partition(tasks)
    print(json.dumps(result.to_dict(), indent=2))


if __name__ == "__main__":
    main()
