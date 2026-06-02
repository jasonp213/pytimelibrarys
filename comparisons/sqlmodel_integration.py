"""SQLModel integration for whenever, via whenever-sqlalchemy.

SQLModel is built on SQLAlchemy + Pydantic. whenever-sqlalchemy ships
SQLAlchemy ``TypeDecorator`` column types (``InstantType`` etc.), but SQLModel
does not know how to map whenever's Python types to those columns
automatically. The gap and its workaround are exercised in
``tests/test_sqlmodel_integration.py``.

Key points:

- ``timestamp: Instant`` alone raises
  ``ValueError: <class 'whenever.Instant'> has no matching SQLAlchemy type``.
  whenever-sqlalchemy's ``type_annotation_map`` targets a SQLAlchemy
  ``DeclarativeBase`` and is *not* consulted by SQLModel's own type mapping.
- The fix is to pin the column explicitly with
  ``Field(sa_column=Column(InstantType))``.
- ``table=True`` models skip Pydantic validation, so a raw string assigned to
  a whenever field stays a string and only blows up at flush time. Pass real
  whenever objects (or go through ``model_validate``).
- ``ZonedDateTime`` is **not supported at all**: whenever-sqlalchemy ships no
  ``ZonedDateTimeType``. Forcing one into an ``InstantType`` column silently
  degrades it to a plain ``Instant``, dropping the timezone identity. Store the
  ``Instant`` plus the tz name in separate columns and reconstruct on read --
  see ``ZonedRecord`` below.
"""

from sqlalchemy import Column
from sqlmodel import Field, SQLModel
from whenever import Instant, PlainDateTime, ZonedDateTime
from whenever_sqlalchemy import InstantType, PlainDateTimeType


class WheneverRecord(SQLModel, table=True):
    """A table model storing whenever datetimes via explicit column types."""

    __tablename__ = "whenever_record"

    id: int | None = Field(default=None, primary_key=True)
    # Must specify sa_column: SQLModel cannot map whenever types on its own.
    timestamp: Instant = Field(sa_column=Column(InstantType))
    scheduled: PlainDateTime | None = Field(
        default=None, sa_column=Column(PlainDateTimeType, nullable=True)
    )


class ZonedRecord(SQLModel, table=True):
    """Store a ``ZonedDateTime`` as an ``Instant`` plus its tz name.

    There is no ``ZonedDateTimeType``, so the timezone identity has to be
    persisted separately. The instant pins the exact moment (so the UTC offset
    is unambiguous on read, even across DST transitions) and ``tz`` records
    which zone to reattach.
    """

    __tablename__ = "zoned_record"

    id: int | None = Field(default=None, primary_key=True)
    moment: Instant = Field(sa_column=Column(InstantType))
    tz: str

    @classmethod
    def from_zoned(cls, value: ZonedDateTime) -> "ZonedRecord":
        return cls(moment=value.to_instant(), tz=value.tz)

    @property
    def zoned(self) -> ZonedDateTime:
        return self.moment.to_tz(self.tz)
