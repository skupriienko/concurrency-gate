# Usage & Examples

## Python API

```python
from concurrency_gate import ConcurrencyGate, TaskSpec

tasks = [
    TaskSpec(id="reader_1", reads=frozenset({"schema.sql"})),
    TaskSpec(id="reader_2", reads=frozenset({"schema.sql"})),
    TaskSpec(id="migrator", writes=frozenset({"schema.sql"})),
]
res = ConcurrencyGate().partition(tasks)
print(res.to_dict())
```

## Running the Examples

```bash
PYTHONPATH=src python examples/01_quickstart.py
PYTHONPATH=src python examples/02_real_world_pipeline.py
PYTHONPATH=src python examples/03_edge_cases_and_benchmark.py
```
