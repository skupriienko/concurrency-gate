"""Quickstart example for concurrency_gate."""

from __future__ import annotations

from concurrency_gate import ConcurrencyGate


def main() -> None:
    specs = [
        "edit_auth:w=src/auth.py:r=src/config.py",
        "edit_billing:w=src/billing.py:r=src/config.py",
        "update_config:w=src/config.py",
    ]
    tasks = [ConcurrencyGate.parse_task(s) for s in specs]
    result = ConcurrencyGate().partition(tasks)
    for stage in result.stages:
        print(f"Stage {stage.index}: {stage.task_ids}")


if __name__ == "__main__":
    main()
