import pickle
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from address_book import AddressBook, Birthday, Name, Phone, Record
from storage import load_data, save_data


class TestStorage(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "addressbook.pkl"
        self.book = AddressBook()
        john = Record("John")
        john.add_phone("0501234567")
        john.add_phone("0987654321")
        john.add_birthday("15.06.1995")
        self.book.add_record(john)
        self.book.add_record(Record("Alice"))

    def test_missing_file(self):
        book = load_data(self.path)
        self.assertIsInstance(book, AddressBook)
        self.assertEqual(len(book), 0)
        self.assertFalse(self.path.exists())

    def test_save_and_load_empty_book(self):
        save_data(AddressBook(), self.path)
        self.assertTrue(self.path.is_file())
        restored = load_data(self.path)
        self.assertIsInstance(restored, AddressBook)
        self.assertEqual(len(restored), 0)

    def test_save_and_restore_all_data_and_types(self):
        save_data(self.book, self.path)
        restored = load_data(str(self.path))
        self.assertIsInstance(restored, AddressBook)
        self.assertIsNot(restored, self.book)
        self.assertEqual(set(restored), {"John", "Alice"})

        john = restored.find("John")
        self.assertIsInstance(john, Record)
        self.assertIsInstance(john.name, Name)
        self.assertEqual(john.name.value, "John")
        self.assertEqual(
            [phone.value for phone in john.phones],
            ["0501234567", "0987654321"],
        )
        for phone in john.phones:
            self.assertIsInstance(phone, Phone)
        self.assertIsInstance(john.birthday, Birthday)
        self.assertEqual(john.birthday.value, datetime(1995, 6, 15))
        alice = restored.find("Alice")
        self.assertIsInstance(alice, Record)
        self.assertEqual(alice.name.value, "Alice")
        self.assertEqual(alice.phones, [])
        self.assertIsNone(alice.birthday)

    def test_file_uses_pickle(self):
        save_data(self.book, self.path)
        with self.path.open("rb") as file:
            restored = pickle.load(file)
        self.assertIsInstance(restored, AddressBook)
        self.assertEqual(len(restored), 2)

    def test_load_existing_pickle_file(self):
        with self.path.open("wb") as file:
            pickle.dump(self.book, file)
        restored = load_data(self.path)
        self.assertEqual(restored.find("John").phones[0].value, "0501234567")

    def test_save_updated_book(self):
        save_data(self.book, self.path)
        restored = load_data(self.path)
        restored.find("John").edit_phone("0501234567", "0671234567")
        restored.find("John").add_birthday("20.06.1995")
        restored.delete("Alice")
        save_data(restored, self.path)

        updated = load_data(self.path)
        self.assertEqual(set(updated), {"John"})
        self.assertEqual(
            [phone.value for phone in updated.find("John").phones],
            ["0671234567", "0987654321"],
        )
        self.assertEqual(str(updated.find("John").birthday), "20.06.1995")

    def test_save_empty_book_over_existing_data(self):
        save_data(self.book, self.path)
        save_data(AddressBook(), self.path)
        self.assertEqual(len(load_data(self.path)), 0)

    def test_empty_and_corrupted_files(self):
        for content in (b"", b"not a pickle", b"\x80\x05"):
            with self.subTest(content=content):
                self.path.write_bytes(content)
                with self.assertRaisesRegex(
                    ValueError, "Invalid or incompatible"
                ):
                    load_data(self.path)
                self.assertEqual(self.path.read_bytes(), content)

    def test_unexpected_object_type(self):
        with self.path.open("wb") as file:
            pickle.dump({"John": "0501234567"}, file)
        with self.assertRaisesRegex(
            ValueError, "does not contain an address book"
        ):
            load_data(self.path)

    def test_read_error(self):
        with patch(
            "builtins.open", side_effect=PermissionError("Access denied")
        ):
            with self.assertRaises(PermissionError):
                load_data(self.path)

    def test_missing_parent_directory(self):
        path = self.path.parent / "missing" / "addressbook.pkl"
        with self.assertRaises(FileNotFoundError):
            save_data(self.book, path)
        self.assertFalse(path.exists())

    def test_successful_save_removes_temporary_file(self):
        save_data(self.book, self.path)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_failed_serialization_preserves_previous_file(self):
        save_data(self.book, self.path)
        original = self.path.read_bytes()

        def fail_after_partial_write(book, file, **kwargs):
            file.write(b"partial data")
            raise pickle.PicklingError("Serialization failed")

        with patch(
            "storage.pickle.dump", side_effect=fail_after_partial_write
        ):
            with self.assertRaisesRegex(ValueError, "Unable to serialize"):
                save_data(AddressBook(), self.path)

        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(len(load_data(self.path)), 2)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_failed_replace_preserves_previous_file(self):
        save_data(self.book, self.path)
        original = self.path.read_bytes()

        with patch(
            "storage.os.replace", side_effect=PermissionError("Denied")
        ):
            with self.assertRaises(PermissionError):
                save_data(AddressBook(), self.path)

        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(len(load_data(self.path)), 2)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])


if __name__ == "__main__":
    unittest.main()
