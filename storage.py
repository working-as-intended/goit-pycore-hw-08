import os
import pickle
from pathlib import Path
from tempfile import NamedTemporaryFile

from address_book import AddressBook


def save_data(book, filename="addressbook.pkl"):
    """Save the address book without overwriting a valid file on failure."""
    path = Path(filename)
    temporary_path = None

    try:
        with NamedTemporaryFile(
            mode="wb", dir=path.parent, delete=False
        ) as file:
            temporary_path = Path(file.name)
            pickle.dump(book, file, protocol=pickle.HIGHEST_PROTOCOL)

        os.replace(temporary_path, path)

    except (
        pickle.PickleError,
        AttributeError,
        TypeError,
        RecursionError,
    ) as error:
        raise ValueError("Unable to serialize the address book.") from error

    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def load_data(filename="addressbook.pkl"):
    """Restore a trusted address book or create one if the file is missing."""
    try:
        file = open(filename, "rb")
    except FileNotFoundError:
        return AddressBook()

    with file:
        try:
            book = pickle.load(file)
        except (
            pickle.PickleError,
            EOFError,
            AttributeError,
            ImportError,
            IndexError,
            ValueError,
            TypeError,
            OverflowError,
        ) as error:
            raise ValueError(
                "Invalid or incompatible address book file."
            ) from error

    if not isinstance(book, AddressBook):
        raise ValueError("The file does not contain an address book.")

    return book
