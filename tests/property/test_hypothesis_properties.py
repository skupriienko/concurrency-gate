"""Property-based tests and Rust<->Python parity for concurrency_gate."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, rule

from concurrency_gate import ConcurrencyGate, TaskSpec
from concurrency_gate.rust_core import (
    is_rust_available,
    partition_bernstein,
    partition_bernstein_py,
)

PATHS = st.sampled_from(["a.py", "b.py", "c.py", "d.py", "e.py"])
TASK_DATA = st.tuples(
    st.lists(PATHS, max_size=3, unique=True),
    st.lists(PATHS, max_size=3, unique=True),
)


@given(specs=st.lists(TASK_DATA, min_size=1, max_size=15))
@settings(max_examples=40, deadline=None)
def test_bernstein_invariant_and_rust_parity(
    specs: list[tuple[list[str], list[str]]],
) -> None:
    tasks = [
        TaskSpec(id=f"t_{i}", writes=frozenset(w), reads=frozenset(r))
        for i, (w, r) in enumerate(specs)
    ]
    gate = ConcurrencyGate()
    res = gate.partition(tasks)

    # Every stage must satisfy all 3 Bernstein conditions pairwise
    for stage in res.stages:
        for i, t1 in enumerate(stage.tasks):
            for t2 in stage.tasks[i + 1 :]:
                assert t1.writes.isdisjoint(t2.writes)
                assert t1.writes.isdisjoint(t2.reads)
                assert t1.reads.isdisjoint(t2.writes)

    # Rust <-> Python parity
    raw = [{"id": t.id, "writes": sorted(t.writes), "reads": sorted(t.reads)} for t in tasks]
    py_out = partition_bernstein_py(raw)
    rs_out = partition_bernstein(raw, use_rust=is_rust_available())
    assert py_out["stages"] == rs_out["stages"] == [s.task_ids for s in res.stages]


class GateStateMachine(RuleBasedStateMachine):
    """Stateful model verifying all added tasks appear exactly once across stages."""

    def __init__(self) -> None:
        super().__init__()
        self.tasks: list[TaskSpec] = []

    @rule(writes=st.lists(PATHS, max_size=2), reads=st.lists(PATHS, max_size=2))
    def add_task(self, writes: list[str], reads: list[str]) -> None:
        tid = f"task_{len(self.tasks)}"
        self.tasks.append(TaskSpec(id=tid, writes=frozenset(writes), reads=frozenset(reads)))
        res = ConcurrencyGate().partition(self.tasks)
        emitted = [t for s in res.stages for t in s.task_ids]
        assert sorted(emitted) == sorted(t.id for t in self.tasks)


TestGateStateful = GateStateMachine.TestCase
