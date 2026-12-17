from datetime import date
from typing import Any
from unittest.mock import patch

import pytest
from sqlalchemy import update

from edupsyadmin.api.exceptions import ClientNotFoundError
from edupsyadmin.api.managers import (
    ClientsManager,
    _build_overview_conditions,
    _resolve_overview_columns,
)
from edupsyadmin.core.logger import logger as app_logger
from edupsyadmin.db.clients import Client

type ClientData = dict[str, Any]

EXPECTED_KEYS = {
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
    "client_id",
    "school",
    "entry_date_encr",
    "class_name_encr",
    "class_int_encr",
    "estimated_graduation_date_encr",
    "document_shredding_date_encr",
    "keyword_taet_encr",
    "lrst_diagnosis_encr",
    "lrst_last_test_date_encr",
    "lrst_last_test_by_encr",
    "datetime_created",
    "datetime_lastmodified",
    "notenschutz",
    "nos_rs",
    "nos_rs_ausn",
    "nos_rs_ausn_faecher_encr",
    "nos_les",
    "nos_other",
    "nos_other_details_encr",
    "nachteilsausgleich",
    "nta_zeitv",
    "nta_zeitv_vieltext",
    "nta_zeitv_wenigtext",
    "nta_font",
    "nta_aufg",
    "nta_struktur",
    "nta_arbeitsm",
    "nta_ersgew",
    "nta_vorlesen",
    "nta_other",
    "nta_other_details_encr",
    "nta_nos_notes_encr",
    "nta_nos_end",
    "nta_nos_end_grade",
    "min_sessions",
    "n_sessions",
    "record_academic_year",
}

NTA_BOOL_FIELDS = (
    "nta_font",
    "nta_aufg",
    "nta_struktur",
    "nta_arbeitsm",
    "nta_ersgew",
    "nta_vorlesen",
)

# Fields that legitimately differ between a client and its copy.
IGNORED_WHEN_COPYING = frozenset(
    {
        "client_id",
        "record_academic_year",
        "min_sessions",
        "n_sessions",
        "datetime_created",
        "datetime_lastmodified",
    },
)


def _set_shredding_date(
    manager: ClientsManager,
    client_id: int,
    value: date,
) -> None:
    """Write a shredding date directly in the DB, bypassing model validators."""
    with manager.Session() as session, session.begin():
        session.execute(
            update(Client)
            .where(Client.client_id == client_id)
            .values(document_shredding_date_encr=value),
        )


@pytest.fixture
def client_data(client_dict_set_by_user: ClientData) -> ClientData:
    """Client kwargs without an explicit ID, so the DB assigns one."""
    return {k: v for k, v in client_dict_set_by_user.items() if k != "client_id"}


@pytest.fixture
def nta_cleared_client_id(
    clients_manager: ClientsManager,
    client_data: ClientData,
) -> int:
    """ID of a client with every NTA option switched off."""
    client_id = clients_manager.add_client(**client_data)
    reset_data: ClientData = dict.fromkeys(NTA_BOOL_FIELDS, False)
    reset_data["nta_other_details_encr"] = ""  # makes sure nta_other is False
    reset_data["nta_zeitv_vieltext"] = None
    reset_data["nta_zeitv_wenigtext"] = None
    clients_manager.edit_client([client_id], reset_data)
    assert clients_manager.get_decrypted_client(client_id).nachteilsausgleich is False
    return client_id


@pytest.fixture
def overview_ids(clients_manager: ClientsManager) -> dict[str, int]:
    """Three clients: alpha (nos_rs), beta (nta_zeitv), gamma (neither)."""
    return {
        "alpha": clients_manager.add_client(
            school="FirstSchool",
            gender_encr="m",
            first_name_encr="A",
            last_name_encr="Alpha",
            birthday_encr="2010-01-01",
            class_name_encr="1a",
            nos_rs=True,
        ),
        "beta": clients_manager.add_client(
            school="SecondSchool",
            gender_encr="f",
            first_name_encr="B",
            last_name_encr="Beta",
            birthday_encr="2011-01-01",
            class_name_encr="2b",
            nta_zeitv_vieltext=25,
        ),
        "gamma": clients_manager.add_client(
            school="FirstSchool",
            gender_encr="x",
            first_name_encr="C",
            last_name_encr="Gamma",
            birthday_encr="2012-01-01",
            class_name_encr="3c",
        ),
    }


