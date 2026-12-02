"""concurrency_gate — Bernstein Multi-Agent Concurrency Safety Gate."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class TaskSpec:
    """Atomic task specification with explicit read/write sets."""

    id: str
    writes: frozenset[str] = field(default_factory=frozenset)
    reads: frozenset[str] = field(default_factory=frozenset)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "writes": sorted(self.writes),
            "reads": sorted(self.reads),
        }


@dataclass(frozen=True)
class Stage:
    """A parallel execution wave containing conflict-free tasks."""

    index: int
    tasks: list[TaskSpec]

    @property
    def task_ids(self) -> list[str]:
        return [t.id for t in self.tasks]

    def to_dict(self) -> dict[str, Any]:
        return {
            "stage": self.index,
            "tasks": [t.to_dict() for t in self.tasks],
        }


@dataclass(frozen=True)
class PartitionResult:
    """Outcome of Bernstein concurrency partitioning."""

    stages: list[Stage]
    conflicts: list[str]
    total_tasks: int
    max_concurrency: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_tasks": self.total_tasks,
            "stages_count": len(self.stages),
            "max_concurrency": self.max_concurrency,
            "conflicts": self.conflicts,
            "stages": [s.to_dict() for s in self.stages],
        }


class ConcurrencyGate:
    """Evaluates Bernstein conditions and partitions tasks into parallel execution stages."""

    @staticmethod
    def parse_task(task_spec: str) -> TaskSpec:
        """Parses 'task_id:write1,write2' or 'task_id:w=a,b:r=c,d'."""
        if not task_spec or not task_spec.strip():
            return TaskSpec(id="", writes=frozenset(), reads=frozenset())

        parts = task_spec.strip().split(":", 1)
        raw_id = parts[0].strip()
        task_id = re.sub(r"[^a-zA-Z0-9_-]", "_", raw_id)
        if not task_id:
            digest = hashlib.sha256(task_spec.encode("utf-8")).hexdigest()[:8]
            task_id = f"task_{digest}"

        writes: set[str] = set()
        reads: set[str] = set()

        if len(parts) > 1:
            rest = parts[1].strip()
            if "w=" in rest or "r=" in rest:
                sub_parts = rest.split(":")
                for sp in sub_parts:
                    if sp.startswith("w="):
                        writes.update(t.strip() for t in sp[2:].split(",") if t.strip())
                    elif sp.startswith("r="):
                        reads.update(t.strip() for t in sp[2:].split(",") if t.strip())
            else:
                writes.update(t.strip() for t in rest.split(",") if t.strip())

        return TaskSpec(id=task_id, writes=frozenset(writes), reads=frozenset(reads))

    def partition(self, tasks: list[TaskSpec]) -> PartitionResult:
        """O(sum(|R_i| + |W_i|)) earliest-wave Bernstein scheduler preserving arrival order."""
        valid_tasks = [t for t in tasks if t.id]
        waves: list[list[TaskSpec]] = []
        conflicts: list[str] = []
        last_writer_wave: dict[str, int] = {}
        last_reader_wave: dict[str, int] = {}

        for task in valid_tasks:
            wave = 0
            for path in task.reads:
                w = last_writer_wave.get(path, -1)
                wave = max(wave, w + 1)
            for path in task.writes:
                w = last_writer_wave.get(path, -1)
                r = last_reader_wave.get(path, -1)
                req = max(w, r) + 1
                wave = max(wave, req)

            if wave > 0:
                conflicts.append(
                    f"Task '{task.id}' deferred to stage {wave + 1} due to Bernstein conflict"
                )

            while len(waves) <= wave:
                waves.append([])
            waves[wave].append(task)

            for path in task.reads:
                if wave > last_reader_wave.get(path, -1):
                    last_reader_wave[path] = wave
            for path in task.writes:
                if wave > last_writer_wave.get(path, -1):
                    last_writer_wave[path] = wave

        stages = [Stage(index=idx, tasks=w_tasks) for idx, w_tasks in enumerate(waves, 1)]
        max_conc = max((len(s.tasks) for s in stages), default=0)
        return PartitionResult(
            stages=stages,
            conflicts=conflicts,
            total_tasks=len(tasks),
            max_concurrency=max_conc,
        )


_DEFAULT_GATE = ConcurrencyGate()


def parse_task_spec(task_spec: str) -> dict[str, Any]:
    task = _DEFAULT_GATE.parse_task(task_spec)
    return {"id": task.id, "writes": set(task.writes), "reads": set(task.reads)}


def partition_into_stages(
    tasks: list[dict[str, Any]],
) -> tuple[list[list[dict[str, Any]]], list[str]]:
    task_specs = [
        TaskSpec(
            id=t["id"],
            writes=frozenset(t.get("writes", [])),
            reads=frozenset(t.get("reads", [])),
        )
        for t in tasks
    ]
    res = _DEFAULT_GATE.partition(task_specs)
    legacy_stages = [
        [{"id": t.id, "writes": set(t.writes), "reads": set(t.reads)} for t in s.tasks]
        for s in res.stages
    ]
    return legacy_stages, res.conflicts
