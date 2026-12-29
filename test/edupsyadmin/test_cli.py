"""Test suite for the cli module.

The script can be executed on its own or incorporated into a larger test suite.
However the tests are run, be aware of which version of the module is actually
being tested. If the library is installed in site-packages, that version takes
precedence over the version in this project directory. Use a virtualenv test
environment or setuptools develop mode to test against the development version.

"""
# TODO: Switch from Namespace calls to real parser.parse_args calls

import argparse
import os
from pathlib import Path
from shlex import split
from subprocess import call
from sys import executable
from unittest.mock import patch

import pytest
from cryptography.fernet import Fernet

from edupsyadmin.api import managers
from edupsyadmin.api.managers import ClientNotFoundError
from edupsyadmin.api.migration import upgrade_db
from edupsyadmin.api.taetigkeitsbericht_from_db import taetigkeitsbericht
from edupsyadmin.cli import APP_UID, DEFAULT_DB_URL, _setup_encryption, main
from edupsyadmin.cli.commands import copy_client as copy_client_command
from edupsyadmin.cli.commands import (
    create_documentation as create_documentation_command,
)
from edupsyadmin.cli.commands import delete_client as delete_client_command
from edupsyadmin.cli.commands import edit_config as edit_config_command
from edupsyadmin.cli.commands import get_clients as get_clients_command
from edupsyadmin.cli.commands import new_client as new_client_command
from edupsyadmin.cli.commands import rotate_key as rotate_key_command
from edupsyadmin.cli.commands import set_client as set_client_command
from edupsyadmin.core.config import config
from edupsyadmin.core.encrypt import (
    encr,
    get_keys_from_keyring,
    get_salt_from_db,
    set_keys_in_keyring,
)
from edupsyadmin.core.logger import Logger

TEST_USERNAME = "test_user_do_not_use"
TEST_UID = "example.com"

testing_logger = Logger("clitest_logger")


@pytest.fixture(autouse=True)
def setup_encryption_globally():
    if not encr.is_initialized:
        dummy_key = Fernet.generate_key()
        encr.set_keys([dummy_key])
    yield
    # conftest.py resets encr


@pytest.fixture
def change_wd(tmp_path):
    original_directory = Path.cwd()
    os.chdir(tmp_path)
    yield
    os.chdir(original_directory)


@pytest.fixture(
    params=(
        "--help",
        "info",
        "info --help",
        "new-client --help",
        "set-client --help",
        "create-documentation --help",
        "get-clients --help",
        "flatten-pdfs --help",
        "taetigkeitsbericht --help",
        "delete-client --help",
        "check-shredding --help",
        "edit-config --help",
        "rotate-key --help",
    ),
)
def command(request):
    """Return the command to run."""
    return request.param


class TestBasicSanityCheck:
    def test_main(self, command):
        """Test the main() function."""
        try:
            status = main(split(command))
        except SystemExit as ex:
            status = ex.code
        assert status == 0

    def test_main_none(self):
        """Test the main() function with no arguments."""
        with pytest.raises(SystemExit) as exinfo:
            main([])  # displays a help message and exits gracefully
        assert exinfo.value.code == 1

    def test_script(self, command):
        """Test command line execution."""
        # Call with the --help option as a basic sanity check.
        # This creates a new Python interpreter instance that doesn't inherit mocks.
        cmdl = f"{executable} -m edupsyadmin.cli {command} --help"
        assert call(cmdl.split()) == 0


def test_defaults_are_used(mock_config):
    """Test that default values for app_uid and database_url are used."""

    with patch("edupsyadmin.cli.commands.info.execute") as mock_command_info:
        main(["-c", str(mock_config), "info"])

        mock_command_info.assert_called_once()
        call_args = mock_command_info.call_args.args[0]

        assert call_args.app_uid == APP_UID
        assert call_args.database_url == DEFAULT_DB_URL


def test_config_template(tmp_path_factory):
    tmp_dir = tmp_path_factory.mktemp("tmp", numbered=True)
    database_path = tmp_dir / "test.sqlite"
    database_url = f"sqlite:///{database_path}"
    config_path = str(tmp_dir / "mock_conf.yml")
    args = [
        "-w",
        "DEBUG",
        "-c",
        config_path,
        "--app-uid",
        "example.com",
        "--app-username",
        "test",
        "--database-url",
        database_url,
        "info",
    ]
    assert main(args) == 0
    assert Path(config_path).is_file(), (
        f"Config file was not initialized: {config_path}"
    )


