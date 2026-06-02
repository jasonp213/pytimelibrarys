# Development & Test Guide

Development and testing instructions for this repo. See [README.md](README.md) for motivation, library overview, and benchmark notes.

## Setup

```bash
uv sync
```

## Running Benchmarks

Serialize and deserialize performance is measured independently across all four libraries.

```bash
uv run pytest tests/test_benchmark_serialize.py -v --benchmark-sort=name --benchmark-json=resources/benchmark.json
```

To regenerate the chart after a new benchmark run:

```bash
uv run python scripts/generate_benchmark_chart.py
```

Outputs:
- Chart: `resources/benchmark.png`
- Raw data: `resources/benchmark.json`

## Development

Pre-commit hooks run `ruff check` and `ruff format` on every commit.

```bash
uv run prek install   # install hooks
uv run ruff check .   # lint
uv run ruff format .  # format
```
