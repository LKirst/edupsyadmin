from datetime import date
from typing import Any
from unittest.mock import MagicMock, PropertyMock, patch

# NOTE: Running these TUI tests interferes with `caplog` in subsequent tests.
# Textual (or the app initialization) appears to redirect or capture logging
# in a way that prevents `caplog` from seeing logs emitted by the `edupsyadmin`
# logger in later tests within the same test session.
# If you see failing `caplog` assertions, try running the failing test in isolation.
import pytest
from textual.widgets import Checkbox, Input, Static

from edupsyadmin.api.client_view import ClientView
from edupsyadmin.api.types import ClientRecord
from edupsyadmin.tui.edit_client import EditClient, _get_empty_client_dict
from edupsyadmin.tui.edit_client_app import EditClientApp
from edupsyadmin.tui.suggesters import CategorySuggester
from edupsyadmin.utils.taetigkeitsbericht_check_key import get_taet_categories

TERMINAL_SIZE = (70, 140)


@pytest.fixture
def mock_clients_manager(client_dict_set_by_user, mock_config):
    """A mock clients manager that uses mock_config to ensure config is loaded."""
    manager = MagicMock()
    client_data = client_dict_set_by_user.copy()

    # We must manually sanitize date fields here because this mock bypasses the
    # SQLAlchemy 'Client' model (which uses 'to_date_or_none' to convert "" to None)
    # and goes straight to Pydantic validation. Pydantic is stricter and won't
    # accept "" for a date field.
    date_fields = [
        "birthday_encr",
        "entry_date_encr",
        "lrst_last_test_date_encr",
        "estimated_graduation_date_encr",
        "document_shredding_date_encr",
    ]
    for field in date_fields:
        if field in client_data and isinstance(client_data[field], str):
            if not client_data[field].strip():
                client_data[field] = None
            else:
                try:
                    client_data[field] = date.fromisoformat(client_data[field])
                except ValueError, TypeError:
                    client_data[field] = None

    manager.get_decrypted_client.return_value = ClientRecord.model_validate(client_data)
    return manager


def test_initial_layout_existing_client(
    snap_compare, mock_clients_manager, client_dict_set_by_user, mock_config
):
    """Test the initial layout of the edit client screen for an existing client."""
    client_id = client_dict_set_by_user.get("client_id") or 42
    app = EditClientApp(clients_manager=mock_clients_manager, client_id=client_id)

    async def run_before(pilot):
        await pilot.pause()
        while not pilot.app.query(Input):
            await pilot.pause(0.01)

    with patch.object(
        ClientView,
        "today_date",
        new_callable=PropertyMock,
        return_value=date(2026, 12, 17),
    ):
        assert snap_compare(app, run_before=run_before, terminal_size=TERMINAL_SIZE)


def test_initial_layout_new_client(snap_compare, mock_config):
    """Test the initial layout of the edit client screen for a new client."""
    local_mock_manager = MagicMock()
    local_mock_manager.get_decrypted_client.return_value = None
    app = EditClientApp(clients_manager=local_mock_manager, client_id=None)

    async def run_before(pilot):
        await pilot.pause()
        while not pilot.app.query(Input):
            await pilot.pause(0.01)

    assert snap_compare(app, run_before=run_before, terminal_size=TERMINAL_SIZE)


@pytest.mark.asyncio
async def test_type_text(mock_config):
    local_mock_manager = MagicMock()
    local_mock_manager.get_decrypted_client.return_value = None
    app = EditClientApp(clients_manager=local_mock_manager, client_id=None)

    async with app.run_test(size=TERMINAL_SIZE) as pilot:
        await pilot.pause()
        wid = "#first_name_encr"
        input_widget = pilot.app.query_one(wid, Input)
        input_widget.focus()
        await pilot.press(*"TestName")
        assert input_widget.value == "TestName"


@pytest.mark.asyncio
async def test_type_date(mock_config):
    local_mock_manager = MagicMock()
    local_mock_manager.get_decrypted_client.return_value = None
    app = EditClientApp(clients_manager=local_mock_manager, client_id=None)

    async with app.run_test(size=TERMINAL_SIZE) as pilot:
        await pilot.pause()
        wid = "#entry_date_encr"
        input_widget = pilot.app.query_one(wid, Input)
        input_widget.focus()
        await pilot.press(*"2025-01-01")
        assert input_widget.value == "2025-01-01"


