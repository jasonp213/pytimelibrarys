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
"""

from sqlalchemy import Column
from sqlmodel import Field, SQLModel
from whenever import Instant, PlainDateTime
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
