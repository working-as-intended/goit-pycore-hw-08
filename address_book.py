from collections import UserDict
from datetime import date, datetime, timedelta


class Field:
    """Base class for contact fields."""

    def __init__(self, value):
        self.value = value

    def __str__(self):
        return str(self.value)


class Name(Field):
    """Store a contact name."""

    def __init__(self, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Contact name cannot be empty.")

        super().__init__(value)


class Phone(Field):
    """Store and validate a phone number."""

    def __init__(self, value):
        if (
            not isinstance(value, str)
            or len(value) != 10
            or not value.isdecimal()
        ):
            raise ValueError("Phone number must contain exactly 10 digits.")

        super().__init__(value)


class Birthday(Field):
    """Store and validate a birthday in DD.MM.YYYY format."""

    def __init__(self, value):
        try:
            if not isinstance(value, str):
                raise ValueError

            super().__init__(datetime.strptime(value, "%d.%m.%Y"))

            if str(self) != value:
                raise ValueError
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY") from None

        if self.value.date() > date.today():
            raise ValueError("Birthday cannot be in the future.")

    def __str__(self):
        return (
            f"{self.value.day:02d}.{self.value.month:02d}."
            f"{self.value.year:04d}"
        )


class Record:
    """Store a contact name, phone numbers and an optional birthday."""

    def __init__(self, name):
        self.name = Name(name)
        self.phones = []
        self.birthday = None

    def add_phone(self, phone):
        self.phones.append(Phone(phone))

    def remove_phone(self, phone):
        found_phone = self.find_phone(phone)

        if found_phone is None:
            raise ValueError("Phone number not found.")

        self.phones.remove(found_phone)

    def edit_phone(self, old_phone, new_phone):
        found_phone = self.find_phone(old_phone)

        if found_phone is None:
            raise ValueError("Phone number not found.")

        index = self.phones.index(found_phone)
        self.phones[index] = Phone(new_phone)

    def find_phone(self, phone):
        for saved_phone in self.phones:
            if saved_phone.value == phone:
                return saved_phone

        return None

    def add_birthday(self, birthday):
        self.birthday = Birthday(birthday)

    def __str__(self):
        phones = "; ".join(p.value for p in self.phones) or "not set"
        birthday = (
            str(self.birthday) if self.birthday is not None else "not set"
        )
        return (
            f"Contact name: {self.name.value}, phones: {phones}, "
            f"birthday: {birthday}"
        )


class AddressBook(UserDict):
    """Store and manage contact records."""

    def add_record(self, record):
        self.data[record.name.value] = record

    def find(self, name):
        return self.data.get(name)

    def delete(self, name):
        del self.data[name]

    def get_upcoming_birthdays(self, today=None):
        """Return birthdays in the next seven days and pending greetings.

        Weekend birthdays are moved to Monday. In non-leap years,
        February 29 birthdays are celebrated on February 28.
        """
        if today is None:
            today = date.today()

        # Include recent weekend birthdays with greetings still due.
        start = today - timedelta(days=2)
        end = today + timedelta(days=6)
        upcoming = []

        for record in self.data.values():
            if record.birthday is None:
                continue

            birthday = record.birthday.value.date()

            for year in range(start.year, end.year + 1):
                try:
                    birthday_this_year = birthday.replace(year=year)
                except ValueError:
                    birthday_this_year = date(year, 2, 28)

                if not start <= birthday_this_year <= end:
                    continue

                congratulation_date = birthday_this_year
                if congratulation_date.weekday() >= 5:
                    congratulation_date += timedelta(
                        days=7 - congratulation_date.weekday()
                    )

                if congratulation_date >= today:
                    upcoming.append((congratulation_date, record.name.value))

        upcoming.sort()

        return [
            {"name": name, "congratulation_date": day.strftime("%d.%m.%Y")}
            for day, name in upcoming
        ]
