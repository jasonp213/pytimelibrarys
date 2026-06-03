"""Alembic autogenerate integration for whenever (via whenever-sqlalchemy).

``whenever-sqlalchemy`` ships ``TypeDecorator`` column types (``InstantType``,
``PlainDateTimeType``, ``DateType``, ``TimeType``). They work fine at runtime,
but ``alembic revision --autogenerate`` does **not** know how to render them
into a migration script on its own. The gap and its workaround are exercised in
``tests/test_alembic_integration.py``.

The gap
-------

Alembic renders a column whose type lives outside the ``sqlalchemy`` namespace
by its *fully qualified* name, e.g.::

    sa.Column('timestamp', whenever_sqlalchemy.InstantType(), nullable=True)

but it only emits ``from alembic import op`` and ``import sqlalchemy as sa`` in
the script header. The ``whenever_sqlalchemy`` name is never imported, so the
generated migration raises ``NameError: name 'whenever_sqlalchemy' is not
defined`` the moment ``alembic upgrade`` runs it. (Before that, the default
``TypeDecorator`` repr also leaks the ``impl`` keyword -- ``InstantType`` comes
out as ``InstantType(timezone=True)`` -- which is noise at best.)

The fix
-------

Alembic exposes a ``render_item`` hook for exactly this. It runs once per
rendered object; returning a string overrides the default rendering, and adding
to ``autogen_context.imports`` injects an import into the script header (via the
``${imports}`` placeholder in ``script.py.mako``). Wire :func:`render_whenever_item`
into the ``context.configure(...)`` calls in your Alembic ``env.py``::

    # alembic/env.py
    from comparisons.alembic_integration import render_whenever_item

    def run_migrations_online() -> None:
        ...
        with connectable.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                render_item=render_whenever_item,   # <-- the patch
            )
            with context.begin_transaction():
                context.run_migrations()

    # offline mode (context.configure(url=..., ...)) takes the same kwarg.

With the hook installed, the same column renders as a clean, importable
``whenever_sqlalchemy.InstantType()`` and the script header gains
``import whenever_sqlalchemy``.

Note that this only covers *autogenerate rendering*. ``ZonedDateTime`` still has
no column type at all (see ``comparisons.sqlmodel_integration``); persist it as
an ``Instant`` + tz name and there is nothing extra for Alembic to render.
"""

from __future__ import annotations

from typing import Any

from whenever_sqlalchemy import DateType, InstantType, PlainDateTimeType, TimeType

#: The ``TypeDecorator`` subclasses shipped by ``whenever-sqlalchemy`` that
#: Alembic cannot render without help.
WHENEVER_SQLALCHEMY_TYPES = (InstantType, PlainDateTimeType, DateType, TimeType)


def render_whenever_item(type_: str, obj: Any, autogen_context: Any) -> str | bool:
    """Alembic ``render_item`` hook for whenever-sqlalchemy column types.

    Returns a fully-qualified, importable rendering for the whenever-sqlalchemy
    types and registers ``import whenever_sqlalchemy`` so the generated
    migration script can resolve it. For everything else it returns ``False``,
    which tells Alembic to fall back to its default rendering.
    """
    if type_ == "type" and isinstance(obj, WHENEVER_SQLALCHEMY_TYPES):
        autogen_context.imports.add("import whenever_sqlalchemy")
        return f"whenever_sqlalchemy.{obj.__class__.__name__}()"
    return False
