import io
import pickle
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from address_book import AddressBook, Record
from main import (
    add_birthday,
    add_contact,
    birthdays,
    change_contact,
    handle_command,
    main,
    parse_input,
    show_all,
    show_birthday,
    show_phone,
)


class TestAssistantBot(unittest.TestCase):
    def setUp(self):
        self.book = AddressBook()

    def add_john(self):
        add_contact(["John", "0501234567"], self.book)
        return self.book.find("John")

    def test_parse_input(self):
        cases = [
            ("  ADD John 0501234567  ", ("add", ["John", "0501234567"])),
            ("SHOW-BIRTHDAY JOHN", ("show-birthday", ["JOHN"])),
            ("", ("", [])),
            ("   ", ("", [])),
        ]
        for user_input, expected in cases:
            with self.subTest(user_input=user_input):
                self.assertEqual(parse_input(user_input), expected)

    def test_add_new_contact(self):
        self.assertEqual(
            add_contact(["john", "0501234567"], self.book), "Contact added."
        )
        record = self.book.find("John")
        self.assertIsInstance(record, Record)
        self.assertEqual([p.value for p in record.phones], ["0501234567"])

    def test_add_phone_to_existing_contact(self):
        record = self.add_john()
        record.add_birthday("15.06.1995")
        self.assertEqual(
            add_contact(["JOHN", "0987654321"], self.book), "Contact updated."
        )
        self.assertEqual(len(self.book), 1)
        self.assertIs(self.book.find("John"), record)
        self.assertEqual(
            [p.value for p in record.phones], ["0501234567", "0987654321"]
        )
        self.assertEqual(str(record.birthday), "15.06.1995")

    def test_invalid_phone_does_not_create_contact(self):
        self.assertEqual(
            add_contact(["John", "123"], self.book),
            "Phone number must contain exactly 10 digits.",
        )
        self.assertEqual(len(self.book), 0)

    def test_invalid_phone_does_not_change_existing_contact(self):
        record = self.add_john()
        self.assertEqual(
            add_contact(["John", "123"], self.book),
            "Phone number must contain exactly 10 digits.",
        )
        self.assertEqual([p.value for p in record.phones], ["0501234567"])

    def test_change_phone(self):
        record = self.add_john()
        record.add_phone("0987654321")
        record.add_birthday("15.06.1995")
        self.assertEqual(
            change_contact(["JOHN", "0501234567", "0671234567"], self.book),
            "Contact updated.",
        )
        self.assertEqual(
            [p.value for p in record.phones], ["0671234567", "0987654321"]
        )
        self.assertEqual(str(record.birthday), "15.06.1995")

    def test_change_phone_errors(self):
        record = self.add_john()
        cases = [
            (["John", "1111111111", "0671234567"], "Phone number not found."),
            (["John", "0501234567", "123"],
             "Phone number must contain exactly 10 digits."),
        ]
        for args, expected in cases:
            with self.subTest(args=args):
                self.assertEqual(change_contact(args, self.book), expected)
                self.assertEqual(
                    [p.value for p in record.phones], ["0501234567"]
                )

    def test_show_phone(self):
        record = self.add_john()
        self.assertEqual(show_phone(["john"], self.book), "0501234567")
        record.add_phone("0987654321")
        self.assertEqual(
            show_phone(["JOHN"], self.book), "0501234567; 0987654321"
        )

    def test_show_phone_without_numbers(self):
        self.book.add_record(Record("John"))
        self.assertEqual(
            show_phone(["John"], self.book), "No phone numbers found."
        )

    def test_show_all(self):
        self.assertEqual(show_all(self.book), "No contacts found.")
        record = self.add_john()
        record.add_birthday("15.06.1995")
        add_contact(["Alice", "0987654321"], self.book)
        self.assertEqual(
            show_all(self.book),
            "Contact name: John, phones: 0501234567, birthday: 15.06.1995\n"
            "Contact name: Alice, phones: 0987654321, birthday: not set",
        )

    def test_add_and_update_birthday(self):
        record = self.add_john()
        self.assertEqual(
            add_birthday(["John", "15.06.1995"], self.book), "Birthday added."
        )
        self.assertEqual(str(record.birthday), "15.06.1995")
        self.assertEqual(
            add_birthday(["JOHN", "20.06.1995"], self.book),
            "Birthday updated.",
        )
        self.assertEqual(str(record.birthday), "20.06.1995")
        self.assertEqual([p.value for p in record.phones], ["0501234567"])

    def test_invalid_birthday_preserves_data(self):
        record = self.add_john()
        record.add_birthday("15.06.1995")
        tomorrow = (date.today() + timedelta(days=1)).strftime("%d.%m.%Y")
        cases = [
            ("31.02.2000", "Invalid date format. Use DD.MM.YYYY"),
            (tomorrow, "Birthday cannot be in the future."),
        ]
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(
                    add_birthday(["John", value], self.book), expected
                )
                self.assertEqual(str(record.birthday), "15.06.1995")

    def test_show_birthday(self):
        record = self.add_john()
        self.assertEqual(
            show_birthday(["John"], self.book), "Birthday is not set."
        )
        record.add_birthday("15.06.1995")
        self.assertEqual(show_birthday(["john"], self.book), "15.06.1995")

    def test_missing_contact(self):
        cases = [
            (change_contact, ["Alice", "0501234567", "0987654321"]),
            (show_phone, ["Alice"]),
            (add_birthday, ["Alice", "15.06.1995"]),
            (show_birthday, ["Alice"]),
        ]
        for handler, args in cases:
            with self.subTest(handler=handler.__name__):
                self.assertEqual(
                    handler(args, self.book), "Contact not found."
                )
        self.assertEqual(len(self.book), 0)

    def test_no_upcoming_birthdays(self):
        self.assertEqual(birthdays([], self.book), "No upcoming birthdays.")
        self.add_john()
        self.assertEqual(birthdays([], self.book), "No upcoming birthdays.")

    def test_upcoming_birthdays_with_current_date(self):
        today = date.today()
        for name in ("John", "Alice"):
            add_contact([name, "0501234567"], self.book)
            self.book.find(name).add_birthday(today.strftime("%d.%m.2000"))

        # Both contacts have a birthday today, including on weekends.
        shift = {5: 2, 6: 1}.get(today.weekday(), 0)
        expected = (today + timedelta(days=shift)).strftime("%d.%m.%Y")
        self.assertEqual(
            birthdays([], self.book),
            f"Upcoming birthday greetings:\n"
            f"Alice: {expected}\nJohn: {expected}",
        )

    def test_invalid_argument_counts(self):
        cases = [
            ("add", ["John", "0501234567"], "Usage: add [name] [phone]"),
            ("change", ["John", "0501234567", "0987654321"],
             "Usage: change [name] [old phone] [new phone]"),
            ("phone", ["John"], "Usage: phone [name]"),
            ("add-birthday", ["John", "15.06.1995"],
             "Usage: add-birthday [name] [DD.MM.YYYY]"),
            ("show-birthday", ["John"], "Usage: show-birthday [name]"),
        ]
        record = self.add_john()
        for command, args, expected in cases:
            for invalid in ([], args[:-1], args + ["extra"]):
                with self.subTest(command=command, args=invalid):
                    self.assertEqual(
                        handle_command(command, invalid, self.book), expected
                    )
        self.assertEqual(len(self.book), 1)
        self.assertEqual([p.value for p in record.phones], ["0501234567"])
        self.assertIsNone(record.birthday)

    def test_no_argument_commands_reject_extra_arguments(self):
        for command in ("hello", "all", "birthdays", "close", "exit"):
            with self.subTest(command=command):
                self.assertEqual(
                    handle_command(command, ["extra"], self.book),
                    f"Usage: {command}",
                )

    def test_unknown_and_empty_commands(self):
        for command in ("unknown", ""):
            with self.subTest(command=command):
                self.assertEqual(
                    handle_command(command, [], self.book), "Invalid command."
                )

    def test_command_routing(self):
        cases = [
            ("hello", [], "How can I help you?"),
            ("add", ["John", "0501234567"], "Contact added."),
            ("change", ["John", "0501234567", "0987654321"],
             "Contact updated."),
            ("phone", ["John"], "0987654321"),
            ("birthdays", [], "No upcoming birthdays."),
            ("add-birthday", ["John", "15.06.1995"], "Birthday added."),
            ("show-birthday", ["John"], "15.06.1995"),
            ("all", [],
             "Contact name: John, phones: 0987654321, birthday: 15.06.1995"),
        ]
        for command, args, expected in cases:
            with self.subTest(command=command):
                self.assertEqual(
                    handle_command(command, args, self.book), expected
                )


