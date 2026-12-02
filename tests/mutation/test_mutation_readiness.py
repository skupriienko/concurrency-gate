"""Mutation-readiness tests for concurrency_gate."""

from __future__ import annotations

from pathlib import Path

import tomllib


def test_mutmut_configuration_present() -> None:
    root = Path(__file__).resolve().parents[2]
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    mut = data["tool"]["mutmut"]
    assert mut["paths_to_mutate"] == ["src/concurrency_gate/"]
    assert mut["tests_dir"] == ["tests/"]
