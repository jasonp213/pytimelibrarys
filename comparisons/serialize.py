from datetime import datetime
from zoneinfo import ZoneInfo

import arrow
import pendulum
from whenever import ZonedDateTime


def stdlib_create(year: int, month: int, day: int, hour: int, tz: str) -> datetime:
    return datetime(year, month, day, hour, 0, 0, tzinfo=ZoneInfo(tz))


def stdlib_serialize(dt: datetime) -> str:
    return dt.isoformat()


def stdlib_deserialize(s: str) -> datetime:
    return datetime.fromisoformat(s)


def whenever_create(
    year: int, month: int, day: int, hour: int, tz: str
) -> ZonedDateTime:
    return ZonedDateTime(year, month, day, hour=hour, tz=tz)


def whenever_serialize(dt: ZonedDateTime) -> str:
    return dt.format_iso()


def whenever_deserialize(s: str) -> ZonedDateTime:
    return ZonedDateTime.parse_iso(s)


def arrow_create(year: int, month: int, day: int, hour: int, tz: str) -> arrow.Arrow:
    return arrow.Arrow(year, month, day, hour, 0, 0, tzinfo=tz)


def arrow_serialize(dt: arrow.Arrow) -> str:
    return dt.isoformat()


def arrow_deserialize(s: str) -> arrow.Arrow:
    return arrow.get(s)


def pendulum_create(
    year: int, month: int, day: int, hour: int, tz: str
) -> pendulum.DateTime:
    return pendulum.datetime(year, month, day, hour, 0, 0, tz=tz)


def pendulum_serialize(dt: pendulum.DateTime) -> str:
    return dt.isoformat()


def pendulum_deserialize(s: str) -> pendulum.DateTime:
    return pendulum.parse(s)