class TestBotCLI(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = directory.name

    def run_bot(self, commands):
        script = Path(__file__).resolve().parent.parent / "main.py"
        return subprocess.run(
            [sys.executable, str(script)],
            input="\n".join(commands) + ("\n" if commands else ""),
            capture_output=True,
            text=True,
            timeout=5,
            cwd=self.directory,
        )

    def test_bot_continues_after_errors(self):
        result = self.run_bot([
            "  HELLO  ", "", "add John 123", "all", "add John 0501234567",
            "phone john", "add-birthday John 31.02.2000",
            "add-birthday John 15.06.1995", "show-birthday JOHN", "exit extra",
            "all", "exit",
        ])
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        expected = [
            "Welcome to the assistant bot!", "How can I help you?",
            "Invalid command.", "Phone number must contain exactly 10 digits.",
            "No contacts found.", "Contact added.",
            "Enter a command: 0501234567",
            "Invalid date format. Use DD.MM.YYYY",
            "Birthday added.", "Enter a command: 15.06.1995", "Usage: exit",
            "Contact name: John, phones: 0501234567, birthday: 15.06.1995",
            "Good bye!",
        ]
        position = 0
        for message in expected:
            found = result.stdout.find(message, position)
            self.assertNotEqual(found, -1, message)
            position = found + len(message)

    def test_eof(self):
        result = self.run_bot([])
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        self.assertIn("Good bye!", result.stdout)

    def test_close_and_exit(self):
        for command in ("close", "EXIT"):
            with self.subTest(command=command):
                result = self.run_bot([command, "hello"])
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stderr, "")
                self.assertIn("Good bye!", result.stdout)
                self.assertNotIn("How can I help you?", result.stdout)

    def test_data_persists_across_sessions(self):
        first = self.run_bot([
            "add John 0501234567", "add John 0987654321",
            "add-birthday John 15.06.1995", "add Alice 0671234567", "exit",
        ])
        self.assertEqual(first.returncode, 0)
        self.assertEqual(first.stderr, "")
        self.assertTrue((Path(self.directory) / "addressbook.pkl").is_file())

        second = self.run_bot([
            "all", "phone John", "show-birthday John", "close",
        ])
        self.assertEqual(second.returncode, 0)
        self.assertEqual(second.stderr, "")
        self.assertIn(
            "Contact name: John, phones: 0501234567; 0987654321, "
            "birthday: 15.06.1995", second.stdout,
        )
        self.assertIn(
            "Contact name: Alice, phones: 0671234567, birthday: not set",
            second.stdout,
        )
        self.assertIn("Enter a command: 0501234567; 0987654321", second.stdout)
        self.assertIn("Enter a command: 15.06.1995", second.stdout)

    def test_updated_data_persists(self):
        first = self.run_bot(["add John 0501234567", "exit"])
        self.assertEqual(first.returncode, 0)
        second = self.run_bot([
            "change John 0501234567 0671234567",
            "add-birthday John 15.06.1995", "close",
        ])
        self.assertEqual(second.returncode, 0)
        self.assertEqual(second.stderr, "")
        self.assertIn("Contact updated.", second.stdout)
        third = self.run_bot(["all", "exit"])
        self.assertEqual(third.returncode, 0)
        self.assertEqual(third.stderr, "")
        self.assertIn(
            "Contact name: John, phones: 0671234567, birthday: 15.06.1995",
            third.stdout,
        )
        self.assertNotIn("0501234567", third.stdout)

    def test_eof_saves_data(self):
        first = self.run_bot(["add John 0501234567"])
        self.assertEqual(first.returncode, 0)
        self.assertEqual(first.stderr, "")
        second = self.run_bot(["phone John", "exit"])
        self.assertEqual(second.returncode, 0)
        self.assertIn("Enter a command: 0501234567", second.stdout)

    def test_invalid_file_is_not_overwritten(self):
        path = Path(self.directory) / "addressbook.pkl"
        invalid_files = (b"", b"not a pickle", pickle.dumps([]))
        for content in invalid_files:
            with self.subTest(content=content):
                path.write_bytes(content)
                result = self.run_bot(["exit"])
                self.assertEqual(result.returncode, 1)
                self.assertIn("Could not load address book:", result.stderr)
                self.assertNotIn("Good bye!", result.stdout)
                self.assertEqual(path.read_bytes(), content)

    def test_directory_instead_of_file(self):
        path = Path(self.directory) / "addressbook.pkl"
        path.mkdir()
        result = self.run_bot(["exit"])
        self.assertEqual(result.returncode, 1)
        self.assertIn("Could not load address book:", result.stderr)
        self.assertTrue(path.is_dir())


