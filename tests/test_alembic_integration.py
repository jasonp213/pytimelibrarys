"""Alembic autogenerate integration tests for whenever (via whenever-sqlalchemy).

These tests document the integration *gap* between Alembic's autogenerate and
whenever-sqlalchemy's column types, plus the ``render_item`` fix:

1. Autogenerate renders ``whenever_sqlalchemy.InstantType()`` but never imports
   ``whenever_sqlalchemy`` -> the generated migration NameErrors at upgrade.
2. Installing ``render_whenever_item`` as Alembic's ``render_item`` hook injects
   the import (and drops the spurious ``timezone=True`` repr) -> upgrade works.

The test scaffolds a real Alembic environment in a temp dir, because the patch
lives in ``env.py``; rendering it any other way would not exercise the actual
fix path.
"""

import textwrap
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config

# A minimal env.py. ``render_item=render_whenever_item`` is conditionally added
# so the same scaffold can be run with and without the patch.
ENV_PY = """
from alembic import context
from sqlalchemy import Column, Integer, MetaData, Table, engine_from_config, pool
from whenever_sqlalchemy import InstantType, PlainDateTimeType

from comparisons.alembic_integration import render_whenever_item

target_metadata = MetaData()
Table(
    "events",
    target_metadata,
    Column("id", Integer, primary_key=True),
    Column("timestamp", InstantType, nullable=False),
    Column("scheduled", PlainDateTimeType, nullable=True),
)

config = context.config
connectable = engine_from_config(
    config.get_section(config.config_ini_section),
    prefix="sqlalchemy.",
    poolclass=pool.NullPool,
)
with connectable.connect() as connection:
    opts = dict(connection=connection, target_metadata=target_metadata)
    if {patch}:
        opts["render_item"] = render_whenever_item
    context.configure(**opts)
    with context.begin_transaction():
        context.run_migrations()
"""

# The stock Alembic script template; ``${imports}`` is the placeholder the
# render_item hook feeds the extra import into.
SCRIPT_MAKO = '''"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

revision: str = ${repr(up_revision)}
down_revision: Union[str, None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
'''


def _scaffold(root: Path, *, patch: bool) -> Config:
    """Lay out a runnable Alembic project and return its Config."""
    (root / "versions").mkdir()
    (root / "script.py.mako").write_text(SCRIPT_MAKO)
    (root / "env.py").write_text(ENV_PY.format(patch=patch))
    (root / "alembic.ini").write_text(
        textwrap.dedent(
            f"""
            [alembic]
            script_location = {root}
            sqlalchemy.url = sqlite:///{root / "test.db"}
            """
        )
    )
    cfg = Config(str(root / "alembic.ini"))
    # env.py imports ``comparisons`` -- make sure it is importable.
    cfg.attributes["__test_marker__"] = True
    return cfg


def _autogenerate(cfg: Config, root: Path) -> str:
    command.revision(cfg, message="init", autogenerate=True)
    return next((root / "versions").glob("*.py")).read_text()


class TestAutogenerateGap:
    """Without the patch, the migration references an unimported name."""

    def test_renders_qualified_type_without_import(self, tmp_path):
        cfg = _scaffold(tmp_path, patch=False)
        script = _autogenerate(cfg, tmp_path)
        # The type is referenced fully-qualified...
        assert "whenever_sqlalchemy.InstantType" in script
        # ...but the name is never imported -> a broken migration.
        assert "import whenever_sqlalchemy" not in script

    def test_upgrade_raises_name_error(self, tmp_path):
        cfg = _scaffold(tmp_path, patch=False)
        _autogenerate(cfg, tmp_path)
        with pytest.raises(NameError, match="whenever_sqlalchemy"):
            command.upgrade(cfg, "head")


class TestRenderItemFix:
    """With render_whenever_item installed, the migration is self-contained."""

    def test_injects_import(self, tmp_path):
        cfg = _scaffold(tmp_path, patch=True)
        script = _autogenerate(cfg, tmp_path)
        assert "import whenever_sqlalchemy" in script
        assert "whenever_sqlalchemy.InstantType()" in script

    def test_drops_spurious_impl_repr(self, tmp_path):
        # Default TypeDecorator repr leaks impl kwargs (InstantType(timezone=True));
        # the hook renders a clean, argument-free constructor.
        cfg = _scaffold(tmp_path, patch=True)
        script = _autogenerate(cfg, tmp_path)
        assert "InstantType(timezone=True)" not in script

    def test_upgrade_succeeds(self, tmp_path):
        cfg = _scaffold(tmp_path, patch=True)
        _autogenerate(cfg, tmp_path)
        command.upgrade(cfg, "head")  # no NameError

        # The table and its whenever-backed columns now exist.
        from sqlalchemy import create_engine, inspect

        engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
        cols = {c["name"] for c in inspect(engine).get_columns("events")}
        assert {"id", "timestamp", "scheduled"} <= cols
