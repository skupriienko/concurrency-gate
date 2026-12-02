# Architecture & Rationale

## 1. Symmetric Bernstein Conditions in $O(\sum(|R_i| + |W_i|))$

Two tasks $T_1$ and $T_2$ can execute concurrently if and only if:
- $W_1 \cap W_2 = \emptyset$ (no write-write race)
- $W_1 \cap R_2 = \emptyset$ (no read-after-write hazard)
- $R_1 \cap W_2 = \emptyset$ (no write-after-read hazard)

Instead of an $O(N^2)$ pairwise scan, `ConcurrencyGate.partition()` maintains `last_writer_wave[path]` and `last_reader_wave[path]`. Each task's earliest safe wave is computed in $O(|R_i| + |W_i|)$ time, guaranteeing both pairwise Bernstein safety within every wave and arrival-order preservation across conflicting waves.

## 2. Deterministic Fallback IDs

Task specifications whose raw identifier sanitizes to an empty string receive a deterministic SHA-256 prefix (`task_<8 hex chars>`) rather than Python's randomized `hash()`.

## 3. Pure Safe Rust Core (`concurrency-gate-rs`)

`rust/src/lib.rs` enforces `#![forbid(unsafe_code)]` with zero external crates. It interns resource paths into dense integer IDs and executes the same $O(\sum(|R_i| + |W_i|))$ earliest-wave scheduler over a persistent `--worker` pipe.
