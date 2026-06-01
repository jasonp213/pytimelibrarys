"""Benchmark serialize and deserialize independently across all four datetime libraries."""

import pytest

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

STDLIB_ISO = "2023-02-23T20:00:00+01:00"
WHENEVER_ISO = "2023-02-23T20:00:00+01:00[Europe/Amsterdam]"
ARROW_ISO = "2023-02-23T20:00:00+01:00"
PENDULUM_ISO = "2023-02-23T20:00:00+01:00"


@pytest.fixture(scope="module")
def stdlib_dt():
    return stdlib_create(YEAR, MONTH, DAY, HOUR, TZ)


@pytest.fixture(scope="module")
def whenever_dt():
    return whenever_create(YEAR, MONTH, DAY, HOUR, TZ)


@pytest.fixture(scope="module")
def arrow_dt():
    return arrow_create(YEAR, MONTH, DAY, HOUR, TZ)


@pytest.fixture(scope="module")
def pendulum_dt():
    return pendulum_create(YEAR, MONTH, DAY, HOUR, TZ)


# --- serialize ---


def test_bench_serialize_stdlib(benchmark, stdlib_dt):
    benchmark(stdlib_serialize, stdlib_dt)


def test_bench_serialize_whenever(benchmark, whenever_dt):
    benchmark(whenever_serialize, whenever_dt)


def test_bench_serialize_arrow(benchmark, arrow_dt):
    benchmark(arrow_serialize, arrow_dt)


def test_bench_serialize_pendulum(benchmark, pendulum_dt):
    benchmark(pendulum_serialize, pendulum_dt)


# --- deserialize ---


def test_bench_deserialize_stdlib(benchmark):
    benchmark(stdlib_deserialize, STDLIB_ISO)


def test_bench_deserialize_whenever(benchmark):
    benchmark(whenever_deserialize, WHENEVER_ISO)


def test_bench_deserialize_arrow(benchmark):
    benchmark(arrow_deserialize, ARROW_ISO)


def test_bench_deserialize_pendulum(benchmark):
    benchmark(pendulum_deserialize, PENDULUM_ISO)
