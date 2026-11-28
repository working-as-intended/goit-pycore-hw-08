# Python Address Book Assistant — Persistent Storage

Homework #12 | Python Programming: Fundamentals and Best Practices

This project extends the address book assistant developed in previous homework assignments by adding persistent storage with Python's `pickle` module. The application saves the complete address book when a session ends normally and restores it when the next session starts.

## Features

- Add contacts and multiple phone numbers, update existing numbers, and display contact information.
- Add or update birthdays and list upcoming birthday greetings, including weekend adjustments.
- Validate phone numbers and birthday dates and handle invalid commands.
- Automatically save and restore contact names, phone numbers, birthdays, and their Python object types.
- Protect previously saved data from failed serialization or file replacement using a temporary file.
- Report file loading and saving errors without silently replacing an invalid file with an empty address book.

## Requirements

Python 3.14.8 was used for local development and testing. The application uses only the Python standard library; no external dependencies are required.

## Getting started

Run the following commands from a terminal:

```bash
git clone https://github.com/working-as-intended/goit-pycore-hw-08.git
cd goit-pycore-hw-08
python3 main.py
```

If you downloaded the ZIP archive instead, extract it, open the project directory, and run `python3 main.py` there.

## Commands

| Command | Description |
| --- | --- |
| `hello` | Display a greeting. |
| `add [name] [phone]` | Add a contact or append a phone number to an existing contact. |
| `change [name] [old phone] [new phone]` | Replace an existing phone number. |
| `phone [name]` | Display all phone numbers for a contact. |
| `all` | Display all contacts. |
| `add-birthday [name] [DD.MM.YYYY]` | Add or update a birthday. |
| `show-birthday [name]` | Display a contact's birthday. |
| `birthdays` | List upcoming birthday greetings. |
| `close` or `exit` | Save the address book and exit. |

Phone numbers must contain exactly 10 decimal digits. Birthdays must use the `DD.MM.YYYY` format and cannot be in the future. Contact names in CLI commands must be single tokens (without spaces). Commands are case-insensitive, and contact names are normalized with `capitalize()`.

### Example: saving and restoring data

Start the application and enter:

```text
add John 0501234567
add John 0987654321
add-birthday John 15.06.1995
exit
```

Start the application again with `python3 main.py`, using the same working directory, and enter `all`. The restored contact is displayed:

```text
Contact name: John, phones: 0501234567; 0987654321, birthday: 15.06.1995
```

## Project structure

```text
goit-pycore-hw-08/
├── .gitignore
├── README.md
├── address_book.py
├── main.py
├── storage.py
└── tests/
    ├── test_address_book.py
    ├── test_main.py
    └── test_storage.py
```

- `address_book.py` — contact fields, records, address book, and birthday calculations.
- `main.py` — command parsing, command handlers, and the application lifecycle.
- `storage.py` — serialization and deserialization, atomic file replacement, and loaded-object type checking.
- `tests/` — unit, integration, and regression tests.

## Persistence design

On startup, `load_data()` reads `addressbook.pkl` from the current working directory. If the file does not exist, it returns a new `AddressBook`. If loading fails or the restored object is not an `AddressBook`, the application reports the error and exits without overwriting the file.

On `exit`, `close`, or EOF/KeyboardInterrupt during command input, the application leaves the command loop and calls `save_data()`. Successful completion returns exit code `0`; handled loading or saving errors return `1` and are reported to standard error.

### Technical decisions

- **Pickle:** `pickle.dump()` and `pickle.load()` preserve the complete object graph, including custom classes and `datetime` values, without manual conversion to dictionaries or strings. `pickle.HIGHEST_PROTOCOL` uses the highest protocol supported by the running interpreter.
- **Separate storage module:** File operations are kept separate from the domain model and CLI, making them easier to test and maintain.
- **Atomic saving:** The new state is serialized into a temporary file in the destination directory. After successful writing and closing, `os.replace()` replaces the original file. A failed write or replacement does not truncate the previous file. A `finally` block attempts to remove the temporary file. This protects against partial overwrites but does not guarantee durability after power loss.
- **Explicit error handling:** A missing file is distinguished from invalid or unreadable data. A loaded-object type check prevents the application from accepting an unrelated object as the address book. This is not a security check against malicious pickle data.
- **Test isolation:** Temporary directories keep tests independent and prevent changes to the user's address book. Mocking is used to simulate selected file operation failures.

## Algorithmic complexity

Let `n` be the number of contacts, `p` the total number of phone numbers, and `k` the number of upcoming birthday greetings. Assuming bounded field lengths:

| Operation | Time complexity |
| --- | --- |
| Save the address book | O(n + p) |
| Load the address book | O(n + p) |
| Check the loaded object's type | O(1) |
| Find upcoming birthday greetings | O(n + k log k) |

Saving and loading process the full object graph. More generally, their cost depends on the total size and structure of the stored data. Deserialization requires memory for the restored object graph; pickle may also use auxiliary memory to track objects. Atomic saving requires additional temporary disk space proportional to the size of the new serialized file.

## Testing

Run the complete test suite from the project root:

```bash
python3 -m unittest discover -s tests -v
```

The suite contains 77 tests:

| Area | Tests |
| --- | ---: |
| Address book model | 33 |
| CLI and application lifecycle | 30 |
| Persistent storage | 14 |
| Total | 77 |

The tests cover the existing contact and birthday functionality, serialization round trips, object types, updated data, missing and invalid files, persistence across separate application processes, exit scenarios, and preservation of previous file contents after simulated failures.

Expected result:

```text
Ran 77 tests

OK
```

## Security and known limitations

- Only load trusted pickle files created by this application or another trusted source. Unpickling malicious data can execute arbitrary code. The stored file is not encrypted.
- Use the same working directory between sessions; otherwise, the application may load a different address book file.
- Saving occurs when the command loop exits normally, including handled EOF and Ctrl+C during input. Abrupt termination, interruption outside that input handling, and power loss may result in unsaved changes.
- If saving fails, the application reports the error and exits; changes made during that session may be lost. A previously saved file is protected from partial overwrite by the temporary-file approach.
- Concurrent access by multiple application instances is not supported. The application does not provide file locking or data merging.
- Pickle files depend on compatible class definitions and Python protocol support. Format migration is outside the scope of this assignment.
- `addressbook.pkl` is generated at runtime, may contain personal data, and is excluded from version control and the submission archive.
