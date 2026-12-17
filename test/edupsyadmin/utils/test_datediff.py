import unittest
from datetime import date, datetime

from edupsyadmin.utils.datediff import calculate_age, mydatediff


class DatediffTest(unittest.TestCase):
    def test_calculate_age(self):
        self.assertIsNone(calculate_age(None, date(2026, 12, 17)))
        self.assertIsNone(calculate_age(date(2027, 1, 1), date(2026, 12, 17)))
        self.assertEqual(calculate_age(date(2010, 12, 17), date(2026, 12, 17)), 16)
        self.assertEqual(calculate_age(date(2010, 12, 18), date(2026, 12, 17)), 15)

    def test_mydatediff(self):
        date1 = datetime(2020, 1, 1)
        date2 = datetime(2021, 1, 1)
        result = mydatediff(date1, date2)
        self.assertEqual(result, "1 Jahre, 0 Monate und 0 Tage")

        date1 = datetime(2020, 1, 1)
        date2 = datetime(2020, 6, 1)
        result = mydatediff(date1, date2)
        self.assertEqual(result, "0 Jahre, 5 Monate und 0 Tage")

        date1 = datetime(2020, 1, 1)
        date2 = datetime(2019, 6, 1)
        result = mydatediff(date1, date2)
        self.assertEqual(result, "0 Jahre, -7 Monate und 0 Tage")

        date1 = datetime(2020, 1, 1)
        date2 = datetime(2020, 1, 3)
        result = mydatediff(date1, date2)
        self.assertEqual(result, "0 Jahre, 0 Monate und 2 Tage")


if __name__ == "__main__":
    unittest.main()
