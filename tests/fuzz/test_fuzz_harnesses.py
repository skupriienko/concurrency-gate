"""Fuzzing harnesses for concurrency_gate (atheris-compatible + >=300 adversarial inputs)."""

from __future__ import annotations

import random

from concurrency_gate import ConcurrencyGate

try:
    import atheris  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    atheris = None


def fuzz_one_input(data: bytes) -> None:
    if atheris is not None:
        fdp = atheris.FuzzedDataProvider(data)
        spec_str = fdp.ConsumeUnicodeNoSurrogates(128)
    else:
        spec_str = data.decode("utf-8", errors="ignore")

    task = ConcurrencyGate.parse_task(spec_str)
    res = ConcurrencyGate().partition([task])
    assert res.total_tasks == 1


def test_adversarial_fuzz_corpus_320_inputs() -> None:
    rng = random.Random(42)
    for _ in range(320):
        length = rng.randint(0, 96)
        payload = bytes(rng.randint(0, 255) for _ in range(length))
        fuzz_one_input(payload)
    for edge in [b"", b":::", b"a:w=1,2:r=3,4", b"!!!:???"]:
        fuzz_one_input(edge)