class TestManagers:
    def test_add_client(
        self,
        clients_manager: ClientsManager,
        client_dict_set_by_user: ClientData,
    ) -> None:
        client_id = clients_manager.add_client(**client_dict_set_by_user)

        client = clients_manager.get_decrypted_client(client_id=client_id)
        assert EXPECTED_KEYS.issubset(client.model_dump().keys())
        assert client.first_name_encr == client_dict_set_by_user["first_name_encr"]
        assert client.last_name_encr == client_dict_set_by_user["last_name_encr"]

    def test_add_client_set_id(self, clients_manager: ClientsManager) -> None:
        client_id = 99
        client_dict_with_id = {
            "client_id": client_id,
            "school": "FirstSchool",
            "gender_encr": "f",
            "entry_date_encr": date(2021, 6, 30),
            "class_name_encr": "7TKKG",
            "first_name_encr": "Lieschen",
            "last_name_encr": "Müller",
            "birthday_encr": date(1990, 1, 1),
        }
        client_id_retrieved = clients_manager.add_client(**client_dict_with_id)
        assert client_id_retrieved == client_id

    def test_add_client_set_id_str(self, clients_manager: ClientsManager) -> None:
        client_dict_with_id = {
            "client_id": "98",
            "school": "FirstSchool",
            "gender_encr": "f",
            "entry_date_encr": date(2021, 6, 30),
            "class_name_encr": "7TKKG",
            "first_name_encr": "Lieschen",
            "last_name_encr": "Müller",
            "birthday_encr": date(1990, 1, 1),
        }
        client_id = clients_manager.add_client(**client_dict_with_id)
        assert client_id == 98  # noqa: PLR2004

    def test_edit_client(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
    ) -> None:
        client_id = clients_manager.add_client(**client_data)
        client = clients_manager.get_decrypted_client(client_id=client_id)
        updated_data = {
            "first_name_encr": "Jane",
            "last_name_encr": "Smith",
            "nta_zeitv_vieltext": 25,
            "nta_font": True,
            "nta_nos_end_grade": 10,
        }
        clients_manager.edit_client([client_id], updated_data)
        upd_cl = clients_manager.get_decrypted_client(client_id)

        assert EXPECTED_KEYS.issubset(upd_cl.model_dump().keys())
        assert upd_cl.first_name_encr == "Jane"
        assert upd_cl.last_name_encr == "Smith"

        assert upd_cl.nta_zeitv_vieltext == 25  # noqa: PLR2004
        assert upd_cl.nta_font is True
        assert upd_cl.nta_zeitv is True
        assert upd_cl.nachteilsausgleich is True
        assert upd_cl.nta_nos_end_grade == 10  # noqa: PLR2004
        assert upd_cl.nta_nos_end is True

        assert upd_cl.nta_ersgew is False

        assert upd_cl.datetime_lastmodified > client.datetime_lastmodified

    def test_edit_multiple_clients(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
    ) -> None:
        client_id = clients_manager.add_client(**client_data)
        another_client_id = clients_manager.add_client(
            school="SecondSchool",
            gender_encr="m",
            entry_date_encr=date(2020, 12, 24),
            class_name_encr="5a",
            first_name_encr="Aam",
            last_name_encr="Admi",
            birthday_encr=date(1992, 1, 1),
            street_encr="Platzhalterplatz 1",
            city_encr="87534 Oberstaufen",
            telephone1_encr="0000 0000",
            email_encr="aam.admi@example.com",
        )

        clients_manager.edit_client(
            [client_id, another_client_id],
            {
                "nos_rs": "0",
                "nos_les": "1",
                "nta_font": True,
                "nta_zeitv_vieltext": "",
                "nta_zeitv_wenigtext": "",
                "lrst_diagnosis_encr": "iLst",
            },
        )
        cl1 = clients_manager.get_decrypted_client(client_id)
        cl2 = clients_manager.get_decrypted_client(another_client_id)

        # Individual data is untouched ...
        assert cl1.first_name_encr != cl2.first_name_encr
        # ... while the edited values are applied to every client.
        for cl in (cl1, cl2):
            assert cl.notenschutz is True
            assert cl.nos_rs is False
            assert cl.nos_les is True
            assert cl.nta_zeitv is False
            assert cl.nta_zeitv_vieltext is None
            assert cl.lrst_diagnosis_encr == "iLst"

    def test_delete_client(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
    ) -> None:
        client_id = clients_manager.add_client(**client_data)
        clients_manager.delete_client(client_id)
        with pytest.raises(ClientNotFoundError) as excinfo:
            clients_manager.get_decrypted_client(client_id)
        assert excinfo.value.client_id == client_id

    def test_edit_client_with_invalid_keys(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
    ) -> None:
        client_id = clients_manager.add_client(**client_data)
        new_data = {"first_name_encr": "new_name", "z_bad": 1, "a_bad": 2}

        # Invalid keys are reported in sorted order.
        with pytest.raises(ValueError, match=r"Invalid keys found: a_bad, z_bad$"):
            clients_manager.edit_client([client_id], new_data)

        # Check that the valid data was not updated
        updated_client = clients_manager.get_decrypted_client(client_id)
        assert updated_client.first_name_encr != "new_name"

    def test_edit_client_rolls_back_on_validation_error(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
    ) -> None:
        client_id = clients_manager.add_client(**client_data)
        before = clients_manager.get_decrypted_client(client_id)

        with pytest.raises(ValueError, match="Invalid value for lrst_diagnosis"):
            clients_manager.edit_client(
                [client_id],
                {"first_name_encr": "Changed", "lrst_diagnosis_encr": "invalid"},
            )

        after = clients_manager.get_decrypted_client(client_id)
        assert after.first_name_encr == before.first_name_encr

    def test_edit_client_partial_not_found(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
    ) -> None:
        c1_id = clients_manager.add_client(**client_data)

        with patch.object(app_logger, "warning") as mock_warning:
            # Edit one existing and one non-existing ID
            clients_manager.edit_client(
                [c1_id, 999], {"first_name_encr": "UpdatedName"}
            )

        mock_warning.assert_called_once()
        assert "999" in mock_warning.call_args.args[0]

        # Verify c1 was updated
        updated_c1 = clients_manager.get_decrypted_client(c1_id)
        assert updated_c1.first_name_encr == "UpdatedName"

    def test_get_total_count(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
    ) -> None:
        initial_count = clients_manager.get_total_count()
        clients_manager.add_client(**client_data)
        assert clients_manager.get_total_count() == initial_count + 1

    def test_get_decrypted_client_not_found(
        self,
        clients_manager: ClientsManager,
    ) -> None:
        with pytest.raises(ClientNotFoundError):
            clients_manager.get_decrypted_client(999)

    def test_get_client_view_not_found(
        self,
        clients_manager: ClientsManager,
    ) -> None:
        with pytest.raises(ClientNotFoundError):
            clients_manager.get_client_view(999)

    # --- get_clients_overview -------------------------------------------------

    def test_get_clients_overview_default(
        self,
        clients_manager: ClientsManager,
        overview_ids: dict[str, int],
    ) -> None:
        data = clients_manager.get_clients_overview()

        assert len(data) == len(overview_ids)
        expected_base = {
            "client_id",
            "case_active",
            "school",
            "last_name_encr",
            "first_name_encr",
            "class_name_encr",
        }
        assert expected_base.issubset(data[0].keys())

    def test_get_clients_overview_filter_by_school(
        self,
        clients_manager: ClientsManager,
        overview_ids: dict[str, int],
    ) -> None:
        data = clients_manager.get_clients_overview(schools=["FirstSchool"])

        assert {row["client_id"] for row in data} == {
            overview_ids["alpha"],
            overview_ids["gamma"],
        }
        assert all(row["school"] == "FirstSchool" for row in data)

    def test_get_clients_overview_filter_nta_nos(
        self,
        clients_manager: ClientsManager,
        overview_ids: dict[str, int],
    ) -> None:
        data = clients_manager.get_clients_overview(nta_nos=True)

        # alpha has Notenschutz (nos_rs), beta has Nachteilsausgleich (nta_zeitv)
        assert {row["client_id"] for row in data} == {
            overview_ids["alpha"],
            overview_ids["beta"],
        }

    def test_get_clients_overview_filter_active(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
    ) -> None:
        active_id = clients_manager.add_client(**client_data)
        inactive_id = clients_manager.add_client(
            **{**client_data, "first_name_encr": "Inactive"}
        )
        clients_manager.edit_client([inactive_id], {"case_active": False})

        active_rows = clients_manager.get_clients_overview(active=True)
        all_rows = clients_manager.get_clients_overview()

        assert {r["client_id"] for r in active_rows} == {active_id}
        assert {r["client_id"] for r in all_rows} == {active_id, inactive_id}

    def test_get_clients_overview_custom_columns(
        self,
        clients_manager: ClientsManager,
        overview_ids: dict[str, int],
    ) -> None:
        row = clients_manager.get_clients_overview(
            columns=["birthday_encr", "city_encr"]
        )[0]

        assert "birthday_encr" in row
        assert "city_encr" in row
        assert "first_name_encr" in row  # base columns are always present
        assert "school" not in row  # default extras only apply without `columns`

    def test_get_clients_overview_single_column_as_string(
        self,
        clients_manager: ClientsManager,
        overview_ids: dict[str, int],
    ) -> None:
        row = clients_manager.get_clients_overview(columns="birthday_encr")[0]

        assert "birthday_encr" in row
        assert "first_name_encr" in row

    def test_get_clients_overview_all_columns(
        self,
        clients_manager: ClientsManager,
        overview_ids: dict[str, int],
    ) -> None:
        data = clients_manager.get_clients_overview(columns="all")

        assert len(data[0].keys()) >= len(EXPECTED_KEYS)

    def test_get_clients_overview_invalid_columns(
        self,
        clients_manager: ClientsManager,
        overview_ids: dict[str, int],
    ) -> None:
        with pytest.raises(ValueError, match="Invalid column names"):
            clients_manager.get_clients_overview(columns=["non_existent_column"])

    def test_get_clients_overview_academic_years(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
    ) -> None:
        id1 = clients_manager.add_client(
            **{
                **client_data,
                "first_name_encr": "Year25",
                "record_academic_year": "2025/26",
            }
        )
        id2 = clients_manager.add_client(
            **{
                **client_data,
                "first_name_encr": "Year26",
                "record_academic_year": "2026/27",
            }
        )

        def ids_for(**kwargs: Any) -> list[int]:
            rows = clients_manager.get_clients_overview(**kwargs)
            return [r["client_id"] for r in rows]

        # Single year as list
        ids25 = ids_for(academic_years=["2025/26"])
        assert id1 in ids25
        assert id2 not in ids25

        # Single year as string
        ids25_str = ids_for(academic_years="2025/26")
        assert id1 in ids25_str
        assert id2 not in ids25_str

        # Multiple years
        ids_both = ids_for(academic_years=["2025/26", "2026/27"])
        assert id1 in ids_both
        assert id2 in ids_both

        # All
        ids_all = ids_for(academic_years="all")
        assert id1 in ids_all
        assert id2 in ids_all

    # --- copy_client ------------------------------------------------------------

    def test_copy_client(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
    ) -> None:
        orig_id = clients_manager.add_client(
            **client_data,
            record_academic_year="2025/26",
            min_sessions=90,
            n_sessions=2,
        )
        original = clients_manager.get_decrypted_client(orig_id)

        new_id = clients_manager.copy_client(
            orig_id, target_academic_year="2026/27", reset_sessions=True
        )

        copy = clients_manager.get_decrypted_client(new_id)
        ignored = set(IGNORED_WHEN_COPYING)
        assert new_id != orig_id
        assert copy.record_academic_year == "2026/27"
        assert copy.min_sessions == 0
        assert copy.n_sessions == 0
        # Every other field must be carried over unchanged.
        assert copy.model_dump(exclude=ignored) == original.model_dump(exclude=ignored)
        # The source record is untouched.
        assert clients_manager.get_decrypted_client(orig_id) == original

    def test_copy_client_keep_sessions(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
    ) -> None:
        orig_id = clients_manager.add_client(
            **client_data, min_sessions=90, n_sessions=2
        )

        new_id = clients_manager.copy_client(
            orig_id, target_academic_year="2027/28", reset_sessions=False
        )

        copy = clients_manager.get_decrypted_client(new_id)
        assert copy.record_academic_year == "2027/28"
        assert copy.min_sessions == 90  # noqa: PLR2004
        assert copy.n_sessions == 2  # noqa: PLR2004

    def test_copy_client_not_found_creates_nothing(
        self,
        clients_manager: ClientsManager,
    ) -> None:
        count_before = clients_manager.get_total_count()

        with pytest.raises(ClientNotFoundError) as excinfo:
            clients_manager.copy_client(999, target_academic_year="2026/27")

        assert excinfo.value.client_id == 999  # noqa: PLR2004
        assert clients_manager.get_total_count() == count_before

    # --- get_shredding_report ---------------------------------------------------

    def test_get_shredding_report(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
    ) -> None:
        id_due = clients_manager.add_client(
            **{
                **client_data,
                "first_name_encr": "DueClient",
                "school": "FirstSchool",
                "class_name_encr": "10a",
            }
        )
        _set_shredding_date(clients_manager, id_due, date(2020, 7, 31))

        id_future = clients_manager.add_client(
            **{
                **client_data,
                "first_name_encr": "FutureClient",
                "school": "FirstSchool",
                "class_name_encr": "10a",
            }
        )
        _set_shredding_date(clients_manager, id_future, date(2099, 7, 31))

        id_unset = clients_manager.add_client(
            **{
                **client_data,
                "first_name_encr": "UnsetClient",
                "class_name_encr": "Vorklasse",  # no number -> no shredding date
                "school": "OtherSchool",
            }
        )

        # 1. Fixed as_of date in between
        report = clients_manager.get_shredding_report(as_of=date(2025, 1, 1))
        due_ids = [c.client_id for c in report.due_clients]
        unset_ids = [u.client_id for u in report.unset_clients]
        assert id_due in due_ids
        assert id_future not in due_ids
        assert id_unset in unset_ids

        # 2. as_of date in the far future
        report_future = clients_manager.get_shredding_report(as_of=date(2100, 1, 1))
        due_ids_future = [c.client_id for c in report_future.due_clients]
        assert id_due in due_ids_future
        assert id_future in due_ids_future

        # 3. Filter by school
        report_school = clients_manager.get_shredding_report(
            as_of=date(2100, 1, 1),
            schools=["OtherSchool"],
        )
        assert id_unset in [u.client_id for u in report_school.unset_clients]
        assert all(c.school == "OtherSchool" for c in report_school.due_clients)

    def test_get_shredding_report_boundary_and_ordering(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
    ) -> None:
        cutoff = date(2025, 7, 31)
        ids: dict[str, int] = {}
        for name, shred_date in (
            ("OnCutoff", cutoff),
            ("DayAfter", date(2025, 8, 1)),
            ("Earlier", date(2024, 7, 31)),
        ):
            ids[name] = clients_manager.add_client(
                **{**client_data, "first_name_encr": name}
            )
            _set_shredding_date(clients_manager, ids[name], shred_date)

        report = clients_manager.get_shredding_report(as_of=cutoff)

        # `<=` is inclusive; due clients are sorted by shredding date.
        assert [c.client_id for c in report.due_clients] == [
            ids["Earlier"],
            ids["OnCutoff"],
        ]


