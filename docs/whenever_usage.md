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
  columns and reconstruct on read (`instant.to_tz(name)`). See
  [`tests/test_sqlmodel_integration.py`](../tests/test_sqlmodel_integration.py)
  for the gap and the working pattern.
- **PostgreSQL** stores `InstantType` as native `TIMESTAMPTZ`, giving full
  roundtrip fidelity. (SQLite/MySQL drop timezone info and reattach UTC on
  read.)