@pytest.mark.asyncio
async def test_set_bool(mock_config):
    local_mock_manager = MagicMock()
    local_mock_manager.get_decrypted_client.return_value = None
    app = EditClientApp(clients_manager=local_mock_manager, client_id=None)

    async with app.run_test(size=TERMINAL_SIZE) as pilot:
        await pilot.pause()
        wid = "#nos_rs"
        bool_widget = pilot.app.query_one(wid, Checkbox)
        assert bool_widget.value is False
        await pilot.click(wid)
        assert bool_widget.value is True


def _update_widget_value(edit_client: EditClient, key: str, value: Any) -> type | None:
    """Helper to update a widget value and return its type."""
    if key in edit_client.checkboxes:
        widget = edit_client.checkboxes[key]
        widget.value = value == "1"
        return type(widget)
    if key in edit_client.inputs:
        widget = edit_client.inputs[key]
        widget.value = str(value)
        return type(widget)
    if key in edit_client.dates:
        widget = edit_client.dates[key]
        widget.value = str(value)
        return type(widget)
    return None


def _get_expected_save_data(
    typed_values: dict, widget_types: dict, defaults: Any
) -> dict:
    """Extract data that differs from defaults for comparison."""
    expected_data = {}
    for k, v in typed_values.items():
        if not v:
            continue
        val_to_check = v == "1" if widget_types.get(k) is Checkbox else v
        if val_to_check != getattr(defaults, k):
            expected_data[k] = val_to_check
    return expected_data


@pytest.mark.asyncio
async def test_save_new_client_triggers_add(client_dict_all_str, mock_config):
    """Test that saving a new client triggers the `add_client` method on the manager."""
    mock_manager = MagicMock()
    mock_manager.get_decrypted_client.return_value = None
    app = EditClientApp(clients_manager=mock_manager, client_id=None)

    typed_values = client_dict_all_str.copy()
    typed_values.pop("client_id", None)

    widget_types = {}

    async with app.run_test(size=TERMINAL_SIZE) as pilot:
        await pilot.pause()
        while not pilot.app.query(Input):
            await pilot.pause(0.01)

        edit_client = pilot.app.query_one(EditClient)
        for key, value in typed_values.items():
            if value and (w_type := _update_widget_value(edit_client, key, value)):
                widget_types[key] = w_type

        await edit_client.action_save()
        await pilot.pause()

    mock_manager.add_client.assert_called_once()

    called_kwargs = mock_manager.add_client.call_args.kwargs

    # The data sent to add_client should only be the data that differs
    # from a default new client.
    defaults = _get_empty_client_dict()
    expected_data = _get_expected_save_data(typed_values, widget_types, defaults)

    for k, v in expected_data.items():
        assert called_kwargs[k] == v

    # Check that any extra fields in called_kwargs are "empty"
    for k, v in called_kwargs.items():
        if k not in expected_data:
            # v should be "empty" as per TUI logic
            assert v in ("", None, False) or v == getattr(defaults, k)


@pytest.mark.asyncio
async def test_edit_client_triggers_edit(
    clients_manager, client_dict_all_str, mock_config
):
    """Test that editing an existing client triggers the `edit_client` method."""
    client_id = clients_manager.add_client(**client_dict_all_str)

    app = EditClientApp(clients_manager=clients_manager, client_id=client_id)

    change_values = {
        "first_name_encr": "SomeNewNameßä",
        "lrst_last_test_date_encr": "2026-01-01",
        "nos_rs": True,
    }

    async with app.run_test(size=TERMINAL_SIZE) as pilot:
        await pilot.pause()
        while not pilot.app.query(Input):
            await pilot.pause(0.01)

        edit_client = pilot.app.query_one(EditClient)
        for key, value in change_values.items():
            if key in edit_client.checkboxes:
                edit_client.checkboxes[key].value = bool(value)
            elif key in edit_client.inputs:
                widget = edit_client.inputs[key]
                if isinstance(widget, Input):
                    widget.value = str(value)
                else:  # Select[str]
                    widget.value = str(value)
            elif key in edit_client.dates:
                edit_client.dates[key].value = str(value)

        await edit_client.action_save()
        await pilot.pause()

    edited_client = clients_manager.get_decrypted_client(client_id)
    for key, value in change_values.items():
        retrieved_value = getattr(edited_client, key)
        if isinstance(retrieved_value, date):
            assert retrieved_value.isoformat() == value
        elif isinstance(retrieved_value, bool):
            assert retrieved_value == value
        else:
            assert str(retrieved_value) == str(value)


