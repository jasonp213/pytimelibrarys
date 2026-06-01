"""Pydantic integration tests for whenever and pendulum."""

import pendulum
import pytest
from pydantic import ValidationError
from whenever import TimeDelta, ZonedDateTime

from comparisons.pydantic_integration import PendulumEvent, WheneverEvent

TZ = "Europe/Amsterdam"


class TestWheneverPydantic:
    def test_create_from_objects(self):
        event = WheneverEvent(
            start=ZonedDateTime(2023, 2, 23, hour=20, tz=TZ),
            duration=TimeDelta(hours=2, minutes=30),
        )
        assert event.start.hour == 20
        assert event.duration.total("hours") == 2.5

    def test_json_roundtrip(self):
        event = WheneverEvent(
            start=ZonedDateTime(2023, 2, 23, hour=20, tz=TZ),
            duration=TimeDelta(hours=2, minutes=30),
        )
        json_str = event.model_dump_json()
        event2 = WheneverEvent.model_validate_json(json_str)
        assert event2.start == event.start
        assert event2.duration == event.duration

    def test_json_output_format(self):
        event = WheneverEvent(
            start=ZonedDateTime(2023, 2, 23, hour=20, tz=TZ),
            duration=TimeDelta(hours=2, minutes=30),
        )
        json_str = event.model_dump_json()
        assert "2023-02-23T20:00:00+01:00[Europe/Amsterdam]" in json_str
        assert "PT2H30M" in json_str

    def test_parse_from_string(self):
        event = WheneverEvent.model_validate(
            {
                "start": "2023-02-23T20:00:00+01:00[Europe/Amsterdam]",
                "duration": "PT2H30M",
            }
        )
        assert event.start.tz == TZ
        assert event.duration.total("minutes") == 150

    def test_invalid_start_raises(self):
        with pytest.raises(ValidationError):
            WheneverEvent.model_validate({"start": "not-a-date", "duration": "PT1H"})

    def test_missing_field_raises(self):
        with pytest.raises(ValidationError):
            WheneverEvent.model_validate(
                {"start": "2023-02-23T20:00:00+01:00[Europe/Amsterdam]"}
            )

    @pytest.mark.parametrize(
        "iso,expected_hour",
        [
            ("2023-02-23T20:00:00+01:00[Europe/Amsterdam]", 20),
            ("2024-07-01T12:00:00+02:00[Europe/Amsterdam]", 12),
            ("2024-01-01T00:00:00+00:00[UTC]", 0),
        ],
    )
    def test_parse_various_timezones(self, iso, expected_hour):
        event = WheneverEvent.model_validate({"start": iso, "duration": "PT1H"})
        assert event.start.hour == expected_hour


class TestPendulumPydantic:
    def test_create_from_string(self):
        event = PendulumEvent(dt="2021-01-01T00:00:00+00:00")
        assert isinstance(event.dt, pendulum.DateTime)
        assert event.dt.year == 2021

    def test_create_from_object(self):
        dt = pendulum.datetime(2023, 2, 23, 20, 0, 0, tz=TZ)
        event = PendulumEvent(dt=dt)
        assert event.dt.hour == 20

    def test_json_roundtrip(self):
        event = PendulumEvent(dt="2021-01-01T00:00:00+00:00")
        json_str = event.model_dump_json()
        event2 = PendulumEvent.model_validate_json(json_str)
        assert event2.dt.year == event.dt.year
        assert event2.dt.month == event.dt.month
        assert event2.dt.day == event.dt.day
        assert event2.dt.hour == event.dt.hour

    def test_invalid_dt_raises(self):
        with pytest.raises(ValidationError):
            PendulumEvent(dt="not-a-date")

    @pytest.mark.parametrize(
        "iso,expected_year",
        [
            ("2021-01-01T00:00:00+00:00", 2021),
            ("2023-06-15T15:30:00+02:00", 2023),
            ("2000-12-31T23:59:59+00:00", 2000),
        ],
    )
    def test_parse_various_strings(self, iso, expected_year):
        event = PendulumEvent(dt=iso)
        assert event.dt.year == expected_year
