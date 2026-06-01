# Python Datetime Libraries Comparison

Benchmarks and integration notes for Python datetime/time-handling libraries.

## Environment

- Python 3.13
- macOS M4 Pro
- Package manager: [uv](https://github.com/astral-sh/uv)

## Libraries

| Library | Source |
|---|---|
| `datetime` | stdlib (Python ≥ 3.13) |
| [whenever](https://github.com/ariebovenberg/whenever) | `whenever>=0.10.0` |
| [Arrow](https://github.com/arrow-py/arrow) | `arrow>=1.4.0` |
| [Pendulum](https://github.com/python-pendulum/pendulum) | `pendulum>=3.2.0` |

## Setup

```bash
uv sync
```

## Comparisons

### Benchmark

Serialize and deserialize performance measured independently across all four libraries.

Run with:

```bash
uv run pytest tests/test_benchmark_serialize.py -v --benchmark-sort=name
```

Results (macOS M4 Pro, Python 3.13):

![Benchmark chart](resources/benchmark.png)

Raw data: [`resources/benchmark.json`](resources/benchmark.json)

To regenerate the chart after a new benchmark run:

```bash
uv run python scripts/generate_benchmark_chart.py
```

Key takeaways:
- **`whenever`** is the fastest serializer (~5× faster than `stdlib`/`arrow`).
- **`stdlib`** and **`whenever`** dominate deserialization; `arrow` is ~150× slower than `stdlib`.

### Pydantic Integration

#### whenever

> **Note:** Pydantic support is still in beta and may change in the future.
> whenever's parsing is stricter than Pydantic's default `datetime` parsing behavior.

```python
from pydantic import BaseModel
from whenever import ZonedDateTime, TimeDelta

class Event(BaseModel):
    start: ZonedDateTime
    duration: TimeDelta

event = Event(
    start=ZonedDateTime(2023, 2, 23, hour=20, tz="Europe/Amsterdam"),
    duration=TimeDelta(hours=2, minutes=30),
)
event.model_dump_json()
# '{"start":"2023-02-23T20:00:00+01:00[Europe/Amsterdam]","duration":"PT2H30M"}'
```

Reference: [whenever parsing guide](https://github.com/ariebovenberg/whenever/blob/dff2171d0ee61bae897d76d46070392838aade67/docs/guide/parsing.md?plain=1#L88)

#### Pendulum

Pendulum integrates via [`pydantic-extra-types`](https://github.com/pydantic/pydantic-extra-types):

```python
from pydantic import BaseModel
from pydantic_extra_types.pendulum_dt import DateTime

class Event(BaseModel):
    dt: DateTime

Event(dt="2021-01-01T00:00:00+00:00")
# Event(dt=DateTime(2021, 1, 1, 0, 0, 0, tzinfo=FixedTimezone(0, name="+00:00")))
```

## Development

Pre-commit hooks run `ruff check` and `ruff format` on every commit.

```bash
uv run prek install   # install hooks
uv run ruff check .   # lint
uv run ruff format .  # format
```
