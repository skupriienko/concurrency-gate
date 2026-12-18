"""Edge cases and Rust/Python benchmark for concurrency_gate."""

from __future__ import annotations

import time

from concurrency_gate.rust_core import (
    is_rust_available,
    partition_bernstein,
    partition_bernstein_py,
)


def main() -> None:
    tasks = [
        {"id": f"t_{i}", "writes": [f"file_{i % 10}.py"], "reads": [f"cfg_{i % 3}.json"]}
        for i in range(1000)
    ]

    t0 = time.perf_counter()
    py_res = partition_bernstein_py(tasks)
    t_py = time.perf_counter() - t0

    t1 = time.perf_counter()
    rs_res = partition_bernstein(tasks, use_rust=is_rust_available())
    t_rs = time.perf_counter() - t1

    print(
        f"Rust available: {is_rust_available()} | "
        f"py_stages={len(py_res['stages'])} ({t_py * 1000:.2f}ms) | "
        f"rs_stages={len(rs_res['stages'])} ({t_rs * 1000:.2f}ms)"
    )


if __name__ == "__main__":
    main()
