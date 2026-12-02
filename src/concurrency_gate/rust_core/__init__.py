"""Pure safe Rust core bridge with 1:1 pure-Python fallback."""

from concurrency_gate.rust_core.fallback import partition_bernstein_py
from concurrency_gate.rust_core.worker import (
    RustWorker,
    is_rust_available,
    partition_bernstein,
)

__all__ = [
    "RustWorker",
    "is_rust_available",
    "partition_bernstein",
    "partition_bernstein_py",
]