@pytest.mark.asyncio
async def test_cancel_exits(mock_config):
    """Test that cancelling an edit exits the app."""
    local_mock_manager = MagicMock()
    local_mock_manager.get_decrypted_client.return_value = None
    app = EditClientApp(clients_manager=local_mock_manager, client_id=None)
    async with app.run_test() as pilot:
        await pilot.pause()
        while not pilot.app.query(Input):
            await pilot.pause(0.01)

        await pilot.app.query_one(EditClient).action_cancel()
        await pilot.pause()

    assert app._exit is True


@pytest.mark.asyncio
async def test_keyword_taet_encr_input_has_suggester(mock_config: Any) -> None:
    """Test that keyword_taet_encr input field has a CategorySuggester."""

    local_mock_manager = MagicMock()
    local_mock_manager.get_decrypted_client.return_value = None
    app = EditClientApp(clients_manager=local_mock_manager, client_id=None)

    async with app.run_test(size=TERMINAL_SIZE) as pilot:
        await pilot.pause()
        while not pilot.app.query(Input):
            await pilot.pause(0.01)

        input_widget = pilot.app.query_one("#keyword_taet_encr", expect_type=Input)
        assert input_widget.suggester is not None
        assert isinstance(input_widget.suggester, CategorySuggester)
        assert input_widget.suggester.case_sensitive is False
        expected_suggestions = sorted(get_taet_categories())
        assert input_widget.suggester._suggestions == expected_suggestions

        # Test segment match: 'ink' should match 'ppb.inkl'
        suggestion = await input_widget.suggester.get_suggestion("ink")
        assert suggestion == "ppb.inkl"


@pytest.mark.asyncio
async def test_header_shows_age_when_birthday_set(mock_config: Any) -> None:
    """Header should display current age next to client_id when birthday is set."""
    local_mock_manager = MagicMock()
    local_mock_manager.get_decrypted_client.return_value = ClientRecord(
        client_id=7,
        birthday_encr=date(2010, 5, 1),
    )
    app = EditClientApp(clients_manager=local_mock_manager, client_id=7)

    with patch.object(
        ClientView,
        "today_date",
        new_callable=PropertyMock,
        return_value=date(2026, 12, 17),
    ):
        async with app.run_test(size=TERMINAL_SIZE) as pilot:
            await pilot.pause()
            while not pilot.app.query(Input):
                await pilot.pause(0.01)

            header = pilot.app.query_one("#edit-client-header", expect_type=Static)
            assert str(header.content) == "Daten für client_id: 7 (Alter: 16 Jahre)"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("client_id", "record", "expected_header"),
    [
        (None, None, "Daten für einen neuen Klienten"),
        (
            7,
            ClientRecord(client_id=7, birthday_encr=None),
            "Daten für client_id: 7",
        ),
    ],
    ids=["new_client", "existing_without_birthday"],
)
async def test_header_without_birthday_does_not_crash(
    mock_config: Any,
    client_id: int | None,
    record: ClientRecord | None,
    expected_header: str,
) -> None:
    """Header must render cleanly when birthday_encr is unset."""
    local_mock_manager = MagicMock()
    local_mock_manager.get_decrypted_client.return_value = record
    app = EditClientApp(clients_manager=local_mock_manager, client_id=client_id)

    async with app.run_test(size=TERMINAL_SIZE) as pilot:
        await pilot.pause()
        while not pilot.app.query(Input):
            await pilot.pause(0.01)

        header = pilot.app.query_one("#edit-client-header", expect_type=Static)
        assert str(header.content) == expected_header
