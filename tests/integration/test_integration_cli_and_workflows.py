"""Integration tests for concurrency-gate CLI and Rust worker."""

from __future__ import annotations

import json
import subprocess
import sys

from concurrency_gate.rust_core import is_rust_available, partition_bernstein


def test_cli_verify_batch_json() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "concurrency_gate.cli",
            "--verify-batch",
            "t1:w=a.py;t2:r=a.py;t3:w=b.py",
            "--json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(proc.stdout)
    assert data["status"] == "OK"
    assert data["stages"] == [["t1", "t3"], ["t2"]]


def test_rust_worker_integration() -> None:
    tasks = [
        {"id": "a", "writes": ["x"], "reads": []},
        {"id": "b", "writes": [], "reads": ["x"]},
        {"id": "c", "writes": ["y"], "reads": []},
    ]
    res = partition_bernstein(tasks, use_rust=is_rust_available())
    assert res["ok"] is True
    assert res["stages"] == [["a", "c"], ["b"]]
    assert res["max_concurrency"] == 2
