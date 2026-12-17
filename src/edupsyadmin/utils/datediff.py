from datetime import date

from dateutil import relativedelta


def calculate_age(birthday: date | None, on_date: date | None = None) -> int | None:
    """Return full years elapsed between ``birthday`` and ``on_date``.

    Defaults ``on_date`` to today. Returns ``None`` if ``birthday`` is ``None``
    or in the future relative to ``on_date``.
    """
    if birthday is None:
        return None
    target_date = on_date or date.today()
    if birthday > target_date:
        return None
    return relativedelta.relativedelta(target_date, birthday).years


def mydatediff(d1: date, d2: date) -> str:
    """
    Calculate the difference between two dates and return it as a formatted string.

    :param d1: The first date.
    :param d2: The second date.
    :return: A string representing the difference in years, months, and days.
    """
    difference = relativedelta.relativedelta(d2, d1)
    return (
        f"{difference.years} Jahre, {difference.months} Monate "
        f"und {difference.days} Tage"
    )
