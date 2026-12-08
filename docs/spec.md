# concurrency-gate Technical Specification

## 1. Purpose and Scope
`concurrency-gate` prevents concurrent agent tasks from clobbering files or reading stale state. It partitions declared read/write task sets into conflict-free parallel execution waves satisfying symmetric Bernstein conditions:
- $W_1 \cap W_2 = \emptyset$ (no write-write race)
- $W_1 \cap R_2 = \emptyset$ (no read-after-write hazard)
- $R_1 \cap W_2 = \emptyset$ (no write-after-read hazard)

## 2. Public Interfaces

### Python API (`concurrency_gate`)
- `ConcurrencyGate.parse_task(task_spec: str) -> TaskSpec`: Parses `id:w=...:r=...` (or `id:target1,target2`) into a `TaskSpec`. Task specs whose raw identifier sanitizes to empty receive a deterministic SHA-256 prefix (`task_<8 hex chars>`).
- `ConcurrencyGate.partition(tasks: list[TaskSpec]) -> PartitionResult`: Schedules tasks into earliest Bernstein-safe `Stage` waves in $O(\sum(|R_i| + |W_i|))$ time using `last_writer_wave[path]` and `last_reader_wave[path]`, preserving arrival order across conflicting waves.
- Legacy wrappers: `parse_task_spec(task_spec: str) -> dict[str, Any]` and `partition_into_stages(tasks: list[dict[str, Any]]) -> tuple[...]`.
- Types: `TaskSpec`, `Stage`, `PartitionResult`.

### CLI (`concurrency-gate`)
- `concurrency-gate --task SPEC`: Parse/validate a single task spec.
- `concurrency-gate --verify-batch "t1:w=a.py;t2:r=a.py;t3:w=b.py" [--json]`: Partition a semicolon-separated batch into waves.

## 3. Rust Core & Fallback (`concurrency-gate-rs`)
- `rust/src/lib.rs` enforces `#![forbid(unsafe_code)]` with zero external crates.
- Interns resource paths into dense integer IDs and executes the $O(\sum(|R_i| + |W_i|))$ earliest-wave scheduler over a persistent `--worker` pipe, with a 1:1 pure-Python fallback.

## 4. Invariants
- Within any single wave (`Stage`), every pair of tasks satisfies all three Bernstein conditions.
- Conflicting tasks never reorder ahead of earlier conflicting writers.
- Zero `unsafe` code in Rust sources.
