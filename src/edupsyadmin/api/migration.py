"""Database encryption migration utilities."""

import shutil
from collections.abc import Iterator
from importlib import resources
from pathlib import Path

import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from edupsyadmin.api.exceptions import MigrationError
from edupsyadmin.core.encrypt import encr
from edupsyadmin.core.logger import logger
from edupsyadmin.db.clients import Client


def create_db_backup(db_path: Path) -> None:
    """Create a backup of the database file."""
    if not db_path.exists():
        return

    backup_path = db_path.with_suffix(".db.bak")
    logger.info(f"Creating database backup at {backup_path}")
    shutil.copy2(db_path, backup_path)


def upgrade_db(database_url: str, salt_path: Path | None = None) -> None:
    """
    Upgrade the database to the latest version using Alembic.

    This function handles three scenarios:
    1. A new, empty database: Runs all migrations to create the schema.
    2. A legacy, pre-Alembic database: "Stamps" the database with the latest
       revision and then runs any new migrations.
    3. An already versioned-database: Runs any pending migrations.

    A backup is only created if a migration is actually required.
    """
    logger.info("Checking for database migrations...")
    pkg_path = resources.files("edupsyadmin")
    alembic_ini_path = pkg_path.joinpath("alembic.ini")

    if not alembic_ini_path.is_file():
        raise MigrationError(f"Alembic config not found at {alembic_ini_path}")

    try:
        alembic_script_location = pkg_path.joinpath("alembic")

        alembic_cfg = Config(str(alembic_ini_path))
        alembic_cfg.set_main_option("script_location", str(alembic_script_location))
        alembic_cfg.set_main_option("sqlalchemy.url", database_url)

        # Pass salt_path to alembic config so migrations can use it
        if salt_path:
            alembic_cfg.set_main_option("salt_path", str(salt_path))

        # Check if migration is needed before proceeding
        script = ScriptDirectory.from_config(alembic_cfg)
        head_revision = script.get_current_head()

        # Connect to the database to check its state
        engine = create_engine(database_url)
        with engine.connect() as connection:
            context = MigrationContext.configure(connection)
            current_revision = context.get_current_revision()

            inspector = inspect(connection)
            table_names = inspector.get_table_names()

            # Check if the db is legacy
            # (has tables but no alembic version OR empty version)
            is_legacy = "clients" in table_names and (
                "alembic_version" not in table_names
                or connection.scalar(
                    select(sa.func.count()).select_from(text("alembic_version")),
                )
                == 0
            )

            needs_migration = is_legacy or (current_revision != head_revision)

            if not needs_migration:
                logger.info("Database is up to date.")
                return

            # A migration is needed.
            # Create a backup if we are upgrading an existing database with data.
            if table_names:
                db_path = Path(database_url.removeprefix("sqlite:///"))
                create_db_backup(db_path)

            if is_legacy:
                logger.info(
                    "Legacy database detected. Stamping with the initial "
                    "Alembic revision (4087c43f0c7c).",
                )
                # Stamp with the initial v8 migration so that all subsequent
                # migrations are applied.
                command.stamp(alembic_cfg, "4087c43f0c7c")
                logger.info("Database stamped successfully.")

        # For all cases, run upgrade.
        command.upgrade(alembic_cfg, "head")
        logger.info("Database migration completed successfully.")

    except Exception as e:
        # Catching a broad exception because alembic can raise various errors
        logger.error(f"Database migration failed: {e}")
        raise MigrationError(f"Database migration failed: {e}") from e


def re_encrypt_all_data(db_session: Session, batch_size: int = 100) -> None:
    """
    Re-encrypt all data with the current primary key.

    Assumes the global `encr` has already been initialized with MultiFernet
    (primary first, then any older keys) by CLI setup. This preserves the
    rotate_key command behavior.
    """
    if not encr.is_initialized:
        raise MigrationError("Encryption is not initialized.")

    logger.info(
        "Starting data re-encryption to rotate all fields to the primary key...",
    )

    try:
        total_clients = db_session.query(Client).count()
        if total_clients == 0:
            logger.info("No clients in the database. Nothing to re-encrypt.")
            return

        logger.info(f"Found {total_clients} clients to process.")

        processed_count = 0
        encrypted_fields = _get_encrypted_field_names()

        for batch in _get_client_batches(db_session, batch_size):
            for client in batch:
                for field_name in encrypted_fields:
                    try:
                        current_value = getattr(client, field_name)  # decrypt
                        setattr(
                            client,
                            field_name,
                            current_value,
                        )  # re-encrypt with primary
                        # Ensure UPDATE even if plaintext unchanged
                        flag_modified(client, field_name)
                    except ValueError as e:
                        raise MigrationError(
                            "Validation failed during re-encryption for "
                            f"client_id={client.client_id}, field='{field_name}'. "
                            f"Details: {e}",
                        ) from e

            db_session.commit()
            processed_count += len(batch)
            logger.info(
                f"Progress: {processed_count}/{total_clients} clients processed.",
            )

        logger.info("Verifying re-encryption...")
        _verify_migration(db_session, total_clients)

        logger.info("Data re-encryption completed successfully.")

    except Exception as e:
        logger.error(f"Data re-encryption failed: {e}")
        db_session.rollback()
        raise MigrationError(f"Data re-encryption failed: {e}") from e


def _get_client_batches(db_session: Session, batch_size: int) -> Iterator[list[Client]]:
    offset = 0
    while True:
        stmt = select(Client).offset(offset).limit(batch_size)
        batch = list(db_session.scalars(stmt))
        if not batch:
            break
        yield batch
        offset += batch_size


def _get_encrypted_field_names() -> list[str]:
    return [
        "first_name_encr",
        "last_name_encr",
        "gender_encr",
        "birthday_encr",
        "street_encr",
        "city_encr",
        "parent_encr",
        "telephone1_encr",
        "telephone2_encr",
        "email_encr",
        "notes_encr",
        "entry_date_encr",
        "class_name_encr",
        "class_int_encr",
        "estimated_graduation_date_encr",
        "document_shredding_date_encr",
        "keyword_taet_encr",
        "lrst_diagnosis_encr",
        "lrst_last_test_date_encr",
        "lrst_last_test_by_encr",
        "nos_rs_ausn_faecher_encr",
        "nos_other_details_encr",
        "nta_other_details_encr",
        "nta_nos_notes_encr",
    ]


def _verify_migration(db_session: Session, expected_count: int) -> None:
    try:
        stmt = select(Client)
        clients = list(db_session.scalars(stmt))
    except Exception as e:
        raise MigrationError(f"Verification failed: {e}") from e

    if len(clients) != expected_count:
        raise MigrationError(
            f"Client count mismatch: expected {expected_count}, found {len(clients)}",
        )

    try:
        sample_size = min(10, len(clients))
        for client in clients[:sample_size]:
            _ = client.first_name_encr
            _ = client.last_name_encr
            _ = client.birthday_encr
            _ = client.nos_rs_ausn_faecher_encr
            _ = client.nta_nos_notes_encr

        logger.info(f"Verification successful: all {len(clients)} clients accessible")
    except Exception as e:
        raise MigrationError(f"Verification failed: {e}") from e
