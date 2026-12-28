# `concurrency-gate` Architecture

## Overview

`concurrency-gate` is a linear-time, deterministic task-wave partitioner that prevents silent file overwrites (WAW), stale reads (RAW), and anti-dependence races (WAR) when dispatching parallel coding agents or CI jobs against a shared working tree. It enforces **symmetric Bernstein conditions** ($W_1 \cap W_2 = \emptyset$, $W_1 \cap R_2 = \emptyset$, $R_1 \cap W_2 = \emptyset$) in $O(\sum (|R_i| + |W_i|))$ time while preserving arrival order across conflicting waves.

The runtime has zero third-party Python dependencies (`dependencies = []`, Python 3.10+) and ships an optional Pure Safe Rust (`#![forbid(unsafe_code)]`, zero external crates) worker (`concurrency-gate-rs`) using dense integer path interning over a persistent `--worker` pipe with a 1:1 pure-Python fallback.

## Dual-Plane System Architecture

```text
  Task Batch (CLI --verify-batch | Python List[TaskSpec])
             id:w=src/a.py:r=src/cfg.py
                           |
                           v
  +--------------------------------------------------------+
  |           Parsing & Sanitization Layer                 |
  |  ConcurrencyGate.parse_task() / parse_task_spec()      |
  |  Empty ID -> SHA-256 prefix (task_<8 hex chars>)       |
  +--------------------------+-----------------------------+
                             |
                             v
  +--------------------------------------------------------+
  |       Linear-Time Bernstein Wave Scheduler             |
  |  ConcurrencyGate.partition() / partition_into_stages() |
  |  Tracks: last_writer_wave[path], last_reader_wave[path]|
  |  [concurrency-gate-rs worker] | [Pure-Python fallback] |
  +--------------------------+-----------------------------+
                             |
                             v
     PartitionResult(stages=[Wave 0, Wave 1, ...], conflicts)
                 (--json or Python dataclass)
```

## Module & Symbol Responsibilities

| Module / Component | Key Symbols | Responsibility |
| :--- | :--- | :--- |
| `concurrency_gate` | `ConcurrencyGate`, `ConcurrencyGate.parse_task()`, `ConcurrencyGate.partition()` | Primary object-oriented interface parsing `id:w=...:r=...` specs into typed `TaskSpec` objects and returning `PartitionResult` waves. |
| Legacy compatibility API | `parse_task_spec()`, `partition_into_stages()` | Dict/tuple interface returning `(stages, conflicts)` for older orchestrator integrations. |
| `concurrency_gate.cli` | `main()` (`--task`, `--verify-batch`, `--json`) | Command-line entrypoint emitting deterministic wave assignments and conflict records. |
| `rust/` worker | `concurrency-gate-rs` (`--worker`) | `#![forbid(unsafe_code)]`, zero-crate Rust worker using dense integer path interning over persistent stdio IPC. |

## Linear-Time Wave Assignment Algorithm

Naive pairwise Bernstein checking compares every task $i$ against every prior task $j$, scaling at $O(N^2 \cdot |P|)$. `concurrency-gate` eliminates the quadratic scan by maintaining two hash maps keyed by normalized resource path:

1. `last_writer_wave[path]`: the highest wave index assigned to any prior task writing `path`.
2. `last_reader_wave[path]`: the highest wave index assigned to any prior task reading `path`.

For each arriving task $T_i$ with read set $R_i$ and write set $W_i$:

```text
  earliest_wave = 0
  for p in W_i:
      earliest_wave = max(earliest_wave, last_writer_wave[p] + 1)  # WAW
      earliest_wave = max(earliest_wave, last_reader_wave[p] + 1)  # WAR
  for p in R_i:
      earliest_wave = max(earliest_wave, last_writer_wave[p] + 1)  # RAW
  assign T_i to wave = earliest_wave
  for p in W_i: last_writer_wave[p] = max(last_writer_wave[p], wave)
  for p in R_i: last_reader_wave[p] = max(last_reader_wave[p], wave)
```

Because each resource path is touched at most once per task declaration, total scheduling time is strictly linear in the sum of declared read/write set sizes: $O(\sum (|R_i| + |W_i|))$.

## Deterministic Identifier Normalization

When a task specification contains an empty or punctuation-only identifier, `concurrency-gate` derives a deterministic fallback identifier using a SHA-256 hex prefix (`task_<8 hex chars>`) instead of Python's process-randomized `hash()`. This guarantees identical wave outputs across hosts, Python versions, and `PYTHONHASHSEED` values.