def test_new_client(mock_config, mock_webuntis, tmp_path):
    database_path = tmp_path / "test.sqlite"
    database_url = f"sqlite:///{database_path}"

    upgrade_db(database_url)
    args = argparse.Namespace(
        database_url=database_url,
        csv=str(mock_webuntis),
        names=["MustermErika1"],
        school="FirstSchool",
        keep_file=False,
        import_config=None,
    )
    new_client_command.execute(args)

    client = managers.ClientsManager(database_url).get_decrypted_client(client_id=1)
    assert client.first_name_encr == "Erika"
    assert client.last_name_encr == "Mustermann"


def test_get_clients_all(capsys, mock_config, mock_webuntis, tmp_path, monkeypatch):
    monkeypatch.setenv("COLUMNS", "200")
    database_path = tmp_path / "test.sqlite"
    database_url = f"sqlite:///{database_path}"

    # Arrange
    upgrade_db(database_url)
    clients_manager = managers.ClientsManager(database_url)
    clients_manager.add_client(
        school="FirstSchool",
        gender_encr="f",
        class_name_encr="11TKKG",
        first_name_encr="Erika",
        last_name_encr="Mustermann",
        birthday_encr="2000-12-24",
    )

    # Act
    args = argparse.Namespace(
        database_url=database_url,
        nta_nos=False,
        schools=None,
        client_id=None,
        out=None,
        tui=False,
        columns=None,
        academic_years=None,
        all_academic_years=True,
        active=False,
    )
    get_clients_command.execute(args)

    # Assert
    stdout, _ = capsys.readouterr()
    assert "Mustermann" in stdout
    assert "Erika" in stdout


def test_get_clients_single(capsys, mock_config, mock_webuntis, tmp_path):
    database_path = tmp_path / "test.sqlite"
    database_url = f"sqlite:///{database_path}"

    # Arrange
    upgrade_db(database_url)
    clients_manager = managers.ClientsManager(database_url)
    clients_manager.add_client(
        school="FirstSchool",
        gender_encr="f",
        class_name_encr="11TKKG",
        first_name_encr="Erika",
        last_name_encr="Mustermann",
        birthday_encr="2000-12-24",
    )
    clients_manager.add_client(
        school="FirstSchool",
        gender_encr="m",
        class_name_encr="11TKKG",
        first_name_encr="Max",
        last_name_encr="Mustermann",
        birthday_encr="2000-01-01",
    )

    # Act
    args = argparse.Namespace(
        database_url=database_url,
        nta_nos=False,
        schools=None,
        client_id=1,
        out=None,
        tui=False,
        columns=None,
        academic_years=None,
        all_academic_years=True,
    )
    get_clients_command.execute(args)

    # Assert
    stdout, _ = capsys.readouterr()
    assert "Mustermann" in stdout
    assert "Erika" in stdout
    assert "Max" not in stdout


def test_set_client(capsys, mock_config, mock_webuntis, tmp_path):
    database_path = tmp_path / "test.sqlite"
    database_url = f"sqlite:///{database_path}"

    # Arrange
    upgrade_db(database_url)
    clients_manager = managers.ClientsManager(database_url)
    clients_manager.add_client(
        school="FirstSchool",
        gender_encr="f",
        class_name_encr="11TKKG",
        first_name_encr="Erika",
        last_name_encr="Mustermann",
        birthday_encr="2000-12-24",
    )

    # Act
    args = argparse.Namespace(
        database_url=database_url,
        client_ids=[1],
        key_value_pairs=["street_encr=Veränderte Straße 5", "class_name_encr=10ab"],
    )
    set_client_command.execute(args)

    # Assert
    client = clients_manager.get_decrypted_client(client_id=1)
    assert client.street_encr == "Veränderte Straße 5"
    assert client.class_name_encr == "10ab"


