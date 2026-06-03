# whenever Usage Guide

A short, practical guide to [`whenever`](https://github.com/ariebovenberg/whenever).

## Quick Start

```python
from whenever import Instant, ZonedDateTime, TimeDelta

# Instant — an exact point on the UTC timeline
launch = Instant.from_utc(2024, 7, 4, 10, 36, 56)
launch.format_iso()                  # '2024-07-04T10:36:56Z'

# ZonedDateTime — a moment in a named timezone
party = ZonedDateTime(2023, 10, 28, hour=22, tz="Europe/Amsterdam")
launch.to_tz("Europe/Paris")         # view an Instant in a zone
party.to_instant()                   # drop the zone, keep the moment

# TimeDelta — a duration
shift = TimeDelta(hours=2, minutes=30)
shift.total("hours")                 # 2.5
party + shift                        # ZonedDateTime, DST-aware
party.add(hours=6) - party           # TimeDelta("PT6H")
```

## SQLModel Integration

[`whenever-sqlalchemy`](https://github.com/ariebovenberg/whenever-sqlalchemy)
provides the column types (`InstantType`, `PlainDateTimeType`, `DateType`,
`TimeType`). SQLModel does not auto-map whenever types, so pin each column
explicitly with `Field(sa_column=Column(...))`:

```python
from sqlalchemy import Column
from sqlmodel import Field, SQLModel
from whenever import Date, Instant, PlainDateTime, Time
from whenever_sqlalchemy import DateType, InstantType, PlainDateTimeType, TimeType

class Event(SQLModel, table=True):
    __tablename__ = "events"
    id: int | None = Field(default=None, primary_key=True)
    timestamp: Instant = Field(sa_column=Column(InstantType))
    scheduled: PlainDateTime | None = Field(
        default=None, sa_column=Column(PlainDateTimeType, nullable=True)
    )
    date: Date | None = Field(default=None, sa_column=Column(DateType, nullable=True))
    time: Time | None = Field(default=None, sa_column=Column(TimeType, nullable=True))
```

### Dialect / type notes

- **`ZonedDateTime` is not directly supported.** There is no
  `ZonedDateTimeType`. Persist the `Instant` plus the tz name in separate
  columns and reconstruct on read (`instant.to_tz(name)`).
- **PostgreSQL** stores `InstantType` as native `TIMESTAMPTZ`, giving full
  roundtrip fidelity. (SQLite/MySQL drop timezone info and reattach UTC on
  read.)

## Alembic Autogenerate

`alembic revision --autogenerate` renders the whenever-sqlalchemy column types
fully-qualified (`whenever_sqlalchemy.InstantType()`) but never imports
`whenever_sqlalchemy`, so the generated migration fails with
`NameError: name 'whenever_sqlalchemy' is not defined` on `alembic upgrade`.

Fix it with Alembic's `render_item` hook in `env.py`, which both overrides the
rendering and registers the missing import:

```python
# alembic/env.py
from whenever_sqlalchemy import DateType, InstantType, PlainDateTimeType, TimeType

WHENEVER_TYPES = (InstantType, PlainDateTimeType, DateType, TimeType)

def render_item(type_, obj, autogen_context):
    if type_ == "type" and isinstance(obj, WHENEVER_TYPES):
        autogen_context.imports.add("import whenever_sqlalchemy")
        return f"whenever_sqlalchemy.{obj.__class__.__name__}()"
    return False  # fall back to Alembic's default rendering

# pass it to every context.configure(...) call (online and offline):
context.configure(
    connection=connection,
    target_metadata=target_metadata,
    render_item=render_item,
)
```

This repo ships the hook ready-made as
`comparisons.alembic_integration.render_whenever_item`; the gap and the fix are
pinned by `tests/test_alembic_integration.py`.
