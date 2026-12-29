import argparse
import importlib
import importlib.resources
import logging
import shutil
from argparse import ArgumentParser, RawDescriptionHelpFormatter
from pathlib import Path
from typing import Any

from edupsyadmin.__version__ import __version__
from edupsyadmin.api.exceptions import ClientNotFoundError, MigrationError
from edupsyadmin.api.migration_fs import migrate_to_stable_paths
from edupsyadmin.core.config import config
from edupsyadmin.core.logger import logger
from edupsyadmin.core.paths import (
    APP_UID,
    DEFAULT_CONFIG_PATH,
    DEFAULT_DB_URL,
    DEFAULT_SALT_PATH,
)
from edupsyadmin.utils.path_utils import normalize_path
lazy from edupsyadmin.api.migration import upgrade_db
lazy from edupsyadmin.core.encrypt import encr, get_keys_from_keyring

__all__ = ("main",)


def _setup_encryption(app_uid: str, app_username: str) -> None:
    """Initialize the global encryption instance with keys from the keyring."""
    logger.debug(
        f"Loading encryption keys for uid='{app_uid}', username='{app_username}'",
    )

    # Get keys from keyring
    keys = get_keys_from_keyring(app_uid, app_username)

    if not keys:
        raise RuntimeError(
            "No encryption keys found in keyring for "
            f"uid='{app_uid}', username='{app_username}'. "
            "Please set a password in the configuration editor first "
            "(edupsyadmin edit-config). If you are upgrading from an older "
            "version (< 8.0.0) without having rotated or reset your password, "
            "install edupsyadmin==10.5.0 and run 'edupsyadmin rotate-key' or "
            "re-save your password in 'edupsyadmin edit-config' first.",
        )

    try:
        # Set the keys on the global encryption instance
        encr.set_keys(keys)
        logger.debug("Encryption initialized successfully")
    except ValueError as e:
        raise RuntimeError(
            "Invalid encryption key found in keyring. One or more keys may be invalid. "
            f"Please reset your password using 'edupsyadmin edit-config'. "
            f"Details: {e}",
        ) from e


def _setup_subparsers(subparsers: argparse._SubParsersAction) -> None:
    """Dynamically discover and set up command subparsers."""
    commands_path = Path(__file__).parent / "commands"
    for file in sorted(commands_path.glob("*.py")):
        if file.name.startswith("_"):
            continue

        module_name = f"edupsyadmin.cli.commands.{file.stem}"
        command_module = importlib.import_module(module_name)

        if not hasattr(command_module, "add_arguments"):
            continue

        command_name = file.stem.replace("_", "-")

        description: str | None = getattr(command_module, "COMMAND_DESCRIPTION", None)
        help_text: str | None = getattr(command_module, "COMMAND_HELP", None)
        epilog: str | None = getattr(command_module, "COMMAND_EPILOG", None)

        parser_kwargs: dict[str, Any] = {
            "formatter_class": RawDescriptionHelpFormatter,
        }

        if description is not None:
            parser_kwargs["description"] = description
        if help_text is not None:
            parser_kwargs["help"] = help_text
        if epilog is not None:
            parser_kwargs["epilog"] = epilog

        parser = subparsers.add_parser(command_name, **parser_kwargs)
        command_module.add_arguments(parser)


def _args(argv: list[str] | None) -> argparse.Namespace:
    """Parse command line arguments.

    :param argv: argument list to parse
    """
    parser = ArgumentParser(formatter_class=RawDescriptionHelpFormatter)
    parser.add_argument(
        "-c",
        "--config-path",
        type=Path,
        default=None,
        help=argparse.SUPPRESS,
    )
    parser.add_argument("--salt-path", type=Path, default=None, help=argparse.SUPPRESS)
    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version=f"edupsyadmin {__version__}",
        help="print version and exit",
    )
    # default must be None, otherwise the value from the config for logging
    # level will be overwritten
    parser.add_argument(
        "-w",
        "--warn",
        default=None,
        help="logger warning level [WARN]",
    )

    # Global arguments
    parser.add_argument("--app-username", default=None, help=argparse.SUPPRESS)
    parser.add_argument("--app-uid", default=None, help=argparse.SUPPRESS)
    parser.add_argument(
        "--database-url",
        default=DEFAULT_DB_URL,
        help=argparse.SUPPRESS,
    )

    parser.set_defaults(command=None)
    subparsers = parser.add_subparsers(title="subcommands", dest="command_name")
    _setup_subparsers(subparsers)

    args = parser.parse_args(argv)

    if args.command is None:  # Correctly defaulted to None if no subcommand selected
        # No subcommand was specified, or a global flag like --help was used
        # without a subcommand.
        parser.print_help()
        raise SystemExit(1)

    # don't specify this as an argument default or else it will always be
    # included in the list.
    if not args.config_path:
        args.config_path = DEFAULT_CONFIG_PATH
    else:
        args.config_path = normalize_path(args.config_path)
    if not args.salt_path:
        args.salt_path = DEFAULT_SALT_PATH
    else:
        args.salt_path = normalize_path(args.salt_path)

    return args