## AIAG-VDA FMEA Table

| Failure Mode | Potential Effect | Severity | Cause | Occurrence | Detection | Mitigation |
| :--- | :--- | :---: | :--- | :---: | :--- | :--- |
| Undeclared runtime file write | Silent overwrite despite disjoint wave | 9 | Task mutates path omitted from `w=` set | 3 | Post-run diff audit | Document static-declaration boundary; use `git worktree` for dynamic writers |
| Quadratic scheduler slowdown | Orchestrator stalls on large batches | 6 | Pairwise $O(N^2)$ conflict comparisons | 3 | Benchmark suite (`examples/03_edge_cases_and_benchmark.py`) | Track `last_writer_wave` and `last_reader_wave` for $O(\sum (\|R_i\|+\|W_i\|))$ scheduling |
| Non-deterministic task ID collision | Flaky wave ordering across runs | 7 | Using salted `hash()` on empty IDs | 2 | Repeatability tests | Derive `task_<8 hex chars>` from SHA-256 |
| Rust worker binary absent | Subprocess launch failure | 4 | Installed without Cargo build | 4 | Worker probe | Transparent 1:1 pure-Python fallback |
| Non-file side effects (DB/port) | Race on shared external resource | 8 | Only filesystem paths declared | 3 | Spec review | Encode external resources as synthetic resource keys (e.g., `db:users`) |

## Operational Boundaries & Non-Goals

- **Static Declarations Only:** `concurrency-gate` trusts caller-declared `r=` and `w=` sets. If tasks discover files dynamically at runtime, isolate them with `git worktree` or containers.
- **No Priority Reordering:** Arrival order is preserved across conflicting waves; a lower-priority task will not jump ahead of an earlier conflicting writer.
- **No Build Caching or Remote Execution:** Use `Bazel`, `Nx`, or `Turborepo` when you need content-addressed caching, remote build workers, or affected-graph CI pruning.

## Verification Strategy

- `pytest` runs with `-W error` across `tests/`, covering unit, integration, and Hypothesis property tests (`fuzz_long` marker separated for Atheris).
- `[tool.mutmut]` targets `src/concurrency_gate/`.
- `ruff check .` (`line-length = 100`) and `mypy --strict` enforce static hygiene.
- Runnable examples: `examples/01_quickstart.py`, `examples/02_real_world_pipeline.py`, `examples/03_edge_cases_and_benchmark.py`.

## Compatibility & Runtime Matrix

| Environment | Support | Notes |
| :--- | :--- | :--- |
| Python 3.10–3.13 | Primary | Zero third-party runtime dependencies (`dependencies = []`) |
| Rust Worker (`concurrency-gate-rs`) | Optional | `#![forbid(unsafe_code)]`, zero external crates, dense integer interning |
| CLI (`concurrency-gate --json`) | Supported | Single-task or batch wave partitioning with deterministic JSON |
| CI/CD Runners | Supported | Sub-millisecond cold start, no background daemon |

## Detailed Edge Cases & Invariants

- **Self-Overlap Within One Task:** A task that both reads and writes the same path (`r=a.py:w=a.py`) does not conflict with itself; it updates both `last_reader_wave` and `last_writer_wave`.
- **Multiple Concurrent Readers:** Disjoint readers (`r=a.py`, `r=a.py`) share the same wave because Bernstein conditions permit $R_1 \cap R_2 \neq \emptyset$.
- **Reader Followed by Writer (WAR):** A writer arriving after a reader on the same path is placed at `last_reader_wave[path] + 1` to prevent anti-dependence races.
- **Writer Followed by Reader (RAW):** A reader arriving after a writer on the same path is placed at `last_writer_wave[path] + 1` to prevent stale reads.
- **Writer Followed by Writer (WAW):** Two writers on the same path are strictly serialized in arrival order (`last_writer_wave[path] + 1`).
- **Path Normalization:** Canonical resource keys ensure equivalent path strings match consistently inside `last_writer_wave` and `last_reader_wave`.
- **Zero Side Effects:** `partition()` is pure and never touches the filesystem, git index, or network.
- **Dense Integer Interning (Rust):** `concurrency-gate-rs` maps unique path strings to dense integer IDs so hot-loop lookups avoid repeated hashing and heap allocations.
- **Fallback Parity:** Python and Rust produce identical `stages` and `conflicts` across all unit, property, and fuzz suites.