# TODO: test inject_data
def test_create_documentation(
    tmp_path,
    mock_webuntis,
    mock_config,
    pdf_forms,
    change_wd,
):
    testing_logger.start(level="DEBUG")
    testing_logger.debug(f"config path: {mock_config}")

    database_path = tmp_path / "test.sqlite"
    database_url = f"sqlite:///{database_path}"

    # Arrange
    upgrade_db(database_url)
    client_id = managers.ClientsManager(database_url).add_client(
        school="FirstSchool",
        gender_encr="f",
        class_name_encr="11TKKG",
        first_name_encr="Erika",
        last_name_encr="Mustermann",
        birthday_encr="2000-12-24",
    )

    # Act
    args = argparse.Namespace(
        database_url=database_url,
        client_ids=[client_id],
        form_set="lrst",
        form_paths=None,
        inject_data=None,
        out_dir=None,
        tui=False,
        no_encryption=True,
        password=None,
    )
    create_documentation_command.execute(args)

    # Assert
    output_pdf_path = Path(f"{client_id}_merged.pdf")
    assert output_pdf_path.exists(), (
        f"Output file {output_pdf_path} was not created in {Path.cwd()}"
    )


def test_create_documentation_respects_config_output_directory(
    tmp_path,
    mock_webuntis,
    mock_config,
    pdf_forms,
):
    out_dir = tmp_path / "custom_output"
    out_dir.mkdir()
    config.core.output_directory = out_dir

    database_path = tmp_path / "test.sqlite"
    database_url = f"sqlite:///{database_path}"

    # Arrange
    upgrade_db(database_url)
    client_id = managers.ClientsManager(database_url).add_client(
        school="FirstSchool",
        gender_encr="f",
        class_name_encr="11TKKG",
        first_name_encr="Erika",
        last_name_encr="Mustermann",
        birthday_encr="2000-12-24",
    )

    # Act
    args = argparse.Namespace(
        database_url=database_url,
        client_ids=[client_id],
        form_set="lrst",
        form_paths=None,
        inject_data=None,
        out_dir=None,
        tui=False,
        no_encryption=True,
        password=None,
    )
    create_documentation_command.execute(args)

    # Assert
    output_pdf_path = out_dir / f"{client_id}_merged.pdf"
    assert output_pdf_path.exists(), (
        f"Output file {output_pdf_path} was not created in {out_dir}"
    )


def test_create_documentation_out_dir_cli_override(
    tmp_path,
    mock_webuntis,
    mock_config,
    pdf_forms,
):
    config_dir = tmp_path / "config_output"
    config_dir.mkdir()
    config.core.output_directory = config_dir

    cli_dir = tmp_path / "cli_output"
    cli_dir.mkdir()

    database_path = tmp_path / "test.sqlite"
    database_url = f"sqlite:///{database_path}"

    # Arrange
    upgrade_db(database_url)
    client_id = managers.ClientsManager(database_url).add_client(
        school="FirstSchool",
        gender_encr="f",
        class_name_encr="11TKKG",
        first_name_encr="Erika",
        last_name_encr="Mustermann",
        birthday_encr="2000-12-24",
    )

    # Act
    args = argparse.Namespace(
        database_url=database_url,
        client_ids=[client_id],
        form_set="lrst",
        form_paths=None,
        inject_data=None,
        out_dir=cli_dir,
        tui=False,
        no_encryption=True,
        password=None,
    )
    create_documentation_command.execute(args)

    # Assert
    output_pdf_path = cli_dir / f"{client_id}_merged.pdf"
    assert output_pdf_path.exists(), (
        f"Output file {output_pdf_path} was not created in {cli_dir}"
    )
    assert not (config_dir / f"{client_id}_merged.pdf").exists()


def test_delete_client(mock_config, tmp_path):
    database_path = tmp_path / "test.sqlite"
    database_url = f"sqlite:///{database_path}"

    # Arrange
    upgrade_db(database_url)
    clients_manager = managers.ClientsManager(
        database_url,
    )
    client_id = clients_manager.add_client(
        school="FirstSchool",
        gender_encr="f",
        class_name_encr="11TKKG",
        first_name_encr="Erika",
        last_name_encr="Mustermann",
        birthday_encr="2000-12-24",
    )

    # Act
    args = argparse.Namespace(database_url=database_url, client_id=client_id)
    delete_client_command.execute(args)

    # Assert
    with pytest.raises(ClientNotFoundError):
        clients_manager.get_decrypted_client(client_id=client_id)


def test_edit_config_command(mock_config):
    """Test that the edit_config command starts the TUI."""
    with patch("edupsyadmin.cli.commands.edit_config.ConfigEditorApp") as mock_app_cls:
        # Prevent the app from actually running
        mock_app_instance = mock_app_cls.return_value
        mock_app_instance.run.return_value = None

        # Call the command function
        args = argparse.Namespace(
            config_path=mock_config,
            app_uid=TEST_UID,
            app_username=TEST_USERNAME,
            database_url="sqlite:///test.db",
        )
        edit_config_command.execute(args)

        # Assert that the app was initialized with the correct config path
        mock_app_cls.assert_called_once_with(
            mock_config,
            TEST_UID,
            TEST_USERNAME,
            database_url="sqlite:///test.db",
        )

        # Assert that the app was run
        mock_app_instance.run.assert_called_once()


