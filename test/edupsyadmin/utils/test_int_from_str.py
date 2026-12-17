import pytest

from edupsyadmin.utils.int_from_str import extract_number


@pytest.mark.parametrize(
    "input_string, expected",
    [
        ("5a", 5),
        ("E10b", 10),
        ("Vorklasse", None),
        ("", None),
        ("12", 12),
    ],
)
def test_extract_number(input_string, expected):
    """Test extract_number with various inputs."""
    assert extract_number(input_string) == expected


@pytest.mark.parametrize("input_string", ["G8 5a", "2026/5", "10-2"])
def test_extract_number_ambiguous_raises(input_string):
    """Multiple digit groups in a class name must raise ValueError."""
    with pytest.raises(ValueError, match="Multiple numbers found"):
        extract_number(input_string)