class TestClientValidation:
    def test_validate_lrst_diagnosis(
        self, clients_manager: ClientsManager, client_data: ClientData
    ) -> None:
        client_id = clients_manager.add_client(**client_data)

        # Valid value
        clients_manager.edit_client([client_id], {"lrst_diagnosis_encr": "lrst"})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.lrst_diagnosis_encr == "lrst"

        # Invalid value
        with pytest.raises(ValueError, match="Invalid value for lrst_diagnosis"):
            clients_manager.edit_client([client_id], {"lrst_diagnosis_encr": "invalid"})

        # Empty value
        clients_manager.edit_client([client_id], {"lrst_diagnosis_encr": ""})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.lrst_diagnosis_encr == ""

        # None value
        clients_manager.edit_client([client_id], {"lrst_diagnosis_encr": None})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.lrst_diagnosis_encr == ""

    def test_validate_nos_rs_ausn_faecher_encr(
        self, clients_manager: ClientsManager, client_data: ClientData
    ) -> None:
        client_id = clients_manager.add_client(**client_data)

        # With value
        clients_manager.edit_client(
            [client_id], {"nos_rs_ausn_faecher_encr": "Deutsch"}
        )
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nos_rs_ausn_faecher_encr == "Deutsch"
        assert client.nos_rs_ausn is True

        # With empty value
        clients_manager.edit_client([client_id], {"nos_rs_ausn_faecher_encr": " "})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nos_rs_ausn_faecher_encr == " "
        assert client.nos_rs_ausn is False

        # With None
        clients_manager.edit_client([client_id], {"nos_rs_ausn_faecher_encr": None})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nos_rs_ausn_faecher_encr == ""
        assert client.nos_rs_ausn is False

    def test_validate_nos_bool(
        self, clients_manager: ClientsManager, client_data: ClientData
    ) -> None:
        client_id = clients_manager.add_client(**client_data)

        # Ensure all are false initially
        clients_manager.edit_client(
            [client_id],
            {"nos_rs": False, "nos_les": False, "nos_other_details_encr": ""},
        )
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nos_rs is False
        assert client.nos_les is False
        assert client.nos_other is False
        assert client.notenschutz is False

        # nos_rs
        clients_manager.edit_client([client_id], {"nos_rs": "1"})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nos_rs is True
        assert client.notenschutz is True

        clients_manager.edit_client([client_id], {"nos_rs": False})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nos_rs is False
        assert client.notenschutz is False

        # nos_les
        clients_manager.edit_client([client_id], {"nos_les": True})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nos_les is True
        assert client.notenschutz is True

        clients_manager.edit_client([client_id], {"nos_les": 0})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nos_les is False
        assert client.notenschutz is False

        # invalid value
        with pytest.raises(ValueError, match="cannot be converted to a boolean"):
            clients_manager.edit_client([client_id], {"nos_rs": "abc"})

    def test_validate_nos_other_details_encr(
        self, clients_manager: ClientsManager, client_data: ClientData
    ) -> None:
        client_id = clients_manager.add_client(**client_data)

        # Ensure all are false initially
        clients_manager.edit_client(
            [client_id],
            {"nos_rs": False, "nos_les": False, "nos_other_details_encr": ""},
        )
        client = clients_manager.get_decrypted_client(client_id)
        assert client.notenschutz is False

        # With value
        clients_manager.edit_client(
            [client_id], {"nos_other_details_encr": "Some details"}
        )
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nos_other_details_encr == "Some details"
        assert client.nos_other is True
        assert client.notenschutz is True

        # With empty value
        clients_manager.edit_client([client_id], {"nos_other_details_encr": ""})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nos_other_details_encr == ""
        assert client.nos_other is False
        assert client.notenschutz is False

    def test_validate_nta_zeitv_percentage(
        self, clients_manager: ClientsManager, client_data: ClientData
    ) -> None:
        client_id = clients_manager.add_client(**client_data)

        # nta_zeitv_vieltext
        zeitverlaengerung = 25
        clients_manager.edit_client(
            [client_id], {"nta_zeitv_vieltext": str(zeitverlaengerung)}
        )
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nta_zeitv_vieltext == zeitverlaengerung
        assert client.nta_zeitv is True
        assert client.nachteilsausgleich is True

        clients_manager.edit_client([client_id], {"nta_zeitv_vieltext": 0})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nta_zeitv_vieltext == 0
        assert client.nta_zeitv is False
        assert client.nachteilsausgleich is False

        # nta_zeitv_wenigtext
        zeitverlaengerung = 10
        clients_manager.edit_client(
            [client_id], {"nta_zeitv_wenigtext": str(zeitverlaengerung)}
        )
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nta_zeitv_wenigtext == zeitverlaengerung
        assert client.nta_zeitv is True
        assert client.nachteilsausgleich is True

        clients_manager.edit_client([client_id], {"nta_zeitv_wenigtext": None})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nta_zeitv_wenigtext is None
        assert client.nta_zeitv is False
        assert client.nachteilsausgleich is False

    @pytest.mark.parametrize("field", NTA_BOOL_FIELDS)
    def test_validate_nta_bool(
        self,
        clients_manager: ClientsManager,
        nta_cleared_client_id: int,
        field: str,
    ) -> None:
        # Test setting to True
        clients_manager.edit_client([nta_cleared_client_id], {field: True})
        client = clients_manager.get_decrypted_client(nta_cleared_client_id)
        assert getattr(client, field) is True
        assert client.nachteilsausgleich is True

        # Test setting back to False
        clients_manager.edit_client([nta_cleared_client_id], {field: False})
        client = clients_manager.get_decrypted_client(nta_cleared_client_id)
        assert getattr(client, field) is False
        assert client.nachteilsausgleich is False

    def test_validate_nta_other_details_encr(
        self,
        clients_manager: ClientsManager,
        nta_cleared_client_id: int,
    ) -> None:
        # With value
        clients_manager.edit_client(
            [nta_cleared_client_id], {"nta_other_details_encr": "Some details"}
        )
        client = clients_manager.get_decrypted_client(nta_cleared_client_id)
        assert client.nta_other_details_encr == "Some details"
        assert client.nta_other is True
        assert client.nachteilsausgleich is True

        # With empty value
        clients_manager.edit_client(
            [nta_cleared_client_id], {"nta_other_details_encr": ""}
        )
        client = clients_manager.get_decrypted_client(nta_cleared_client_id)
        assert client.nta_other_details_encr == ""
        assert client.nta_other is False
        assert client.nachteilsausgleich is False

    def test_validate_nta_nos_end_grade(
        self, clients_manager: ClientsManager, client_data: ClientData
    ) -> None:
        client_id = clients_manager.add_client(**client_data)

        # With value
        end_grade = 10
        clients_manager.edit_client([client_id], {"nta_nos_end_grade": str(end_grade)})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nta_nos_end_grade == end_grade
        assert client.nta_nos_end is True

        # With None
        clients_manager.edit_client([client_id], {"nta_nos_end_grade": None})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nta_nos_end_grade is None
        assert client.nta_nos_end is False

    def test_validate_lrst_last_test_date_encr(
        self, clients_manager: ClientsManager, client_data: ClientData
    ) -> None:
        client_id = clients_manager.add_client(**client_data)

        # Valid date string
        clients_manager.edit_client(
            [client_id], {"lrst_last_test_date_encr": "2023-01-01"}
        )
        client = clients_manager.get_decrypted_client(client_id)
        assert client.lrst_last_test_date_encr == date(2023, 1, 1)

        # date object
        test_date = date(2023, 2, 1)
        clients_manager.edit_client(
            [client_id], {"lrst_last_test_date_encr": test_date}
        )
        client = clients_manager.get_decrypted_client(client_id)
        assert client.lrst_last_test_date_encr == date(2023, 2, 1)

        # Invalid date string
        with pytest.raises(ValueError, match="Invalid date format"):
            clients_manager.edit_client(
                [client_id], {"lrst_last_test_date_encr": "2023-13-01"}
            )

        # Empty string
        clients_manager.edit_client([client_id], {"lrst_last_test_date_encr": ""})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.lrst_last_test_date_encr is None

    def test_validate_lrst_last_test_by_encr(
        self, clients_manager: ClientsManager, client_data: ClientData
    ) -> None:
        client_id = clients_manager.add_client(**client_data)

        # Valid value
        clients_manager.edit_client([client_id], {"lrst_last_test_by_encr": "schpsy"})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.lrst_last_test_by_encr == "schpsy"

        # Invalid value
        with pytest.raises(
            ValueError, match="Invalid value for lrst_last_test_by_encr"
        ):
            clients_manager.edit_client(
                [client_id], {"lrst_last_test_by_encr": "invalid"}
            )

    def test_validate_birthday(
        self, clients_manager: ClientsManager, client_data: ClientData
    ) -> None:
        client_id = clients_manager.add_client(**client_data)

        # Valid date string
        clients_manager.edit_client([client_id], {"birthday_encr": "2000-01-01"})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.birthday_encr == date(2000, 1, 1)

        # date object
        test_date = date(2001, 2, 3)
        clients_manager.edit_client([client_id], {"birthday_encr": test_date})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.birthday_encr == test_date

        # Invalid date string
        with pytest.raises(
            ValueError, match=r"Invalid date format for '2000-20-20'. Use YYYY-MM-DD."
        ):
            clients_manager.edit_client([client_id], {"birthday_encr": "2000-20-20"})

    def test_validate_unencrypted_dates(
        self, clients_manager: ClientsManager, client_data: ClientData
    ) -> None:
        client_id = clients_manager.add_client(**client_data)

        # Valid date string
        clients_manager.edit_client([client_id], {"entry_date_encr": "2022-01-01"})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.entry_date_encr == date(2022, 1, 1)

        # None
        clients_manager.edit_client([client_id], {"entry_date_encr": None})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.entry_date_encr is None

        # date object
        test_date = date(2022, 2, 1)
        clients_manager.edit_client([client_id], {"entry_date_encr": test_date})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.entry_date_encr == test_date

        # Empty string
        clients_manager.edit_client([client_id], {"entry_date_encr": ""})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.entry_date_encr is None

        # Invalid date string
        with pytest.raises(ValueError, match="Invalid date format"):
            clients_manager.edit_client(
                [client_id], {"entry_date_encr": "invalid-date"}
            )

    def test_validate_keyword_taet_encr(
        self, clients_manager: ClientsManager, client_data: ClientData
    ) -> None:
        client_id = clients_manager.add_client(**client_data)

        # invalid keyword
        keyword = "some_invalid_keyword"
        with pytest.raises(ValueError, match="Invalid keyword"):
            clients_manager.edit_client([client_id], {"keyword_taet_encr": keyword})

        # valid keyword
        keyword = "lrst.sp.ern"
        clients_manager.edit_client([client_id], {"keyword_taet_encr": keyword})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.keyword_taet_encr == keyword

        # Test with empty string
        clients_manager.edit_client([client_id], {"keyword_taet_encr": ""})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.keyword_taet_encr == ""

    def test_min_sessions(
        self, clients_manager: ClientsManager, client_data: ClientData
    ) -> None:
        client_id = clients_manager.add_client(**client_data)

        min_sessions = 45
        clients_manager.edit_client([client_id], {"min_sessions": str(min_sessions)})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.min_sessions == min_sessions

        min_sessions = 120
        clients_manager.edit_client([client_id], {"min_sessions": str(min_sessions)})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.min_sessions == min_sessions

    def test_nta_nos_notes_encr(
        self, clients_manager: ClientsManager, client_data: ClientData
    ) -> None:
        client_id = clients_manager.add_client(**client_data)

        notes = "Some notes about NTA/NOS"
        clients_manager.edit_client([client_id], {"nta_nos_notes_encr": notes})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nta_nos_notes_encr == notes

        clients_manager.edit_client([client_id], {"nta_nos_notes_encr": None})
        client = clients_manager.get_decrypted_client(client_id)
        assert client.nta_nos_notes_encr == ""

    @pytest.mark.parametrize(
        ("given", "expected"),
        [("w", "f"), ("d", "x"), ("m", "m")],
    )
    def test_gender_conversion(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
        given: str,
        expected: str,
    ) -> None:
        client_id = clients_manager.add_client(**{**client_data, "gender_encr": given})

        assert clients_manager.get_decrypted_client(client_id).gender_encr == expected

    def test_class_name_parsing(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
    ) -> None:
        client_id = clients_manager.add_client(
            **{**client_data, "class_name_encr": "10a"}
        )
        client = clients_manager.get_decrypted_client(client_id)
        assert client.class_int_encr == 10  # noqa: PLR2004
        assert client.estimated_graduation_date_encr is not None
        assert client.document_shredding_date_encr is not None

        # Test with no number in class_name_encr: leaves dates unset and logs warning
        with patch.object(app_logger, "warning") as mock_warning:
            client_id_2 = clients_manager.add_client(
                **{**client_data, "class_name_encr": "Vorklasse"}
            )
        client2 = clients_manager.get_decrypted_client(client_id_2)
        assert client2.class_int_encr is None
        assert client2.estimated_graduation_date_encr is None
        assert client2.document_shredding_date_encr is None
        assert any(
            "Could not extract a grade integer" in str(call.args[0])
            for call in mock_warning.call_args_list
        )

    @pytest.mark.parametrize("bad_class_name", ["G8 5a", "2026/5"])
    def test_ambiguous_class_name_raises(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
        bad_class_name: str,
    ) -> None:
        with pytest.raises(ValueError, match="Multiple numbers found"):
            clients_manager.add_client(
                **{**client_data, "class_name_encr": bad_class_name}
            )

    @pytest.mark.parametrize("bad_class_name", ["12a", "42ab"])
    def test_out_of_range_class_name_raises(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
        bad_class_name: str,
    ) -> None:
        with pytest.raises(ValueError, match="Ungültige Jahrgangsstufe"):
            clients_manager.add_client(
                **{
                    **client_data,
                    "school": "FirstSchool",  # end=11
                    "class_name_encr": bad_class_name,
                }
            )

    def test_class_int_override_allows_ambiguous_class_name(
        self,
        clients_manager: ClientsManager,
        client_data: ClientData,
    ) -> None:
        client_id = clients_manager.add_client(
            **{
                **client_data,
                "class_name_encr": "G8 5a",
                "class_int_encr": 5,
                "class_int_override": True,
            }
        )
        client = clients_manager.get_decrypted_client(client_id)
        assert client.class_int_encr == 5  # noqa: PLR2004
        assert client.estimated_graduation_date_encr is not None
        assert client.document_shredding_date_encr is not None


class TestOverviewHelpers:
    """Edge cases that the DB-backed overview tests cannot observe directly."""

    BASE = (
        "client_id",
        "case_active",
        "last_name_encr",
        "first_name_encr",
        "class_name_encr",
    )

    def test_resolve_deduplicates_and_keeps_order(self) -> None:
        colmap: dict[str, Any] = dict.fromkeys(
            (*self.BASE, "school", "birthday_encr"),
        )

        result = _resolve_overview_columns(["birthday_encr", "client_id"], colmap)

        assert result == [*self.BASE, "birthday_encr"]

    @pytest.mark.parametrize(
        "kwargs",
        [
            {},
            {"nta_nos": False, "active": False},
            {"schools": []},
            {"academic_years": []},
            {"academic_years": "all"},
            {"academic_years": ["all"]},
        ],
    )
    def test_conditions_empty(self, kwargs: dict[str, Any]) -> None:
        assert _build_overview_conditions(**kwargs) == []


# Make the script executable.
if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__]))