def _handle_config_and_logging(args: argparse.Namespace) -> None:
    """Handle initial logging setup and config file loading."""
    logger.start(args.warn or "DEBUG")

    # config
    # if the config file doesn't exist, copy a sample config
    if not args.config_path.exists():
        template_path = str(
            importlib.resources.files("edupsyadmin.data") / "sampleconfig.yml",
        )
        shutil.copy(template_path, args.config_path)
        logger.info(
            "Could not find the specified config file. "
            f"Created a sample config at {args.config_path}. "
            "Fill it with your values.",
        )
    config.load(args.config_path)
    config.core.config = args.config_path
    if args.warn:
        config.core.logging = args.warn

    # restart logging based on config
    logger.stop()  # clear handlers to prevent duplicate records
    logger.start(config.core.logging)


def _determine_app_username(args: argparse.Namespace) -> int:
    """Determine the app_username, possibly from config or defaulting."""
    if not args.app_username:
        logger.debug("Trying to get app_username from config.")
        try:
            args.app_username = config.core.app_username
            logger.debug(f"Using app_username from config: '{args.app_username}'")
        except KeyError, AttributeError:
            # For edit-config, username might not be set yet.
            if args.command_name == "edit-config":
                args.app_username = "default"
                logger.debug("Defaulting app_username to 'default' for edit-config.")
            else:
                logger.error(
                    "app_username not found. Either pass it via the command line "
                    "or set it in the config.yml (e.g., by running "
                    "'edupsyadmin edit-config').",
                )
                return 1
    else:
        logger.debug(f"Using username passed as cli argument: '{args.app_username}'")
    return 0


def _determine_app_uid(args: argparse.Namespace) -> None:
    """Determine the app_uid, possibly from config or defaulting."""
    if not args.app_uid:
        logger.debug("Trying to get app_uid from config.")
        try:
            args.app_uid = config.core.app_uid
            logger.debug(f"Using app_uid from config: '{args.app_uid}'")
        except KeyError, AttributeError:
            args.app_uid = APP_UID  # Fallback to hardcoded default
            logger.debug(
                f"app_uid not found in config, using default: '{args.app_uid}'",
            )
    else:  # Passed on CLI
        logger.debug(f"Using app_uid passed as cli argument: '{args.app_uid}'")


def _run_db_migrations(args: argparse.Namespace) -> int:
    """Run database migrations if the command requires database access."""
    no_db_commands = ["info", "flatten-pdfs"]
    if args.command_name not in no_db_commands:
        try:
            upgrade_db(args.database_url, salt_path=args.salt_path)
        except MigrationError as err:
            logger.critical(err)
            return 1
    return 0


def _setup_app_encryption(args: argparse.Namespace) -> None:
    """Set up encryption for commands that require it."""
    no_encryption_commands = ["info", "edit-config", "setup-demo", "flatten-pdfs"]
    if args.command_name not in no_encryption_commands:
        _setup_encryption(args.app_uid, args.app_username)


def main(argv: list[str] | None = None) -> int:
    """Execute the application CLI.

    :param argv: argument list to parse (sys.argv by default)
    :return: exit status
    """
    args = _args(argv)

    if args.command_name == "setup-demo":
        # setup-demo creates its own demo config and database, so skip normal
        # config, migration, username/uid, encryption, and DB bootstrap steps.
        logger.stop()
        logger.start(args.warn or "INFO")
    else:
        # Migrate versioned paths to stable paths if necessary
        if args.database_url.startswith("sqlite:///"):
            db_path = normalize_path(args.database_url.removeprefix("sqlite:///"))
        else:
            db_path = Path(args.database_url)

        migrate_to_stable_paths(
            config_file=args.config_path,
            salt_file=args.salt_path,
            db_file=db_path,
        )

        _handle_config_and_logging(args)

        if (result := _determine_app_username(args)) != 0:
            return result

        _determine_app_uid(args)

        _setup_app_encryption(args)

        if (result := _run_db_migrations(args)) != 0:
            return result

    command = args.command
    logger.debug(f"Executing command: {args.command_name}")

    # Scrub sensitive arguments from logs
    sensitive_keys = {
        "names",
        "name",
        "csv",
        "key_value_pairs",
        "inject_data",
        "form_paths",
        "out",
    }
    safe_args = {
        k: (v if k not in sensitive_keys else "[SCRUBBED]")
        for k, v in vars(args).items()
        if k != "command"
    }
    logger.debug(f"Commandline arguments: {safe_args}")

    try:
        command(args)
    except (
        RuntimeError,
        ClientNotFoundError,
        ValueError,
        KeyError,
        MigrationError,
    ) as err:
        logger.critical(
            "%s: %s",
            type(err).__name__,
            err,
            exc_info=logger.isEnabledFor(logging.DEBUG),
        )
        return 1
    logger.debug("successful completion")
    return 0
