from datetime import date, datetime
from typing import Any, ClassVar

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Container, Horizontal, VerticalScroll
from textual.message import Message
from textual.validation import Regex
from textual.widgets import (
    Button,
    Checkbox,
    Collapsible,
    Input,
    RichLog,
    Select,
    Static,
)
from textual.widgets._select import NoSelection

from edupsyadmin.api.client_view import ClientView
from edupsyadmin.api.types import ClientRecord
from edupsyadmin.core.config import config
from edupsyadmin.core.enums import Gender, LrstDiagnosis, LrstTesterType
from edupsyadmin.db.clients import Client
from edupsyadmin.tui.suggesters import CategorySuggester
from edupsyadmin.utils.academic_year import get_this_academic_year_string
from edupsyadmin.utils.python_type import get_python_type
from edupsyadmin.utils.taetigkeitsbericht_check_key import get_taet_categories

REQUIRED_FIELDS = [
    "first_name_encr",
    "last_name_encr",
    "school",
    "gender_encr",
    "class_name_encr",
    "birthday_encr",
    "record_academic_year",
]

# fields which depend on other fields and should not be set by the user
HIDDEN_FIELDS = {
    "estimated_graduation_date_encr",
    "document_shredding_date_encr",
    "datetime_created",
    "datetime_lastmodified",
    "notenschutz",
    "nos_rs_ausn",
    "nos_other",
    "nachteilsausgleich",
    "nta_zeitv",
    "nta_other",
    "nta_nos_end",
}

DATE_FIELDS = {
    "birthday_encr",
    "entry_date_encr",
    "lrst_last_test_date_encr",
    "estimated_graduation_date_encr",
    "document_shredding_date_encr",
}
ADDRESS_FIELDS = [
    "street_encr",
    "city_encr",
    "parent_encr",
    "telephone1_encr",
    "telephone2_encr",
    "email_encr",
]
LRST_FIELDS = [
    "lrst_diagnosis_encr",
    "lrst_last_test_date_encr",
    "lrst_last_test_by_encr",
]
DATE_REGEX = r"\d{4}-[0-1]\d-[0-3]\d"


def _to_str_or_bool(value: object) -> str | bool | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, date | datetime):
        return value.isoformat()
    return str(value)


class InputRow(Horizontal):
    """A widget to display a label and an input field."""

    def __init__(self, label: str, widget: Input | Select) -> None:
        super().__init__()
        self.label = Static(label, classes="label")
        self.widget = widget

    def compose(self) -> ComposeResult:
        yield self.label
        yield self.widget


class CheckboxRow(Horizontal):
    """A widget to display a spacer and a checkbox."""

    def __init__(self, widget: Checkbox) -> None:
        super().__init__()
        self.spacer = Static(classes="spacer")
        self.widget = widget

    def compose(self) -> ComposeResult:
        yield self.spacer
        yield self.widget


