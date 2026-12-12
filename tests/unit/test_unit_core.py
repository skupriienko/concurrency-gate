"""Unit tests for concurrency_gate symmetric Bernstein conditions and exports."""

from __future__ import annotations

from concurrency_gate import (
    ConcurrencyGate,
    PartitionResult,
    Stage,
    TaskSpec,
    __version__,
)


def test_exports_and_deterministic_fallback_id() -> None:
    assert __version__ == "1.1.2"
    t1 = ConcurrencyGate.parse_task("!!!:a.py")
    t2 = ConcurrencyGate.parse_task("!!!:a.py")
    assert t1.id == t2.id
    assert t1.id.startswith("task_") or t1.id == "___"
    empty = ConcurrencyGate.parse_task("   ")
    assert empty.id == ""


def test_symmetric_bernstein_read_write_conflicts() -> None:
    gate = ConcurrencyGate()
    tasks = [
        TaskSpec(id="writer", writes=frozenset({"shared.py"})),
        TaskSpec(id="reader", reads=frozenset({"shared.py"})),
        TaskSpec(id="writer2", writes=frozenset({"shared.py"})),
    ]
    res: PartitionResult = gate.partition(tasks)
    assert [s.task_ids for s in res.stages] == [["writer"], ["reader"], ["writer2"]]
    assert res.max_concurrency == 1


def test_concurrent_readers_share_stage_and_arrival_order_preserved() -> None:
    gate = ConcurrencyGate()
    tasks = [
        TaskSpec(id="r1", reads=frozenset({"cfg.json"})),
        TaskSpec(id="r2", reads=frozenset({"cfg.json"})),
        TaskSpec(id="w1", writes=frozenset({"cfg.json"})),
        TaskSpec(id="r3", reads=frozenset({"cfg.json"})),
    ]
    res = gate.partition(tasks)
    # r1, r2 in stage 1; w1 in stage 2; r3 cannot overtake w1 so r3 in stage 3
    assert [s.task_ids for s in res.stages] == [["r1", "r2"], ["w1"], ["r3"]]
    assert res.max_concurrency == 2
    assert isinstance(res.stages[0], Stage)
    assert res.to_dict()["stages_count"] == 3
