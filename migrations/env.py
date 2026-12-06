"""Подключение Alembic к учебной базе из DATABASE_URL."""

from alembic import context

from db import engine

with engine.connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
