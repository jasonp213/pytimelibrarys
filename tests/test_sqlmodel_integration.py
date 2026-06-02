"""SQLModel integration tests for whenever (via whenever-sqlalchemy).

These tests document the integration *gap* between SQLModel and whenever as
well as the working path:

1. SQLModel cannot auto-map whenever types -> must use ``sa_column``.
2. ``table=True`` models skip Pydantic validation -> raw strings reach the
   DB driver and crash at flush.
3. With real whenever objects, the DB roundtrip is lossless.
4. ZonedDateTime has no column type and degrades silently in InstantType ->
   persist it as an Instant + tz name (the ZonedRecord pattern).
"""

import pytest
from sqlalchemy import Column
from sqlalchemy.exc import StatementError
from sqlmodel import Field, Session, SQLModel, create_engine, select
from whenever import Instant, PlainDateTime, ZonedDateTime
from whenever_sqlalchemy import InstantType

from comparisons.sqlmodel_integration import WheneverRecord, ZonedRecord


@pytest.fixture(name="engine")
def engine_fixture():
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    return engine


class TestIntegrationGap:
    """The rough edges a SQLModel user hits when reaching for whenever."""

    def test_bare_annotation_has_no_sqlalchemy_mapping(self):
        # SQLModel does not know how to map whenever types by itself, even
        # though whenever-sqlalchemy ships column types. type_annotation_map
        # targets SQLAlchemy's DeclarativeBase, which SQLModel does not use.
        with pytest.raises(ValueError, match="no matching SQLAlchemy type"):

            class BadRecord(SQLModel, table=True):
                __tablename__ = "bad_record"

                id: int | None = Field(default=None, primary_key=True)
                timestamp: Instant

    def test_table_model_skips_validation_for_strings(self):
        # table=True models do not run Pydantic validation, so a string is
        # stored verbatim rather than being coerced into an Instant.
        record = WheneverRecord(timestamp="2023-02-23T20:00:00Z")
        assert isinstance(record.timestamp, str)
        assert not isinstance(record.timestamp, Instant)

    def test_unvalidated_string_crashes_at_flush(self, engine):
        # The string only blows up when the column's bind processor runs.
        record = WheneverRecord(timestamp="2023-02-23T20:00:00Z")
        with Session(engine) as session:
            session.add(record)
            with pytest.raises(StatementError):
                session.commit()

    def test_model_validate_does_coerce(self):
        # Explicit validation (non-table path) coerces the string correctly.
        record = WheneverRecord.model_validate({"timestamp": "2023-02-23T20:00:00Z"})
        assert isinstance(record.timestamp, Instant)
        assert record.timestamp == Instant.from_utc(2023, 2, 23, 20, 0, 0)


class TestWorkingPath:
    """Passing real whenever objects works end to end."""

    def test_roundtrip_instant(self, engine):
        ts = Instant.from_utc(2023, 2, 23, 20, 0, 0)
        with Session(engine) as session:
            session.add(WheneverRecord(timestamp=ts))
            session.commit()
        with Session(engine) as session:
            row = session.exec(select(WheneverRecord)).one()
            assert isinstance(row.timestamp, Instant)
            assert row.timestamp == ts

    def test_roundtrip_optional_plaindatetime(self, engine):
        ts = Instant.from_utc(2024, 1, 1, 0, 0, 0)
        scheduled = PlainDateTime(2024, 7, 1, 12, 30, 0)
        with Session(engine) as session:
            session.add(WheneverRecord(timestamp=ts, scheduled=scheduled))
            session.commit()
        with Session(engine) as session:
            row = session.exec(select(WheneverRecord)).one()
            assert row.scheduled == scheduled

    def test_nullable_plaindatetime_defaults_none(self, engine):
        ts = Instant.from_utc(2024, 1, 1, 0, 0, 0)
        with Session(engine) as session:
            session.add(WheneverRecord(timestamp=ts))
            session.commit()
        with Session(engine) as session:
            row = session.exec(select(WheneverRecord)).one()
            assert row.scheduled is None

    def test_microsecond_truncation(self, engine):
        # whenever supports nanosecond precision; SQL TIMESTAMP stores at most
        # microseconds, so sub-microsecond digits are dropped on write.
        ts = Instant.from_utc(2023, 2, 23, 20, 0, 0, nanosecond=123_456_789)
        with Session(engine) as session:
            session.add(WheneverRecord(timestamp=ts))
            session.commit()
        with Session(engine) as session:
            row = session.exec(select(WheneverRecord)).one()
            assert row.timestamp == Instant.from_utc(
                2023, 2, 23, 20, 0, 0, nanosecond=123_456_000
            )

    def test_column_type_is_instanttype(self):
        col = WheneverRecord.__table__.c.timestamp
        assert isinstance(col.type, InstantType)


class TestZonedDateTimeGap:
    """ZonedDateTime is not supported by whenever-sqlalchemy."""

    def test_no_zoned_datetime_type_exists(self):
        import whenever_sqlalchemy

        assert not hasattr(whenever_sqlalchemy, "ZonedDateTimeType")

    def test_bare_zoned_annotation_has_no_mapping(self):
        with pytest.raises(ValueError, match="no matching SQLAlchemy type"):

            class BadZoned(SQLModel, table=True):
                __tablename__ = "bad_zoned"

                id: int | None = Field(default=None, primary_key=True)
                when: ZonedDateTime

    def test_instanttype_column_silently_degrades_to_instant(self, engine):
        # Forcing a ZonedDateTime into an InstantType column commits fine but
        # comes back as a plain Instant -- the timezone identity is lost.
        class Degraded(SQLModel, table=True):
            __tablename__ = "degraded"

            id: int | None = Field(default=None, primary_key=True)
            when: ZonedDateTime = Field(sa_column=Column(InstantType))

        SQLModel.metadata.create_all(engine, tables=[Degraded.__table__])
        zdt = ZonedDateTime(2023, 2, 23, hour=20, tz="Europe/Amsterdam")
        with Session(engine) as session:
            session.add(Degraded(when=zdt))
            session.commit()
        with Session(engine) as session:
            row = session.exec(select(Degraded)).one()
            assert isinstance(row.when, Instant)
            assert not isinstance(row.when, ZonedDateTime)


class TestZonedRecordPattern:
    """Storing ZonedDateTime as an Instant + tz name roundtrips losslessly."""

    def test_roundtrip_preserves_zone(self, engine):
        zdt = ZonedDateTime(2023, 2, 23, hour=20, tz="Europe/Amsterdam")
        with Session(engine) as session:
            session.add(ZonedRecord.from_zoned(zdt))
            session.commit()
        with Session(engine) as session:
            row = session.exec(select(ZonedRecord)).one()
            assert row.tz == "Europe/Amsterdam"
            assert row.zoned.exact_eq(zdt)

    def test_roundtrip_survives_dst_fold(self, engine):
        # 02:30 on the fall-back night occurs twice; the stored instant pins
        # which one, so the reconstructed offset is unambiguous.
        zdt = ZonedDateTime(
            2023, 10, 29, hour=2, minute=30, tz="Europe/Amsterdam", disambiguate="later"
        )
        with Session(engine) as session:
            session.add(ZonedRecord.from_zoned(zdt))
            session.commit()
        with Session(engine) as session:
            row = session.exec(select(ZonedRecord)).one()
            assert row.zoned.exact_eq(zdt)
