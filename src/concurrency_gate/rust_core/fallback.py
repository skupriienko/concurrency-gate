"""1:1 pure-Python fallback for concurrency_gate.rust_core."""

from __future__ import annotations

from typing import Any


def partition_bernstein_py(tasks: list[dict[str, Any]]) -> dict[str, Any]:
    """O(sum(|R_i| + |W_i|)) earliest-wave Bernstein scheduler in pure Python."""
    waves: list[list[str]] = []
    conflicts: list[str] = []
    last_writer: dict[str, int] = {}
    last_reader: dict[str, int] = {}

    for task in tasks:
        tid = str(task.get("id", ""))
        if not tid:
            continue
        writes = [str(w) for w in task.get("writes", []) if str(w)]
        reads = [str(r) for r in task.get("reads", []) if str(r)]

        wave = 0
        for r in reads:
            req = last_writer.get(r, -1) + 1
            wave = max(wave, req)
        for w in writes:
            req = max(last_writer.get(w, -1), last_reader.get(w, -1)) + 1
            wave = max(wave, req)

        if wave > 0:
            conflicts.append(
                f"Task '{tid}' deferred to stage {wave + 1} due to Bernstein conflict"
            )

        while len(waves) <= wave:
            waves.append([])
        waves[wave].append(tid)

        for r in reads:
            if wave > last_reader.get(r, -1):
                last_reader[r] = wave
        for w in writes:
            if wave > last_writer.get(w, -1):
                last_writer[w] = wave

    max_concurrency = max((len(w) for w in waves), default=0)
    return {
        "ok": True,
        "stages": waves,
        "conflicts": conflicts,
        "max_concurrency": max_concurrency,
    }
