import unittest
from datetime import date, datetime, timedelta

from address_book import AddressBook, Birthday, Field, Name, Phone, Record


class TestPhone(unittest.TestCase):

    def test_valid_phone(self):
        phone = Phone("0501234567")
        self.assertEqual(phone.value, "0501234567")

    def test_invalid_phone(self):
        invalid_phones = [
            "123456789",
            "12345678901",
            "12345abc90",
            "12345-7890",
            "12345 7890",
            "12345.6789",
            "12345,6789",
            12345.6789,
            "",
            1234567890,
        ]

        for phone in invalid_phones:
            with self.subTest(phone=phone):
                with self.assertRaises(ValueError):
                    Phone(phone)


class TestBirthday(unittest.TestCase):

    def test_valid_birthday(self):
        for value, expected in [
            ("01.02.2000", datetime(2000, 2, 1)),
            ("29.02.2000", datetime(2000, 2, 29)),
        ]:
            with self.subTest(value=value):
                birthday = Birthday(value)
                self.assertIsInstance(birthday, Field)
                self.assertIsInstance(birthday.value, datetime)
                self.assertEqual(birthday.value, expected)
                self.assertEqual(str(birthday), value)

    def test_invalid_birthday(self):
        invalid_dates = [
            "31.04.2000",
            "01.13.2000",
            "00.02.2000",
            "29.02.2001",
            "1.02.2000",
            "01.2.2000",
            "01.02.00",
            "2000-02-01",
            "01/02/2000",
            " 01.02.2000 ",
            "",
            None,
            20000201,
        ]
        for value in invalid_dates:
            with self.subTest(value=value):
                with self.assertRaisesRegex(
                    ValueError, r"^Invalid date format\. Use DD\.MM\.YYYY$"
                ):
                    Birthday(value)

    def test_today_and_future_birthday(self):
        today = date.today()
        tomorrow = today + timedelta(days=1)
        self.assertEqual(
            Birthday(today.strftime("%d.%m.%Y")).value.date(), today
        )
        with self.assertRaisesRegex(
            ValueError, "Birthday cannot be in the future"
        ):
            Birthday(tomorrow.strftime("%d.%m.%Y"))


