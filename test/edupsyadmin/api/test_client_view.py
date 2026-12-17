from datetime import date, datetime
from unittest.mock import PropertyMock, patch

import pytest

from edupsyadmin.api.client_view import ClientView
from edupsyadmin.utils.academic_year import get_this_academic_year_string


def _is_valid_german_date(date_str: str | None) -> bool:
    if date_str is None or date_str == "":
        return date_str == ""
    try:
        datetime.strptime(date_str, "%d.%m.%Y")
    except ValueError:
        return False
    else:
        return True


@patch("edupsyadmin.api.client_view._get_subjects")  # Mock the get_subjects function
def test_client_view_convenience_data(
    mock_get_subjects, mock_config, client_dict_internal
):
    """Test that ClientView correctly generates convenience data."""
    # Mock the return value of get_subjects
    mock_get_subjects.return_value = "Math, Science, History"

    result = ClientView.model_validate(client_dict_internal).model_dump()

    # client data
    assert (
        result["name"]
        == client_dict_internal.first_name_encr
        + " "
        + client_dict_internal.last_name_encr
    )
    assert (
        result["addr_s_nname"]
        == client_dict_internal.street_encr + ", " + client_dict_internal.city_encr
    )
    assert result["addr_m_wname"] == (
        result["name"]
        + "\n"
        + client_dict_internal.street_encr
        + "\n"
        + client_dict_internal.city_encr
    )

    # school data
    is_1st_school = client_dict_internal.school == "FirstSchool"
    expected_school_name = (
        "Berufsfachschule Kinderpflege" if is_1st_school else "Fachoberschule"
    )
    expected_school_street = "Beispielstr. 1" if is_1st_school else "Platzhalterweg 2"
    assert result["school_name"] == expected_school_name
    assert result["school_street"] == expected_school_street
    if is_1st_school:
        assert (
            result["school_addr_s_wname"]
            == "Berufsfachschule Kinderpflege, Beispielstr. 1, 87700 Beispielstadt"
        )
        assert (
            result["school_head_w_school"] == "Außenstellenleitung der Berufsfachschule"
        )
    assert result["school_subjects"] == "Math, Science, History"

    diagnosis = result.get("lrst_diagnosis_encr")
    if diagnosis == "lrst":
        assert result["lrst_diagnosis_long"] == "Lese-Rechtschreib-Störung"
    elif diagnosis == "iLst":
        assert result["lrst_diagnosis_long"] == "isolierte Lesestörung"
    elif diagnosis == "iRst":
        assert result["lrst_diagnosis_long"] == "isolierte Rechtschreibstörung"

    assert (
        result["schoolpsy_addr_m_wname"]
        == "Firstname Lastname\nBeispielstr. 1\n87700 Beispielstadt"
    )

    # Check dates
    expected_dates = [
        "birthday_de",
        "today_date_de",
        "lrst_last_test_date_de",
        "document_shredding_date_de",
    ]

    for d in expected_dates:
        assert _is_valid_german_date(result[d])

    # Verify that the school subjects were fetched
    mock_get_subjects.assert_called_once_with(client_dict_internal.school)

    # Check school_year
    assert result["school_year"] == get_this_academic_year_string()

    # Check nta_nos_end_schoolyear
    if client_dict_internal.nta_nos_end:
        assert result["nta_nos_end_schoolyear"] == get_this_academic_year_string()
    else:
        assert result["nta_nos_end_schoolyear"] == ""

    # Check lrst_schpsy
    if client_dict_internal.lrst_last_test_by_encr == "schpsy":
        assert result["lrst_schpsy"] == 1
    else:
        assert result["lrst_schpsy"] is None


@patch("edupsyadmin.api.client_view._get_subjects")
def test_client_view_invalid_lrst_diagnosis(mock_get_subjects, mock_config):
    mock_get_subjects.return_value = "Math"
    client_data = {"lrst_diagnosis_encr": "invalid_diagnosis", "school": "FirstSchool"}
    view = ClientView.model_validate(client_data)
    with pytest.raises(ValueError, match="lrst_diagnosis can be only one of"):
        view.model_dump()


@patch("edupsyadmin.api.client_view._get_subjects")
def test_client_view_missing_address_parts(mock_get_subjects, mock_config):
    mock_get_subjects.return_value = "Math"
    client_data = {
        "first_name_encr": "John",
        "last_name_encr": "Doe",
        "school": "FirstSchool",
    }
    result = ClientView.model_validate(client_data).model_dump()
    assert result["addr_s_nname"] == ""
    assert result["addr_m_wname"] == ""


@patch("edupsyadmin.api.client_view.logger")
@patch("edupsyadmin.api.client_view._get_subjects")
def test_client_view_invalid_lrst_test_by(mock_get_subjects, mock_logger, mock_config):
    mock_get_subjects.return_value = "Math"
    client_data = {"lrst_last_test_by_encr": "invalid_tester", "school": "FirstSchool"}

    result = ClientView.model_validate(client_data).model_dump()

    assert result["lrst_schpsy"] is None
    mock_logger.error.assert_called()
    args, _ = mock_logger.error.call_args
    assert "Value for lrst_last_test_by must be in" in args[0]


@patch("edupsyadmin.api.client_view._get_subjects")
def test_client_view_current_age(mock_get_subjects, mock_config):
    mock_get_subjects.return_value = "Math"
    with patch.object(
        ClientView,
        "today_date",
        new_callable=PropertyMock,
        return_value=date(2026, 12, 17),
    ):
        with_birthday = ClientView.model_validate(
            {"birthday_encr": date(2010, 5, 1), "school": "FirstSchool"}
        )
        assert with_birthday.current_age == 16  # noqa: PLR2004

        without_birthday = ClientView.model_validate({"school": "FirstSchool"})
        assert without_birthday.current_age is None
