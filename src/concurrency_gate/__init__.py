"""concurrency_gate — Bernstein Multi-Agent Concurrency Safety Gate."""

from concurrency_gate.gate import (
    ConcurrencyGate,
    PartitionResult,
    Stage,
    TaskSpec,
    parse_task_spec,
    partition_into_stages,
)

__version__ = "1.1.1"

__all__ = [
    "ConcurrencyGate",
    "PartitionResult",
    "Stage",
    "TaskSpec",
    "__version__",
    "parse_task_spec",
    "partition_into_stages",
]
