# concurrency-gate

[![Version](https://img.shields.io/badge/version-1.1.1-blue.svg)](https://github.com/skupriienko/concurrency-gate/releases/tag/v1.1.1)
[![CI](https://github.com/skupriienko/concurrency-gate/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/concurrency-gate/actions)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Running parallel agents on overlapping files causes silent overwrites and stale reads. `concurrency-gate` enforces symmetric Bernstein conditions ($W_1 \cap W_2 = \emptyset$, $W_1 \cap R_2 = \emptyset$, $R_1 \cap W_2 = \emptyset$) in linear time, partitioning tasks into conflict-free execution waves while preserving arrival order.

## The Problem

Dispatching concurrent tasks with overlapping read/write paths causes silent WAW overwrites and stale RAW/WAR reads, while naive $O(N^2)$ pairwise checks slow down large batches.

```text
  Tasks (id:w=...:r=...)
        |
        v  ConcurrencyGate.partition() [O(|R_i| + |W_i|)]
  last_writer_wave[path] + last_reader_wave[path]
        |
        v
  Bernstein-Safe Waves (arrival order preserved)
```

## Competitive Comparison Matrix

| Capability | `concurrency-gate` | `Bazel` | `Nx` | `Turborepo` | `GNU Make` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Runtime dependencies | `0` (pure stdlib) | JVM / C++ server | Node.js workspace | Go binary | C binary |
| Complexity / Scheduling | Linear $O(\|R_i\|+\|W_i\|)$ Bernstein waves | Action/Artifact DAG | Project & Task Graph | Package & Task Graph | File-timestamp DAG (`-j`) |
| Arrival-order preservation | Built-in | No (priority/resource) | No | No | No |
| Remote cache / execution | None (local-first) | Native hermetic | Nx Cloud DTE | Vercel Remote Cache | None |
| Safe Rust worker | `#![forbid(unsafe_code)]` | N/A | Rust core parts | Go (migrating Rust) | N/A |

See [Architecture](docs/ARCHITECTURE.md) and [Competitive Research](docs/COMPETITIVE_RESEARCH.md).

## Installation

```bash
pip install -e . --no-build-isolation --no-deps
```

Optional Rust acceleration (`concurrency-gate-rs` binary):

```bash
cargo build --release --manifest-path rust/Cargo.toml
```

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

CLI and runnable examples:

```bash
concurrency-gate --verify-batch "t1:w=a.py;t2:r=a.py;t3:w=b.py" --json
python examples/01_quickstart.py
python examples/02_real_world_pipeline.py
python examples/03_edge_cases_and_benchmark.py
```

## CLI & API Reference

| Interface | Signature / Command | Purpose |
| :--- | :--- | :--- |
| `ConcurrencyGate.parse_task` | `(task_spec: str) -> TaskSpec` | Parse `id:w=...:r=...` into a `TaskSpec` |
| `ConcurrencyGate.partition` | `(tasks: list[TaskSpec]) -> PartitionResult` | Schedule tasks into Bernstein-safe waves |
| `parse_task_spec` | `(task_spec: str) -> dict[str, Any]` | Legacy dict parser |
| `partition_into_stages` | `(tasks: list[dict[str, Any]]) -> tuple[...]` | Legacy tuple `(stages, conflicts)` |
| `concurrency-gate` | `--task SPEC \| --verify-batch SPECS [--json]` | CLI wave partitioner |

## Technical Architecture & Specialist Reference

- **Spec & Architecture:** See [docs/spec.md](docs/spec.md) and [docs/ARCHITECTURE_AND_RATIONALE.md](docs/ARCHITECTURE_AND_RATIONALE.md).
- **Linear-Time Wave Scheduler:** Tracks `last_writer_wave[path]` and `last_reader_wave[path]` to assign each task's earliest safe wave in $O(|R_i| + |W_i|)$ time instead of an $O(N^2)$ pairwise scan.
- **Deterministic IDs:** Empty sanitized task identifiers fall back to a SHA-256 prefix (`task_<8 hex chars>`) rather than Python's randomized `hash()`.
- **Rust Core (`concurrency-gate-rs`):** `#![forbid(unsafe_code)]`, zero external crates, dense integer path interning over a persistent `--worker` pipe with 1:1 pure-Python fallback.

## When NOT to Use

- **Implicit or dynamic file access:** If tasks discover which files to mutate at runtime without declared read/write sets, static Bernstein partitioning cannot prevent collisions; use isolated git worktrees instead.
- **Database or external API side effects:** Resource keys are matched as strings; non-file side effects must be explicitly modeled as synthetic resource keys.
- **Priority-reordering schedulers:** `concurrency-gate` preserves arrival order across conflicting waves and does not reorder lower-priority tasks ahead of earlier conflicting writers.

## Documentation & Examples

- [Technical Specification](docs/spec.md)
- [Architecture & Rationale](docs/ARCHITECTURE_AND_RATIONALE.md)
- [Usage & Examples](docs/USAGE_AND_EXAMPLES.md)
- [Runnable Examples](examples/README.md)

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/

## License

MIT © [Serhii Kupriienko](https://github.com/skupriienko)