class TestBotLifecycle(unittest.TestCase):
    def test_keyboard_interrupt_saves_data(self):
        book = AddressBook()
        output = io.StringIO()
        with patch("main.load_data", return_value=book), \
                patch("builtins.input", side_effect=[
                    "add John 0501234567", KeyboardInterrupt,
                ]), patch("main.save_data") as save, \
                patch("sys.stdout", output):
            result = main()

        self.assertEqual(result, 0)
        save.assert_called_once_with(book)
        self.assertEqual(book.find("John").phones[0].value, "0501234567")
        self.assertIn("Good bye!", output.getvalue())

    def test_save_error_is_reported(self):
        for error in (
            OSError("Disk full"), ValueError("Serialization failed")
        ):
            with self.subTest(error=error):
                output = io.StringIO()
                errors = io.StringIO()
                with patch("main.load_data", return_value=AddressBook()), \
                        patch("builtins.input", return_value="exit"), \
                        patch("main.save_data", side_effect=error), \
                        patch("sys.stdout", output), \
                        patch("sys.stderr", errors):
                    result = main()

                self.assertEqual(result, 1)
                self.assertIn(
                    "Could not save address book:", errors.getvalue()
                )
                self.assertIn(str(error), errors.getvalue())
                self.assertNotIn("Good bye!", output.getvalue())


if __name__ == "__main__":
    unittest.main()