# TODO: Do the same for `get-clients --tui` and `edit-client --tui`
def test_create_documentation_tui(mock_config, tmp_path):
    """Test that `create-documentation --tui` starts the FillFormApp."""
    database_path = tmp_path / "test_tui.sqlite"
    database_url = f"sqlite:///{database_path}"

    # Arrange: Set a key in the keyring so _setup_encryption passes
    config.load(mock_config)
    username = config.core.app_username
    key = Fernet.generate_key()
    set_keys_in_keyring(APP_UID, username, [key])

    with patch(
        "edupsyadmin.cli.commands.create_documentation.FillFormApp",
    ) as mock_app_cls:
        # Prevent the app from actually running
        mock_app_instance = mock_app_cls.return_value
        mock_app_instance.run.return_value = None

        # Call the main function with the mock config and the TUI flag
        main(
            [
                "-c",
                str(mock_config),
                "--database-url",
                database_url,
                "create-documentation",
                "1",
                "--tui",
            ],
        )

        # Assert that the app was initialized
        mock_app_cls.assert_called_once()
        # Assert that a clients_manager was passed to the app's constructor
        assert "clients_manager" in mock_app_cls.call_args.kwargs

        # Assert that the app was run
        mock_app_instance.run.assert_called_once()


def test_setup_encryption_missing_keys_includes_upgrade_hint():
    with pytest.raises(RuntimeError, match=r"edupsyadmin==10\.5\.0"):
        _setup_encryption("missing_uid", "missing_user")


class TestRotateKey:
    def test_rotate_key_success(self, mock_config, tmp_path):
        """Test that rotate-key command successfully re-encrypts the database."""
        database_path = tmp_path / "test_rotate.sqlite"
        database_url = f"sqlite:///{database_path}"

        # 1. Setup: Load config and set an old key in keyring
        config.load(mock_config)
        username = config.core.app_username
        old_key = Fernet.generate_key()
        set_keys_in_keyring(APP_UID, username, [old_key])

        # Initialize global encr with the old key to add data
        encr.set_keys([old_key])

        # 2. Add some encrypted data
        upgrade_db(database_url)
        client_id = managers.ClientsManager(database_url).add_client(
            school="FirstSchool",
            gender_encr="f",
            class_name_encr="11TKKG",
            first_name_encr="RotateMe",
            last_name_encr="Now",
            birthday_encr="2000-01-01",
        )

        # 3. Simulate key rotation in keyring (as if user changed password)
        new_key = Fernet.generate_key()
        # In reality, the CLI would load [new_key, old_key] into encr
        rotated_keys = [new_key, old_key]
        set_keys_in_keyring(APP_UID, username, rotated_keys)
        encr.set_keys(rotated_keys)

        # 4. Run the rotate-key command
        # Mock input for confirmation ("yes") and cleanup ("yes")
        with patch("builtins.input", side_effect=["yes", "yes"]):
            args = argparse.Namespace(
                database_url=database_url,
                app_uid=APP_UID,
                app_username=username,
            )
            rotate_key_command.execute(args)

        # 5. Verify: Data should be decryptable with ONLY the new key now
        encr.set_keys([new_key])
        # Need a new manager to ensure we aren't using any cached state
        client = managers.ClientsManager(database_url).get_decrypted_client(client_id)
        assert client.first_name_encr == "RotateMe"

        # Check keyring: should ONLY have the new key now
        # (if cleanup worked as expected)
        keys_in_keyring = get_keys_from_keyring(APP_UID, username)
        # IF IT CURRENTLY FAILS, it means it's not cleaning up versioned keys
        assert keys_in_keyring == [new_key]

    def test_rotate_key_cancelled(self, mock_config, tmp_path):
        """Test that rotate-key command does nothing if cancelled."""
        database_path = tmp_path / "test_cancelled.sqlite"
        database_url = f"sqlite:///{database_path}"

        with (
            patch("builtins.input", return_value="no"),
            patch(
                "edupsyadmin.api.migration.re_encrypt_all_data",
            ) as mock_re_encrypt,
        ):
            args = argparse.Namespace(
                database_url=database_url,
                app_uid=APP_UID,
                app_username="test_user",
            )
            rotate_key_command.execute(args)
            mock_re_encrypt.assert_not_called()