class EditClient(Container):
    DEFAULT_CSS = """
    #edit-client-header {
        height: 3;
        content-align: center middle;
        text-align: center;
    }
    InputRow {
        layout: horizontal;
        height: auto;
        align: center middle;
        margin-bottom: 0;
    }
    .label {
        width: 1fr;
        height: 3;
        content-align: right middle;
        margin-right: 1;
    }
    InputRow > Input, Select {
        width: 2fr;
    }
    CheckboxRow {
        layout: horizontal;
        height: auto;
        margin-bottom: 0;
    }
    CheckboxRow > .spacer {
        width: 1fr;
        margin-right: 1;
    }
    CheckboxRow > Checkbox {
        width: 2fr;
    }
    #edit-client-form {
        height: 1fr;
    }
    #edit-client-log {
        height: 5;
    }
    .action-buttons {
        height: 3;
    }
    .action-buttons Button {
        width: 1fr;
        margin: 0 1;
    }
    Collapsible {
        margin: 1 0;
    }
    """
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("ctrl+s", "save", "Speichern", show=True),
        Binding("escape", "cancel", "Abbrechen", show=True),
    ]

    class SaveClient(Message):
        def __init__(self, client_id: int | None, data: dict[str, Any]) -> None:
            self.client_id = client_id
            self.data = data
            super().__init__()

    # TODO: Implement CancelEdit message?
    class CancelEdit(Message): ...

    def __init__(
        self,
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
    ) -> None:
        super().__init__(name=name, id=id, classes=classes)
        self.client_id: int | None = None
        self._original_data: dict[str, str | bool | None] = {}
        self._changed_data: dict[str, str | bool | None] = {}
        self.inputs: dict[str, Input | Select[str]] = {}
        self.dates: dict[str, Input] = {}
        self.checkboxes: dict[str, Checkbox] = {}
        self.save_button: Button | None = None
        self.choice_fields: dict[str, list[tuple[str, str]]] = {
            "school": [(k, k) for k in config.school],
            "gender_encr": [(v.value, v.value) for v in Gender],
            "lrst_diagnosis_encr": [(v.value, v.value) for v in LrstDiagnosis],
            "lrst_last_test_by_encr": [(v.value, v.value) for v in LrstTesterType],
        }

    def _compose_field_row(self, db_column: Any) -> ComposeResult:
        """Helper to build and register a field row."""
        name = db_column.name
        field_type = get_python_type(db_column.type)
        required = self._is_required(name)
        label_text = f"{name}*" if required else name
        default = ""
        if name == "record_academic_year":
            default = get_this_academic_year_string()

        widget = self._build_field_widget(
            name=name,
            field_type=field_type,
            default=default,
            required=required,
            tooltip=db_column.doc,
        )
        self._register_widget(name, widget)

        # Keep the original row layout choices
        if isinstance(widget, Checkbox):
            yield CheckboxRow(widget)
        else:
            yield InputRow(f"{label_text}:", widget)

    def _compose_collapsible_if_present(
        self,
        title: str,
        names: list[str],
        visible_columns: dict[str, Any],
    ) -> ComposeResult:
        """Helper to yield a Collapsible if any of names are in visible_columns."""
        # We need to list the keys because we'll be popping from visible_columns
        actual_names = [name for name in names if name in visible_columns]
        if actual_names:
            with Collapsible(title=title, collapsed=False):
                for name in actual_names:
                    yield from self._compose_field_row(visible_columns.pop(name))

    def compose(self) -> ComposeResult:
        yield Static(
            "Klient*in aus der Liste auswählen oder neue*n anlegen.",
            id="edit-client-header",
        )
        with VerticalScroll(id="edit-client-form"):
            # Gather all visible columns
            visible_columns = {col.name: col for col in self._visible_db_columns()}

            # Required fields first, in the order of REQUIRED_FIELDS
            for name in REQUIRED_FIELDS:
                if name in visible_columns:
                    yield from self._compose_field_row(visible_columns.pop(name))
                    if name == "class_name_encr":
                        # Yield grade override fields immediately after class_name_encr
                        if "class_int_override" in visible_columns:
                            yield from self._compose_field_row(
                                visible_columns.pop("class_int_override"),
                            )
                        if "class_int_encr" in visible_columns:
                            yield from self._compose_field_row(
                                visible_columns.pop("class_int_encr"),
                            )

            # Address fields in a Collapsible
            yield from self._compose_collapsible_if_present(
                "Adressdaten",
                ADDRESS_FIELDS,
                visible_columns,
            )

            # Other fields (neither required nor address nor nta/nos/lrst)
            other_names = [
                name
                for name in list(visible_columns.keys())
                if not name.startswith(("nta", "nos", "lrst"))
            ]
            for name in other_names:
                yield from self._compose_field_row(visible_columns.pop(name))

            # LRST fields in a Collapsible
            yield from self._compose_collapsible_if_present(
                "LRS/LRSt",
                LRST_FIELDS,
                visible_columns,
            )

            # NTA fields in a Collapsible
            nta_names = [
                name for name in list(visible_columns.keys()) if name.startswith("nta")
            ]
            yield from self._compose_collapsible_if_present(
                "Nachteilsausgleich",
                nta_names,
                visible_columns,
            )

            # NOS fields in a Collapsible
            nos_names = [
                name for name in list(visible_columns.keys()) if name.startswith("nos")
            ]
            yield from self._compose_collapsible_if_present(
                "Notenschutz",
                nos_names,
                visible_columns,
            )

            # Remaining fields if any (should be none)
            for name in list(visible_columns.keys()):
                yield from self._compose_field_row(visible_columns.pop(name))

            # Actions
            self.save_button = Button(label="Speichern", id="save", variant="success")
            yield Horizontal(
                self.save_button,
                Button("Abbrechen", id="cancel", variant="error"),
                classes="action-buttons",
            )
        yield RichLog(classes="log", id="edit-client-log")

    def _normalize_original_data(
        self,
        data: ClientRecord,
    ) -> dict[str, str | bool | None]:
        return {k: _to_str_or_bool(v) for k, v in data.model_dump().items()}

    def _visible_db_columns(self):
        for db_column in Client.__table__.columns:
            if db_column.name not in HIDDEN_FIELDS:
                yield db_column

    def _is_required(self, name: str) -> bool:
        return name in REQUIRED_FIELDS

    def _register_widget(
        self,
        name: str,
        widget: Checkbox | Input | Select[str],
    ) -> None:
        if isinstance(widget, Checkbox):
            self.checkboxes[name] = widget
        elif isinstance(widget, Input):
            if (name in DATE_FIELDS) or (
                get_python_type(Client.__table__.columns[name].type) is date
            ):
                self.dates[name] = widget
            else:
                self.inputs[name] = widget
        elif isinstance(widget, Select):
            # Treat Select like other inputs for save/compare purposes
            self.inputs[name] = widget
        else:
            self.inputs[name] = widget  # fallback

    def _build_field_widget(
        self,
        name: str,
        field_type: type,
        default: str | bool | None,
        required: bool,
        tooltip: str | None,
    ) -> Checkbox | Select[str] | Input:
        widget: Checkbox | Select[str] | Input
        # Booleans -> Checkbox
        if field_type is bool:
            widget = Checkbox(
                label=name,
                value=bool(default) if isinstance(default, bool) else False,
                id=name,
            )

        # Choice fields -> Select
        elif name in self.choice_fields:
            options = self.choice_fields[name]
            # Determine the initial value before creating the widget
            initial_value: object = Select.NULL
            if isinstance(default, str):
                stripped_default = default.strip()
                if stripped_default and any(stripped_default == v for v, _ in options):
                    initial_value = stripped_default

            widget = Select(
                options=options,
                id=name,
                prompt="Auswählen ...",
                allow_blank=(not required),
                value=initial_value,
            )

        # Dates -> Input with shared config
        elif field_type is date or name in DATE_FIELDS:
            widget = Input(
                value=str(default or ""),
                placeholder="JJJJ-MM-TT",
                restrict=r"[\d-]*",
                validators=Regex(
                    DATE_REGEX,
                    failure_description="Daten müssen im Format YYYY-mm-dd sein.",
                ),
                valid_empty=not required,
                id=name,
            )

        # Numbers
        elif field_type is int:
            widget = Input(
                value=str(default or ""),
                placeholder="Erforderlich" if required else "",
                type="integer",
                valid_empty=not required,
                id=name,
            )
        elif field_type is float:
            widget = Input(
                value=str(default or ""),
                placeholder="Erforderlich" if required else "",
                type="number",
                valid_empty=not required,
                id=name,
            )

        # Fallback = plain text
        else:
            suggester = None
            if name == "keyword_taet_encr":
                suggester = CategorySuggester(
                    sorted(get_taet_categories()), case_sensitive=False
                )
            widget = Input(
                value=str(default or ""),
                placeholder="Erforderlich" if required else "",
                valid_empty=not required,
                suggester=suggester,
                id=name,
            )

        # Attach tooltip uniformly
        widget.tooltip = tooltip
        return widget

    def update_client(self, client_id: int | None, data: ClientRecord | None) -> None:
        self.client_id = client_id
        data = data or _get_empty_client_dict()

        self._original_data = self._normalize_original_data(data)
        self._changed_data = {}

        header = self.query_one("#edit-client-header", Static)
        if self.client_id:
            age = ClientView.model_validate(data).current_age
            age_suffix = f" (Alter: {age} Jahre)" if age is not None else ""
            header.update(f"Daten für client_id: {self.client_id}{age_suffix}")
        else:
            header.update("Daten für einen neuen Klienten")

        # Update widget values
        for name, widget in (self.inputs | self.dates).items():
            value = self._original_data.get(name)
            if isinstance(widget, Select):
                if isinstance(value, str) and value:
                    widget.value = value
                elif not self._is_required(name):
                    widget.clear()
            else:
                widget.value = str(value) if value is not None else ""

        for name, widget in self.checkboxes.items():
            value = self._original_data.get(name)
            widget.value = bool(value)

        # Handle initial disabled state for grade override
        if "class_int_override" in self.checkboxes and "class_int_encr" in self.inputs:
            self.inputs["class_int_encr"].disabled = not self.checkboxes[
                "class_int_override"
            ].value

        self.query_one("#edit-client-log", RichLog).clear()

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "save":
            await self.action_save()
        elif event.button.id == "cancel":
            await self.action_cancel()

    def _validate_inputs_for_save(self) -> bool:
        """Check all inputs and log errors if validation fails."""
        log = self.query_one("#edit-client-log", RichLog)
        all_inputs = list(self.inputs.values()) + list(self.dates.values())

        # Check for empty required fields
        required_fields_empty = False
        for field_name in REQUIRED_FIELDS:
            widget = self.inputs.get(field_name) or self.dates.get(field_name)
            if not widget:
                continue
            value = widget.value
            if value is None or (isinstance(value, str) and not value.strip()):
                required_fields_empty = True

        # Check if all inputs are valid according to their validators
        all_widgets_valid = all(
            widget.is_valid for widget in all_inputs if isinstance(widget, Input)
        )

        if required_fields_empty or not all_widgets_valid:
            # Trigger validation display on all inputs to show which ones are invalid
            for widget in all_inputs:
                is_w_valid = True
                if isinstance(widget, Input):
                    is_w_valid = widget.is_valid
                # Select widgets are considered valid here, as their requirement
                # is checked separately.
                if not is_w_valid:
                    widget.remove_class("-valid")
                    widget.add_class("-invalid")
                else:
                    widget.remove_class("-invalid")
                    widget.add_class("-valid")
            log.write(
                "Bitte alle Pflichtfelder (*) ausfüllen und auf "
                "korrekte Formate achten.",
            )
            return False
        return True

    async def action_save(self) -> None:
        log = self.query_one("#edit-client-log", RichLog)
        log.clear()

        if not self._validate_inputs_for_save():
            return

        # Proceed with saving if validation passed
        current: dict[str, str | bool | None] = {}

        # Handle inputs and dates
        for name, widget in (self.inputs | self.dates).items():
            if isinstance(widget, Select):
                # TODO: Do I need to check for NoSelection?
                value = widget.value
                if (
                    value is None
                    or value == Select.NULL
                    or isinstance(value, NoSelection)
                ):
                    current[name] = None
                else:
                    current[name] = value
            else:
                # For Input: keep as string (empty string if None)
                current[name] = widget.value if widget.value is not None else ""

        # Handle checkboxes
        current.update({n: cb.value for n, cb in self.checkboxes.items()})

        self._changed_data = {
            key: value
            for key, value in current.items()
            if value != self._original_data.get(key)
        }
        self.post_message(self.SaveClient(self.client_id, self._changed_data))

    @on(Checkbox.Changed)
    def on_checkbox_changed(self, event: Checkbox.Changed) -> None:
        if (
            event.checkbox.id == "class_int_override"
            and "class_int_encr" in self.inputs
        ):
            self.inputs["class_int_encr"].disabled = not event.value

    @on(Input.Blurred)
    def check_for_validation(self, event: Input.Blurred) -> None:
        if event.validation_result and event.validation_result.failure_descriptions:
            log_widget = self.query_one("#edit-client-log", RichLog)
            log_widget.write(event.validation_result.failure_descriptions)

    async def action_cancel(self) -> None:
        self.post_message(self.CancelEdit())


# TODO: make defaults configurable
def _get_empty_client_dict() -> ClientRecord:
    return ClientRecord()
