import asyncio
from datetime import date
from typing import Any
from unittest.mock import MagicMock, PropertyMock, patch

import pytest
from textual.widgets import DataTable, Input, Static

from edupsyadmin.api.client_view import ClientView
from edupsyadmin.api.types import ClientRecord
from edupsyadmin.tui.edit_client import EditClient
from edupsyadmin.tui.edupsyadmintui import EdupsyadminTui
from edupsyadmin.tui.fill_form_widget import FillForm

ROWS = [
    (1, "FirstSchool", "abc123", "xyz789", "10A", False, True, "lrst", 50, "key1.a"),
    (2, "FirstSchool", "def456", "uvw345", "9B", True, False, "iRst", 30, "key1.b"),
]
COLUMNS = [
    "client_id",
    "school",
    "first_name_encr",
    "last_name_encr",
    "class_name_encr",
    "notenschutz",
    "nachteilsausgleich",
    "lrst_diagnosis",
    "min_sessions",
    "keyword_taet_encr",
]

DATA = [dict(zip(COLUMNS, row, strict=True)) for row in ROWS]


@pytest.fixture
def mock_clients_manager() -> MagicMock:
    """Provides a mock ClientsManager."""
    manager = MagicMock()
    manager.get_clients_overview.return_value = DATA
    manager.get_decrypted_client.return_value = ClientRecord.model_validate(
        dict(zip(COLUMNS, ROWS[0], strict=False))
    )
    return manager


def test_edupsyadmintui_initial_layout(
    snap_compare: Any, mock_config: Any, mock_clients_manager: MagicMock
) -> None:
    """Test the initial layout of the main TUI."""
    app = EdupsyadminTui(manager=mock_clients_manager)

    async def run_before(pilot: Any) -> None:
        await pilot.pause()
        # Wait for the table to be populated
        table = pilot.app.query_one(DataTable)
        while table.loading:
            await pilot.pause(0.01)

    assert snap_compare(app, run_before=run_before, terminal_size=(100, 40))


@pytest.mark.asyncio
async def test_select_client_populates_edit_form(
    mock_config: Any, mock_clients_manager: MagicMock
) -> None:
    """Test that selecting a client in the overview populates the edit form."""
    client_to_select = ClientRecord.model_validate(
        dict(zip(COLUMNS, ROWS[1], strict=False))
    )
    mock_clients_manager.get_decrypted_client.return_value = client_to_select

    app = EdupsyadminTui(manager=mock_clients_manager)

    async with app.run_test() as pilot:
        await pilot.pause()
        table = pilot.app.query_one(DataTable)
        while table.loading:
            await pilot.pause(0.01)

        # Select the second row (index 1)
        table.action_cursor_down()
        await pilot.press("enter")
        await pilot.pause()

        # Wait for edit form to populate
        edit_client_widget = pilot.app.query_one(EditClient)
        while edit_client_widget.client_id != client_to_select.client_id:
            await pilot.pause(0.01)

        first_name_input = edit_client_widget.query_one(
            "#first_name_encr", expect_type=Input
        )
        assert first_name_input.value == client_to_select.first_name_encr
        header = edit_client_widget.query_one("#edit-client-header", expect_type=Static)
        assert str(header.content) == "Daten für client_id: 2"


@pytest.mark.asyncio
async def test_select_client_header_shows_age(
    mock_config: Any, mock_clients_manager: MagicMock
) -> None:
    """Selecting a client with a birthday shows current age in the header."""
    client_data: dict[str, Any] = dict(zip(COLUMNS, ROWS[1], strict=False))
    client_data["birthday_encr"] = date(2011, 3, 15)
    client_to_select = ClientRecord.model_validate(client_data)
    mock_clients_manager.get_decrypted_client.return_value = client_to_select

    app = EdupsyadminTui(manager=mock_clients_manager)

    with patch.object(
        ClientView,
        "today_date",
        new_callable=PropertyMock,
        return_value=date(2026, 12, 17),
    ):
        async with app.run_test() as pilot:
            await pilot.pause()
            table = pilot.app.query_one(DataTable)
            while table.loading:
                await pilot.pause(0.01)

            table.action_cursor_down()
            await pilot.press("enter")
            await pilot.pause()

            edit_client_widget = pilot.app.query_one(EditClient)
            while edit_client_widget.client_id != client_to_select.client_id:
                await pilot.pause(0.01)

            header = edit_client_widget.query_one(
                "#edit-client-header", expect_type=Static
            )
            assert str(header.content) == "Daten für client_id: 2 (Alter: 15 Jahre)"


@pytest.mark.asyncio
@patch("edupsyadmin.tui.edupsyadmintui.batch_fill_forms")
@patch("edupsyadmin.tui.edupsyadmintui.EdupsyadminTui.pop_screen")
async def test_fill_form_worker_uses_convenience_data(
    mock_pop_screen: MagicMock,
    mock_batch_fill_forms: MagicMock,
    mock_clients_manager: MagicMock,
    mock_config: Any,
) -> None:
    """Test that the TUI calls batch_fill_forms with correct IDs and paths."""
    # Arrange
    raw_client_data = {
        "first_name_encr": "Test",
        "last_name_encr": "User",
        "birthday_encr": "2010-05-12",
    }
    mock_clients_manager.get_decrypted_client.return_value = raw_client_data
    mock_batch_fill_forms.return_value = [
        {"client_id": 123, "success": True, "error": None},
    ]

    app = EdupsyadminTui(manager=mock_clients_manager)

    # Act
    client_id = 123
    form_paths = ["/fake/form.pdf"]
    async with app.run_test() as pilot:
        # Post the message that the FillForm widget would send to start the worker
        app.post_message(FillForm.StartFill([client_id], form_paths))
        await pilot.pause()  # Allow worker to start

        # Wait for the worker to finish (is_busy becomes False)

        for _ in range(50):  # Wait up to 5 seconds
            if not app.is_busy:
                break
            await asyncio.sleep(0.1)
            await pilot.pause()

    # Assert
    mock_batch_fill_forms.assert_called_once_with(
        mock_clients_manager,
        [client_id],
        form_paths,
        out_dir=None,
        password=None,
    )


@pytest.mark.asyncio
@patch("edupsyadmin.tui.edupsyadmintui.batch_fill_forms")
@patch("edupsyadmin.tui.edupsyadmintui.EdupsyadminTui.pop_screen")
async def test_fill_form_worker_passes_password(
    mock_pop_screen: MagicMock,
    mock_batch_fill_forms: MagicMock,
    mock_clients_manager: MagicMock,
    mock_config: Any,
) -> None:
    """Test that the TUI passes the password parameter through to batch_fill_forms."""
    # Arrange
    raw_client_data = {
        "first_name_encr": "Test",
        "last_name_encr": "User",
        "birthday_encr": "2010-05-12",
    }
    mock_clients_manager.get_decrypted_client.return_value = raw_client_data
    mock_batch_fill_forms.return_value = [
        {"client_id": 123, "success": True, "error": None},
    ]

    app = EdupsyadminTui(manager=mock_clients_manager)

    # Act
    client_id = 123
    form_paths = ["/fake/form.pdf"]
    test_password = "my_secret_password"
    async with app.run_test() as pilot:
        app.post_message(
            FillForm.StartFill([client_id], form_paths, password=test_password)
        )
        await pilot.pause()

        for _ in range(50):
            if not app.is_busy:
                break
            await asyncio.sleep(0.1)
            await pilot.pause()

    # Assert
    mock_batch_fill_forms.assert_called_once_with(
        mock_clients_manager,
        [client_id],
        form_paths,
        out_dir=None,
        password=test_password,
    )