class TestRecord(unittest.TestCase):

    def setUp(self):
        self.record = Record("John")

    def test_create_record(self):
        self.assertIsInstance(self.record.name, Name)
        self.assertEqual(self.record.name.value, "John")
        self.assertEqual(self.record.phones, [])
        self.assertIsNone(self.record.birthday)

    def test_invalid_name(self):
        for name in ("", "   ", None, 123):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    Record(name)

    def test_add_phone(self):
        self.record.add_phone("1234567890")
        self.record.add_phone("5555555555")

        self.assertEqual(len(self.record.phones), 2)
        self.assertIsInstance(self.record.phones[0], Phone)
        self.assertEqual(self.record.phones[0].value, "1234567890")
        self.assertEqual(self.record.phones[1].value, "5555555555")

    def test_add_invalid_phone(self):
        with self.assertRaises(ValueError):
            self.record.add_phone("123")

        self.assertEqual(self.record.phones, [])

    def test_find_phone(self):
        self.record.add_phone("1234567890")

        found_phone = self.record.find_phone("1234567890")

        self.assertIsInstance(found_phone, Phone)
        self.assertEqual(found_phone.value, "1234567890")
        self.assertIsNone(self.record.find_phone("5555555555"))

    def test_remove_phone(self):
        self.record.add_phone("1234567890")
        self.record.add_phone("5555555555")
        self.record.remove_phone("1234567890")

        self.assertEqual(len(self.record.phones), 1)
        self.assertEqual(self.record.phones[0].value, "5555555555")

    def test_edit_phone(self):
        self.record.add_phone("1234567890")
        self.record.add_phone("5555555555")
        self.record.edit_phone("1234567890", "1112223333")

        self.assertEqual(self.record.phones[0].value, "1112223333")
        self.assertEqual(self.record.phones[1].value, "5555555555")

    def test_edit_invalid_phone(self):
        self.record.add_phone("1234567890")

        with self.assertRaises(ValueError):
            self.record.edit_phone("1234567890", "123")

        self.assertEqual(self.record.phones[0].value, "1234567890")

    def test_missing_phone(self):
        with self.assertRaises(ValueError):
            self.record.remove_phone("1234567890")

        with self.assertRaises(ValueError):
            self.record.edit_phone("1234567890", "1112223333")

    def test_add_birthday(self):
        self.record.add_birthday("15.06.1995")
        self.assertIsInstance(self.record.birthday, Birthday)
        self.assertEqual(self.record.birthday.value, datetime(1995, 6, 15))

    def test_replace_birthday(self):
        self.record.add_birthday("15.06.1995")
        self.record.add_birthday("16.06.1995")
        self.assertEqual(self.record.birthday.value, datetime(1995, 6, 16))

    def test_invalid_birthday_preserves_data(self):
        with self.assertRaises(ValueError):
            self.record.add_birthday("31.02.2000")
        self.assertIsNone(self.record.birthday)

        self.record.add_birthday("15.06.1995")
        original = self.record.birthday
        with self.assertRaises(ValueError):
            self.record.add_birthday("31.02.2000")
        self.assertIs(self.record.birthday, original)
        self.assertEqual(self.record.birthday.value, datetime(1995, 6, 15))

        tomorrow = date.today() + timedelta(days=1)
        with self.assertRaisesRegex(
            ValueError, "Birthday cannot be in the future"
        ):
            self.record.add_birthday(tomorrow.strftime("%d.%m.%Y"))
        self.assertIs(self.record.birthday, original)

    def test_string_representation(self):
        self.record.add_phone("1234567890")
        self.record.add_phone("5555555555")

        self.assertEqual(
            str(self.record),
            "Contact name: John, phones: 1234567890; 5555555555, "
            "birthday: not set",
        )

        self.record.add_birthday("15.06.1995")
        self.assertEqual(
            str(self.record),
            "Contact name: John, phones: 1234567890; 5555555555, "
            "birthday: 15.06.1995",
        )

    def test_string_representation_without_optional_data(self):
        self.assertEqual(
            str(self.record),
            "Contact name: John, phones: not set, birthday: not set",
        )


class TestAddressBook(unittest.TestCase):

    def setUp(self):
        self.book = AddressBook()
        self.record = Record("John")

    def test_add_record(self):
        self.book.add_record(self.record)

        self.assertEqual(self.book.data["John"], self.record)

    def test_find_record(self):
        self.book.add_record(self.record)

        self.assertIs(self.book.find("John"), self.record)
        self.assertIsNone(self.book.find("Jane"))

    def test_delete_record(self):
        self.book.add_record(self.record)
        self.book.delete("John")

        self.assertNotIn("John", self.book.data)

    def test_delete_missing_record(self):
        with self.assertRaises(KeyError):
            self.book.delete("Jane")