def test_copy_client_command(mock_config, tmp_path):
    """Test that copy-client copies a client to the target academic year."""
    database_path = tmp_path / "test_copy.sqlite"
    database_url = f"sqlite:///{database_path}"

    upgrade_db(database_url)
    clients_manager = managers.ClientsManager(database_url)
    orig_id = clients_manager.add_client(
        school="FirstSchool",
        gender_encr="f",
        class_name_encr="10A",
        first_name_encr="Erika",
        last_name_encr="Mustermann",
        birthday_encr="2000-12-24",
        record_academic_year="2025/26",
        min_sessions=120,
        n_sessions=3,
    )

    args = argparse.Namespace(
        database_url=database_url,
        client_id=orig_id,
        to_academic_year="2026/27",
        keep_sessions=False,
    )
    copy_client_command.execute(args)

    # Exactly two clients should exist
    assert clients_manager.get_total_count() == 2  # noqa: PLR2004

    # The new client should be in the target year and have reset sessions
    overview = clients_manager.get_clients_overview(academic_years=["2026/27"])
    assert len(overview) == 1
    new_id = overview[0]["client_id"]
    assert new_id != orig_id
    copied = clients_manager.get_decrypted_client(new_id)
    assert copied.record_academic_year == "2026/27"
    assert copied.min_sessions == 0
    assert copied.n_sessions == 0
    assert copied.first_name_encr == "Erika"


def test_copy_client_command_keep_sessions(mock_config, tmp_path):
    """Test copy-client with --keep-sessions preserves session counts."""
    database_path = tmp_path / "test_copy_keep.sqlite"
    database_url = f"sqlite:///{database_path}"

    upgrade_db(database_url)
    clients_manager = managers.ClientsManager(database_url)
    orig_id = clients_manager.add_client(
        school="FirstSchool",
        gender_encr="m",
        class_name_encr="9B",
        first_name_encr="Max",
        last_name_encr="Mustermann",
        birthday_encr="2001-06-01",
        record_academic_year="2025/26",
        min_sessions=90,
        n_sessions=5,
    )

    args = argparse.Namespace(
        database_url=database_url,
        client_id=orig_id,
        to_academic_year="2026/27",
        keep_sessions=True,
    )
    copy_client_command.execute(args)

    overview = clients_manager.get_clients_overview(academic_years=["2026/27"])
    assert len(overview) == 1
    copied = clients_manager.get_decrypted_client(overview[0]["client_id"])
    assert copied.min_sessions == 90  # noqa: PLR2004
    assert copied.n_sessions == 5  # noqa: PLR2004


def test_get_clients_academic_years_filter(capsys, mock_config, tmp_path, monkeypatch):
    """Test get-clients filters by academic year when --academic-years is given."""
    monkeypatch.setenv("COLUMNS", "200")
    database_path = tmp_path / "test_ay.sqlite"
    database_url = f"sqlite:///{database_path}"

    upgrade_db(database_url)
    clients_manager = managers.ClientsManager(database_url)
    clients_manager.add_client(
        school="FirstSchool",
        gender_encr="f",
        class_name_encr="10A",
        first_name_encr="InYear",
        last_name_encr="2025",
        birthday_encr="2000-01-01",
        record_academic_year="2025/26",
    )
    clients_manager.add_client(
        school="FirstSchool",
        gender_encr="m",
        class_name_encr="10B",
        first_name_encr="InYear",
        last_name_encr="2026",
        birthday_encr="2000-01-01",
        record_academic_year="2026/27",
    )

    args = argparse.Namespace(
        database_url=database_url,
        nta_nos=False,
        schools=None,
        client_id=None,
        out=None,
        tui=False,
        columns=None,
        academic_years=["2025/26"],
        all_academic_years=False,
        active=False,
    )
    get_clients_command.execute(args)

    stdout, _ = capsys.readouterr()
    assert "2025" in stdout
    assert "2026" not in stdout


