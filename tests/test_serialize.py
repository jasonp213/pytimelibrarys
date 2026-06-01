"""Correctness tests for serialize/deserialize across all four datetime libraries."""

from datetime import datetime

import arrow
import pendulum
import pytest
from whenever import ZonedDateTime

from comparisons.serialize import (
    arrow_create,
    arrow_deserialize,
    arrow_serialize,
    pendulum_create,
    pendulum_deserialize,
    pendulum_serialize,
    stdlib_create,
    stdlib_deserialize,
    stdlib_serialize,
    whenever_create,
    whenever_deserialize,
    whenever_serialize,
)

TZ = "Europe/Amsterdam"
YEAR, MONTH, DAY, HOUR = 2023, 2, 23, 20


class TestStdlib:
    def test_create(self):
        dt = stdlib_create(YEAR, MONTH, DAY, HOUR, TZ)
        assert isinstance(dt, datetime)
        assert dt.year == YEAR
        assert dt.month == MONTH
        assert dt.day == DAY
        assert dt.hour == HOUR
        assert str(dt.tzinfo) == TZ

    def test_serialize(self):
        dt = stdlib_create(YEAR, MONTH, DAY, HOUR, TZ)
        s = stdlib_serialize(dt)
        assert s == "2023-02-23T20:00:00+01:00"

    def test_roundtrip(self):
        dt = stdlib_create(YEAR, MONTH, DAY, HOUR, TZ)
        s = stdlib_serialize(dt)
        dt2 = stdlib_deserialize(s)
        assert dt2.year == dt.year
        assert dt2.month == dt.month
        assert dt2.day == dt.day
        assert dt2.hour == dt.hour
        assert dt2.utcoffset() == dt.utcoffset()

    def test_deserialize_known_string(self):
        dt = stdlib_deserialize("2023-02-23T20:00:00+01:00")
        assert dt.year == YEAR
        assert dt.hour == HOUR


class TestWhenever:
    def test_create(self):
        dt = whenever_create(YEAR, MONTH, DAY, HOUR, TZ)
        assert isinstance(dt, ZonedDateTime)
        assert dt.year == YEAR
        assert dt.month == MONTH
        assert dt.day == DAY
        assert dt.hour == HOUR

    def test_serialize(self):
        dt = whenever_create(YEAR, MONTH, DAY, HOUR, TZ)
        s = whenever_serialize(dt)
        assert s == "2023-02-23T20:00:00+01:00[Europe/Amsterdam]"

    def test_roundtrip(self):
        dt = whenever_create(YEAR, MONTH, DAY, HOUR, TZ)
        s = whenever_serialize(dt)
        dt2 = whenever_deserialize(s)
        assert dt2 == dt

    def test_deserialize_known_string(self):
        dt = whenever_deserialize("2023-02-23T20:00:00+01:00[Europe/Amsterdam]")
        assert dt.year == YEAR
        assert dt.hour == HOUR
        assert dt.tz == TZ

    def test_serialize_includes_iana_tz(self):
        dt = whenever_create(YEAR, MONTH, DAY, HOUR, TZ)
        s = whenever_serialize(dt)
        assert "[Europe/Amsterdam]" in s


class TestArrow:
    def test_create(self):
        dt = arrow_create(YEAR, MONTH, DAY, HOUR, TZ)
        assert isinstance(dt, arrow.Arrow)
        assert dt.year == YEAR
        assert dt.month == MONTH
        assert dt.day == DAY
        assert dt.hour == HOUR

    def test_serialize(self):
        dt = arrow_create(YEAR, MONTH, DAY, HOUR, TZ)
        s = arrow_serialize(dt)
        assert s == "2023-02-23T20:00:00+01:00"

    def test_roundtrip(self):
        dt = arrow_create(YEAR, MONTH, DAY, HOUR, TZ)
        s = arrow_serialize(dt)
        dt2 = arrow_deserialize(s)
        assert dt2.year == dt.year
        assert dt2.month == dt.month
        assert dt2.day == dt.day
        assert dt2.hour == dt.hour
        assert dt2.utcoffset() == dt.utcoffset()

    def test_deserialize_known_string(self):
        dt = arrow_deserialize("2023-02-23T20:00:00+01:00")
        assert dt.year == YEAR
        assert dt.hour == HOUR


class TestPendulum:
    def test_create(self):
        dt = pendulum_create(YEAR, MONTH, DAY, HOUR, TZ)
        assert isinstance(dt, pendulum.DateTime)
        assert dt.year == YEAR
        assert dt.month == MONTH
        assert dt.day == DAY
        assert dt.hour == HOUR

    def test_serialize(self):
        dt = pendulum_create(YEAR, MONTH, DAY, HOUR, TZ)
        s = pendulum_serialize(dt)
        assert s == "2023-02-23T20:00:00+01:00"

    def test_roundtrip(self):
        dt = pendulum_create(YEAR, MONTH, DAY, HOUR, TZ)
        s = pendulum_serialize(dt)
        dt2 = pendulum_deserialize(s)
        assert dt2.year == dt.year
        assert dt2.month == dt.month
        assert dt2.day == dt.day
        assert dt2.hour == dt.hour
        assert dt2.utcoffset() == dt.utcoffset()

    def test_deserialize_known_string(self):
        dt = pendulum_deserialize("2023-02-23T20:00:00+01:00")
        assert dt.year == YEAR
        assert dt.hour == HOUR


class TestCrossLibraryConsistency:
    """All libraries should agree on the moment in time for the same instant."""

    def test_utc_offset_agreement(self):
        std = stdlib_create(YEAR, MONTH, DAY, HOUR, TZ)
        wh = whenever_create(YEAR, MONTH, DAY, HOUR, TZ)
        ar = arrow_create(YEAR, MONTH, DAY, HOUR, TZ)
        pe = pendulum_create(YEAR, MONTH, DAY, HOUR, TZ)

        expected_offset_hours = 1
        assert std.utcoffset().total_seconds() == expected_offset_hours * 3600
        assert wh.offset.total("seconds") == expected_offset_hours * 3600
        assert ar.utcoffset().total_seconds() == expected_offset_hours * 3600
        assert pe.utcoffset().total_seconds() == expected_offset_hours * 3600

    def test_iso_string_without_iana_matches(self):
        # All libs except whenever emit a plain offset ISO string
        std_s = stdlib_serialize(stdlib_create(YEAR, MONTH, DAY, HOUR, TZ))
        ar_s = arrow_serialize(arrow_create(YEAR, MONTH, DAY, HOUR, TZ))
        pe_s = pendulum_serialize(pendulum_create(YEAR, MONTH, DAY, HOUR, TZ))
        assert std_s == ar_s == pe_s

    @pytest.mark.parametrize(
        "tz,expected_offset",
        [
            ("UTC", 0),
            ("Europe/Amsterdam", 1),
            ("America/New_York", -5),
        ],
    )
    def test_utc_offset_various_zones(self, tz, expected_offset):
        # February 23 — no DST active for Amsterdam or New York
        dt = whenever_create(YEAR, MONTH, DAY, HOUR, tz)
        assert dt.offset.total("hours") == expected_offset