class TestUpcomingBirthdays(unittest.TestCase):

    def setUp(self):
        self.book = AddressBook()
        self.today = date(2026, 11, 30)  # Monday

    def add_contact(self, name, birthday=None):
        record = Record(name)
        if birthday is not None:
            record.add_birthday(birthday)
        self.book.add_record(record)
        return record

    def test_empty_address_book(self):
        self.assertEqual(self.book.get_upcoming_birthdays(self.today), [])
        self.assertEqual(self.book.get_upcoming_birthdays(), [])

    def test_contacts_without_upcoming_birthdays(self):
        self.add_contact("No birthday")
        self.add_contact("Past", "27.11.1990")
        self.add_contact("Later", "07.12.1990")
        self.assertEqual(self.book.get_upcoming_birthdays(self.today), [])

    def test_seven_day_window(self):
        # Tuesday through Monday: both endpoints are weekdays.
        today = date(2026, 12, 1)
        self.add_contact("Before", "30.11.1990")
        self.add_contact("Today", "01.12.1990")
        self.add_contact("Last day", "07.12.1990")
        self.add_contact("Outside", "08.12.1990")
        self.assertEqual(
            self.book.get_upcoming_birthdays(today),
            [
                {"name": "Today", "congratulation_date": "01.12.2026"},
                {"name": "Last day", "congratulation_date": "07.12.2026"},
            ],
        )

    def test_weekend_birthdays(self):
        # Both birthdays are inside the window; Monday is outside it.
        self.add_contact("Saturday", "05.12.1990")
        self.add_contact("Sunday", "06.12.1990")
        self.assertEqual(
            self.book.get_upcoming_birthdays(self.today),
            [
                {"name": "Saturday", "congratulation_date": "07.12.2026"},
                {"name": "Sunday", "congratulation_date": "07.12.2026"},
            ],
        )

    def test_pending_weekend_greetings(self):
        self.add_contact("Saturday", "28.11.1990")
        self.add_contact("Sunday", "29.11.1990")
        self.add_contact("Friday", "27.11.1990")
        expected = [
            {"name": "Saturday", "congratulation_date": "30.11.2026"},
            {"name": "Sunday", "congratulation_date": "30.11.2026"},
        ]
        for today in (date(2026, 11, 29), date(2026, 11, 30)):
            with self.subTest(today=today):
                self.assertEqual(
                    self.book.get_upcoming_birthdays(today), expected
                )
        self.assertEqual(
            self.book.get_upcoming_birthdays(date(2026, 12, 1)), []
        )

    def test_pending_greeting_across_year_boundary(self):
        self.add_contact("Saturday", "31.12.1990")
        self.add_contact("Sunday", "01.01.1990")
        self.assertEqual(
            self.book.get_upcoming_birthdays(date(2023, 1, 2)),
            [
                {"name": "Saturday", "congratulation_date": "02.01.2023"},
                {"name": "Sunday", "congratulation_date": "02.01.2023"},
            ],
        )

    def test_year_transition_and_sorting(self):
        today = date(2026, 12, 28)
        self.add_contact("January", "01.01.1990")
        self.add_contact("Weekend", "02.01.1990")
        self.add_contact("December", "31.12.1990")
        self.assertEqual(
            self.book.get_upcoming_birthdays(today),
            [
                {"name": "December", "congratulation_date": "31.12.2026"},
                {"name": "January", "congratulation_date": "01.01.2027"},
                {"name": "Weekend", "congratulation_date": "04.01.2027"},
            ],
        )

    def test_leap_day_birthday(self):
        record = self.add_contact("Leap", "29.02.2000")
        cases = [
            (date(2025, 2, 24), "28.02.2025"),
            (date(2027, 2, 24), "01.03.2027"),
            (date(2028, 2, 24), "29.02.2028"),
        ]
        for today, expected in cases:
            with self.subTest(today=today):
                self.assertEqual(
                    self.book.get_upcoming_birthdays(today),
                    [{"name": "Leap", "congratulation_date": expected}],
                )
        self.assertEqual(record.birthday.value, datetime(2000, 2, 29))

    def test_birthdays_with_same_congratulation_date(self):
        self.add_contact("Zoe", "02.12.1990")
        self.add_contact("Alice", "02.12.1995")
        self.assertEqual(
            self.book.get_upcoming_birthdays(self.today),
            [
                {"name": "Alice", "congratulation_date": "02.12.2026"},
                {"name": "Zoe", "congratulation_date": "02.12.2026"},
            ],
        )

    def test_search_does_not_change_records(self):
        record = self.add_contact("John", "05.12.1995")
        record.add_phone("0501234567")
        original_birthday = record.birthday
        expected = [{"name": "John", "congratulation_date": "07.12.2026"}]
        self.assertEqual(
            self.book.get_upcoming_birthdays(self.today), expected
        )
        self.assertEqual(
            self.book.get_upcoming_birthdays(self.today), expected
        )
        self.assertIs(self.book.find("John"), record)
        self.assertIs(record.birthday, original_birthday)
        self.assertEqual(record.birthday.value, datetime(1995, 12, 5))
        self.assertEqual(
            [phone.value for phone in record.phones], ["0501234567"]
        )
        self.assertEqual(len(self.book), 1)


if __name__ == "__main__":
    unittest.main()
