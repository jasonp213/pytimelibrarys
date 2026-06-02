# Python Datetime Libraries Comparison

Benchmarks and integration notes for Python datetime/time-handling libraries.

## Requirement

- Package manager: [uv](https://github.com/astral-sh/uv)

## Libraries

| Library | Source |
|---|---|
| `datetime` | stdlib (Python ≥ 3.13) |
| [whenever](https://github.com/ariebovenberg/whenever) | `whenever>=0.10.0` |
| [Arrow](https://github.com/arrow-py/arrow) | `arrow>=1.4.0` |
| [Pendulum](https://github.com/python-pendulum/pendulum) | `pendulum>=3.2.0` |

## Benchmark Results

Serialize and deserialize performance measured independently across all four libraries.

Results (macOS M4 Pro, Python 3.13):

![Benchmark chart](resources/benchmark.png)

Raw data: [`resources/benchmark.json`](resources/benchmark.json)

Key takeaways:
- **`whenever`** is the fastest serializer (~5× faster than `stdlib`/`arrow`).
- **`stdlib`** and **`whenever`** dominate deserialization; `arrow` is ~150× slower than `stdlib`.

## Integration Notes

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

### SQLModel Integration

SQLModel is built on SQLAlchemy + Pydantic. [`whenever-sqlalchemy`](https://github.com/ariebovenberg/whenever-sqlalchemy) ships SQLAlchemy column types (`InstantType`, `PlainDateTimeType`, `DateType`, `TimeType`), but the SQLModel pairing has rough edges. See [`tests/test_sqlmodel_integration.py`](tests/test_sqlmodel_integration.py).

**The gap:**

1. **No automatic type mapping.** A bare `timestamp: Instant` field raises `ValueError: <class 'whenever.Instant'> has no matching SQLAlchemy type`. whenever-sqlalchemy's `type_annotation_map` targets SQLAlchemy's `DeclarativeBase`, which SQLModel does not consult. You must pin the column explicitly:

   ```python
   from sqlalchemy import Column
   from sqlmodel import Field, SQLModel
   from whenever import Instant
   from whenever_sqlalchemy import InstantType

   class Event(SQLModel, table=True):
       id: int | None = Field(default=None, primary_key=True)
       timestamp: Instant = Field(sa_column=Column(InstantType))
   ```

2. **`table=True` models skip Pydantic validation.** Assigning a string (`Event(timestamp="2023-02-23T20:00:00Z")`) leaves it a `str` in memory and only fails at flush with `'str' object has no attribute 'to_stdlib'`. Pass real whenever objects, or coerce up front via `Event.model_validate(...)`.

3. **No `ZonedDateTime` support.** whenever-sqlalchemy ships no `ZonedDateTimeType`. A bare `ZonedDateTime` field hits the same "no matching SQLAlchemy type" error, and forcing one into an `InstantType` column commits fine but **silently comes back as a plain `Instant`** — the timezone identity is gone. Persist the `Instant` plus the tz name in separate columns and reconstruct on read:

   ```python
   class ZonedRecord(SQLModel, table=True):
       id: int | None = Field(default=None, primary_key=True)
       moment: Instant = Field(sa_column=Column(InstantType))
       tz: str

       @classmethod
       def from_zoned(cls, value: ZonedDateTime) -> "ZonedRecord":
           return cls(moment=value.to_instant(), tz=value.tz)

       @property
       def zoned(self) -> ZonedDateTime:
           return self.moment.to_tz(self.tz)
   ```

   The instant pins the exact moment, so the reconstructed offset is unambiguous even across DST fall-back transitions.

With actual whenever objects, the DB roundtrip is lossless (sub-microsecond digits are truncated, as `TIMESTAMP` columns store at most microsecond precision).
