from alembic import context
import os

from sqlalchemy import engine_from_config, pool

from app.database import IS_NEON_POOLER, normalize_database_url
from app.models import Base


config = context.config
if (
    os.getenv("ENVIRONMENT", "development").strip().lower() == "production"
    and IS_NEON_POOLER
):
    raise RuntimeError(
        "Production migration requires the Neon direct endpoint; "
        "the '-pooler' hostname is not supported."
    )
if os.getenv("DATABASE_URL"):
    config.set_main_option(
        "sqlalchemy.url",
        normalize_database_url(os.environ["DATABASE_URL"]).replace("%", "%%"),
    )
target_metadata = Base.metadata


def run_migrations_offline():
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
