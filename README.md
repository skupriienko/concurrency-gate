# concurrency-gate

[![CI](https://github.com/skupriienko/concurrency-gate/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/concurrency-gate/actions)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Running parallel agents on overlapping files causes silent overwrites and stale reads. `concurrency-gate` enforces symmetric Bernstein conditions ($W_1 \cap W_2 = \emptyset$, $W_1 \cap R_2 = \emptyset$, $R_1 \cap W_2 = \emptyset$) in linear time, partitioning tasks into conflict-free execution waves while preserving arrival order.

---

## Installation

```bash
pip install -e .
```

Optional Rust acceleration (`concurrency-gate-rs` binary):

```bash
cargo build --release --manifest-path rust/Cargo.toml
```

---

## Quickstart

```python
from concurrency_gate import ConcurrencyGate

tasks = [
    ConcurrencyGate.parse_task("edit_auth:w=src/auth.py:r=src/cfg.py"),
    ConcurrencyGate.parse_task("edit_billing:w=src/billing.py:r=src/cfg.py"),
    ConcurrencyGate.parse_task("update_cfg:w=src/cfg.py"),
]
result = ConcurrencyGate().partition(tasks)
print([stage.task_ids for stage in result.stages])
```

CLI:

```bash
concurrency-gate --verify-batch "t1:w=a.py;t2:r=a.py;t3:w=b.py" --json
```

---

## CLI & API Reference

| Interface | Signature / Command | Purpose |
| :--- | :--- | :--- |
| `ConcurrencyGate.parse_task` | `(task_spec: str) -> TaskSpec` | Parse `id:w=...:r=...` into a `TaskSpec` |
| `ConcurrencyGate.partition` | `(tasks: list[TaskSpec]) -> PartitionResult` | Schedule tasks into Bernstein-safe waves |
| `parse_task_spec` | `(task_spec: str) -> dict[str, Any]` | Legacy dict parser |
| `partition_into_stages` | `(tasks: list[dict[str, Any]]) -> tuple[...]` | Legacy tuple `(stages, conflicts)` |
| `concurrency-gate` | `--task SPEC \| --verify-batch SPECS [--json]` | CLI wave partitioner |

---

## When NOT to Use

- **Implicit or dynamic file access:** If tasks discover which files to mutate at runtime without declared read/write sets, static Bernstein partitioning cannot prevent collisions; use isolated git worktrees instead.
- **Database or external API side effects:** Resource keys are matched as strings; non-file side effects must be explicitly modeled as synthetic resource keys.
- **Priority-reordering schedulers:** `concurrency-gate` preserves arrival order across conflicting waves and does not reorder lower-priority tasks ahead of earlier conflicting writers.

---

## Documentation & Examples

- [Architecture & Rationale](docs/ARCHITECTURE_AND_RATIONALE.md)
- [Usage & Examples](docs/USAGE_AND_EXAMPLES.md)
- [Runnable Examples](examples/README.md)

## License

MIT © [Serhii Kupriienko](https://github.com/skupriienko)
