"""
utils.py
Shared constants, CSV file helpers and user-input helpers used by every module.
"""

import csv
import os
from datetime import date, datetime

# ---------------------------------------------------------------------------
# Folder and file locations (always relative to this source file, so the
# program works no matter which folder it is started from)
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
REPORT_DIR = os.path.join(BASE_DIR, "reports")

BOOKS_FILE = "books.csv"
MEMBERS_FILE = "members.csv"
TRANSACTIONS_FILE = "transactions.csv"

BOOK_FIELDS = ["book_id", "title", "author", "genre", "total_copies", "available_copies"]
MEMBER_FIELDS = ["member_id", "name", "department", "phone", "join_date"]
TRANSACTION_FIELDS = ["txn_id", "book_id", "member_id", "issue_date",
                      "due_date", "return_date", "fine"]

# ---------------------------------------------------------------------------
# Business rules (change a value here and the whole program follows it)
# ---------------------------------------------------------------------------
LOAN_DAYS = 14             # number of days a book can be kept
FINE_PER_DAY = 2           # fine in rupees for every day after the due date
MAX_BOOKS_PER_MEMBER = 3   # books one member can hold at the same time
DATE_FORMAT = "%Y-%m-%d"   # all dates are stored as YYYY-MM-DD


# ---------------------------------------------------------------------------
# File helpers
# ---------------------------------------------------------------------------
def file_path(filename):
    """Return the full path of a file inside the data folder."""
    return os.path.join(DATA_DIR, filename)


def write_csv(filename, fields, rows):
    """Write a list of dictionaries to a CSV file (header + rows)."""
    with open(file_path(filename), "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def read_csv(filename):
    """Read a CSV file and return a list of dictionaries (one per row)."""
    path = file_path(filename)
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ensure_data_files():
    """Create the data/report folders and any missing CSV file with headers."""
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(REPORT_DIR, exist_ok=True)
    for filename, fields in ((BOOKS_FILE, BOOK_FIELDS),
                             (MEMBERS_FILE, MEMBER_FIELDS),
                             (TRANSACTIONS_FILE, TRANSACTION_FIELDS)):
        if not os.path.exists(file_path(filename)):
            write_csv(filename, fields, [])


# ---------------------------------------------------------------------------
# Date helpers
# ---------------------------------------------------------------------------
def today():
    return date.today()


def parse_date(text):
    """Convert 'YYYY-MM-DD' text into a date object (raises ValueError if bad)."""
    return datetime.strptime(text.strip(), DATE_FORMAT).date()


# ---------------------------------------------------------------------------
# Display helper
# ---------------------------------------------------------------------------
def print_table(headers, rows):
    """Print rows as a neat text table with aligned columns."""
    if not rows:
        print("  (no records found)")
        return
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(str(cell)))
    header_line = "  ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    print(header_line)
    print("-" * len(header_line))
    for row in rows:
        print("  ".join(str(cell).ljust(widths[i]) for i, cell in enumerate(row)))


# ---------------------------------------------------------------------------
# Input helpers - every one of them keeps asking until the input is valid
# ---------------------------------------------------------------------------
def get_text(prompt, allow_empty=False):
    """Ask for text. Empty input is rejected unless allow_empty is True."""
    while True:
        value = input(prompt).strip()
        if value or allow_empty:
            return value
        print("  Input cannot be empty. Please try again.")


def get_id(prompt):
    """Ask for an ID (letters/digits only). Returned in upper case."""
    while True:
        value = input(prompt).strip().upper()
        if value and value.isalnum():
            return value
        print("  An ID must contain only letters and digits (for example B001).")


def get_int(prompt, minimum=None, maximum=None, allow_empty=False):
    """Ask for a whole number within an optional range."""
    while True:
        raw = input(prompt).strip()
        if raw == "" and allow_empty:
            return None
        try:
            number = int(raw)
        except ValueError:
            print("  Please enter a whole number (digits only).")
            continue
        if minimum is not None and number < minimum:
            print(f"  The number must be at least {minimum}.")
            continue
        if maximum is not None and number > maximum:
            print(f"  The number must be at most {maximum}.")
            continue
        return number


def get_phone(prompt):
    """Ask for a 10-digit phone number."""
    while True:
        value = input(prompt).strip()
        if value.isdigit() and len(value) == 10:
            return value
        print("  A phone number must have exactly 10 digits.")


def get_date_or_today(prompt):
    """Ask for a date. Pressing Enter returns today's date."""
    while True:
        raw = input(prompt).strip()
        if raw == "":
            return today()
        try:
            return parse_date(raw)
        except ValueError:
            print("  Invalid date. Please use the format YYYY-MM-DD (for example 2026-10-25).")


def get_choice(prompt, valid_choices):
    """Ask for a menu option and accept only one of the valid choices."""
    while True:
        value = input(prompt).strip()
        if value in valid_choices:
            return value
        print("  Invalid choice. Please select one of the options shown.")


def confirm(prompt):
    """Ask a yes/no question. Returns True for yes."""
    while True:
        value = input(prompt + " (y/n): ").strip().lower()
        if value in ("y", "yes"):
            return True
        if value in ("n", "no"):
            return False
        print("  Please type y or n.")
