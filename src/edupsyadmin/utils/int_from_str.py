import re


def extract_number(s: str) -> int | None:
    """Extract a single integer from ``s``, or ``None`` if no digits are present.

    Raises ``ValueError`` if ``s`` contains multiple digit sequences so
    ambiguous inputs like ``"G8 5a"`` or ``"2026/5"`` are not silently guessed.
    """
    matches = re.findall(r"\d+", s)
    if not matches:
        return None
    if len(matches) > 1:
        raise ValueError(
            f"Multiple numbers found in {s!r}; "
            "cannot unambiguously extract a single number"
        )
    return int(matches[0])
