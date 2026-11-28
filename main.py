import sys
from functools import wraps

from address_book import Record
from storage import load_data, save_data


def input_error(func):
    """Handle expected user input errors in command handlers."""
    @wraps(func)
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except KeyError:
            return "Contact not found."
        except ValueError as error:
            return str(error)

    return inner


def parse_input(user_input):
    parts = user_input.split()
    if not parts:
        return "", []

    return parts[0].lower(), parts[1:]


def get_record(name, book):
    """Find a contact or raise an error if it does not exist."""
    record = book.find(name.capitalize())
    if record is None:
        raise KeyError(name)
    return record


@input_error
def add_contact(args, book):
    if len(args) != 2:
        raise ValueError("Usage: add [name] [phone]")

    name, phone = args
    name = name.capitalize()
    record = book.find(name)

    if record is None:
        record = Record(name)
        record.add_phone(phone)
        book.add_record(record)
        return "Contact added."

    record.add_phone(phone)
    return "Contact updated."


@input_error
def change_contact(args, book):
    if len(args) != 3:
        raise ValueError("Usage: change [name] [old phone] [new phone]")

    name, old_phone, new_phone = args
    record = get_record(name, book)
    record.edit_phone(old_phone, new_phone)
    return "Contact updated."


@input_error
def show_phone(args, book):
    if len(args) != 1:
        raise ValueError("Usage: phone [name]")

    record = get_record(args[0], book)
    if not record.phones:
        return "No phone numbers found."

    return "; ".join(phone.value for phone in record.phones)


@input_error
def show_all(book):
    if not book:
        return "No contacts found."

    return "\n".join(str(record) for record in book.values())


@input_error
def add_birthday(args, book):
    if len(args) != 2:
        raise ValueError("Usage: add-birthday [name] [DD.MM.YYYY]")

    name, birthday = args
    record = get_record(name, book)
    if record.birthday is None:
        message = "Birthday added."
    else:
        message = "Birthday updated."
    record.add_birthday(birthday)
    return message


@input_error
def show_birthday(args, book):
    if len(args) != 1:
        raise ValueError("Usage: show-birthday [name]")

    record = get_record(args[0], book)
    if record.birthday is None:
        return "Birthday is not set."

    return str(record.birthday)


@input_error
def birthdays(args, book):
    if args:
        raise ValueError("Usage: birthdays")

    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "No upcoming birthdays."

    result = ["Upcoming birthday greetings:"]
    for contact in upcoming:
        result.append(f"{contact['name']}: {contact['congratulation_date']}")

    return "\n".join(result)


@input_error
def handle_command(command, args, book):
    """Route commands and reject invalid input."""
    if command == "hello":
        if args:
            raise ValueError("Usage: hello")
        return "How can I help you?"
    elif command == "add":
        return add_contact(args, book)
    elif command == "change":
        return change_contact(args, book)
    elif command == "phone":
        return show_phone(args, book)
    elif command == "all":
        if args:
            raise ValueError("Usage: all")
        return show_all(book)
    elif command == "add-birthday":
        return add_birthday(args, book)
    elif command == "show-birthday":
        return show_birthday(args, book)
    elif command == "birthdays":
        return birthdays(args, book)
    elif command in ["close", "exit"]:
        raise ValueError(f"Usage: {command}")

    raise ValueError("Invalid command.")


def main():
    try:
        book = load_data()
    except (OSError, ValueError) as error:
        print(f"Could not load address book: {error}", file=sys.stderr)
        return 1

    print("Welcome to the assistant bot!")

    while True:
        try:
            user_input = input("Enter a command: ")
        except (EOFError, KeyboardInterrupt):
            print()
            break

        command, args = parse_input(user_input)

        if command in ["close", "exit"] and not args:
            break

        print(handle_command(command, args, book))

    try:
        save_data(book)
    except (OSError, ValueError) as error:
        print(f"Could not save address book: {error}", file=sys.stderr)
        return 1

    print("Good bye!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