def test_get_clients_all_academic_years(capsys, mock_config, tmp_path, monkeypatch):
    """Test get-clients --all-academic-years shows all records."""
    monkeypatch.setenv("COLUMNS", "200")
    database_path = tmp_path / "test_all_ay.sqlite"
    database_url = f"sqlite:///{database_path}"

    upgrade_db(database_url)
    clients_manager = managers.ClientsManager(database_url)
    clients_manager.add_client(
        school="FirstSchool",
        gender_encr="f",
        class_name_encr="10A",
        first_name_encr="Alpha",
        last_name_encr="Smith",
        birthday_encr="2000-01-01",
        record_academic_year="2024/25",
    )
    clients_manager.add_client(
        school="FirstSchool",
        gender_encr="m",
        class_name_encr="10B",
        first_name_encr="Beta",
        last_name_encr="Jones",
        birthday_encr="2000-01-01",
        record_academic_year="2025/26",
    )

    args = argparse.Namespace(
        database_url=database_url,
        nta_nos=False,
        schools=None,
        client_id=None,
        out=None,
        tui=False,
        columns=None,
        academic_years=None,
        all_academic_years=True,
        active=False,
    )
    get_clients_command.execute(args)

    stdout, _ = capsys.readouterr()
    assert "Smith" in stdout
    assert "Jones" in stdout


@patch("edupsyadmin.api.taetigkeitsbericht_from_db.ClientsManager")
@patch("edupsyadmin.api.taetigkeitsbericht_from_db.create_taetigkeitsbericht_report")
def test_taetigkeitsbericht_academic_year_arg(
    mock_create_report,
    mock_clients_manager_cls,
    mock_config,
    tmp_path,
):
    """Test that the taetigkeitsbericht function passes academic_year as a filter."""

    mock_manager = mock_clients_manager_cls.return_value
    mock_manager.get_clients_overview.return_value = [
        {
            "school": "FirstSchool",
            "keyword_taet_encr": "cat1",
            "min_sessions": 180,
            "n_sessions": 2,
        },
    ]

    taetigkeitsbericht(
        database_url="sqlite:///fake.db",
        wstd_psy=5,
        out_basename=tmp_path / "TaetOut",
        wstd_total=23,
        name="Test",
        academic_year="2025/26",
    )

    call_kwargs = mock_manager.get_clients_overview.call_args
    assert call_kwargs is not None
    # academic_years should be ["2025/26"] (wrapped from the single string)
    assert call_kwargs.kwargs.get("academic_years") == ["2025/26"]


def test_setup_demo_does_not_touch_real_config(tmp_path, monkeypatch):
    """Test that setup-demo does not read, create, or modify real config/DB/salt."""
    real_dir = tmp_path / "real"
    real_dir.mkdir()
    real_config = real_dir / "config.yml"
    # Current versions store the salt in the DB, but the metadata migration
    # still falls back to DEFAULT_SALT_PATH if no salt_path is passed to
    # upgrade_db(). Create a legacy salt.txt here to verify setup-demo ignores it.
    real_salt = real_dir / "salt.txt"
    real_salt_bytes = b"0123456789abcdef"
    real_salt.write_bytes(real_salt_bytes)
    real_db = real_dir / "edupsyadmin.db"
    real_db_url = f"sqlite:///{real_db}"

    monkeypatch.setattr("edupsyadmin.cli.DEFAULT_CONFIG_PATH", real_config)
    monkeypatch.setattr("edupsyadmin.cli.DEFAULT_SALT_PATH", real_salt)
    monkeypatch.setattr("edupsyadmin.cli.DEFAULT_DB_URL", real_db_url)
    monkeypatch.setattr("edupsyadmin.core.paths.DEFAULT_SALT_PATH", real_salt)

    demo_dir = tmp_path / "demo"
    demo_dir.mkdir()
    monkeypatch.chdir(demo_dir)

    # 1. Real config and real DB do not exist yet
    assert main(["setup-demo"]) == 0
    assert not real_config.exists()
    assert not real_db.exists()
    assert (demo_dir / "demo-config.yml").is_file()
    assert (demo_dir / "demo.db").is_file()
    assert get_salt_from_db("sqlite:///demo.db") != real_salt_bytes

    clients = managers.ClientsManager("sqlite:///demo.db").get_clients_overview()
    assert len(clients) == 3  # noqa: PLR2004

    # 2. Existing real config (even invalid/incomplete) is neither read nor modified
    original_content = "# untouched real config\n"
    real_config.write_text(original_content, encoding="utf-8")
    assert main(["setup-demo"]) == 0
    assert real_config.read_text(encoding="utf-8") == original_content
    assert not real_db.exists()


# Make the script executable.
if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__]))
