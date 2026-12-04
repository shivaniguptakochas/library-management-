"""
transactions.py
Issue and return of books, due dates and fine calculation.
Data is stored in data/transactions.csv.

A transaction with an empty return_date is an "open loan" (book not yet returned).
"""

from datetime import timedelta

import utils
from books import load_books, save_books
from members import load_members


# ---------------------------------------------------------------------------
# Loading, saving and small helpers
# ---------------------------------------------------------------------------
def load_transactions():
    """Return all transactions as a list of dictionaries."""
    return utils.read_csv(utils.TRANSACTIONS_FILE)


def save_transactions(transactions):
    utils.write_csv(utils.TRANSACTIONS_FILE, utils.TRANSACTION_FIELDS, transactions)


def next_txn_id(transactions):
    """Create the next ID in the form T0001, T0002, ..."""
    highest = 0
    for txn in transactions:
        try:
            highest = max(highest, int(txn["txn_id"][1:]))
        except ValueError:
            pass
    return f"T{highest + 1:04d}"


def member_open_loans(transactions, member_id):
    """List of the member's unreturned transactions."""
    return [t for t in transactions
            if t["member_id"] == member_id and t["return_date"] == ""]


def calculate_fine(due_date, return_date):
    """Fine = days late x fine per day. No fine if returned on or before due date."""
    days_late = (return_date - due_date).days
    if days_late <= 0:
        return 0
    return days_late * utils.FINE_PER_DAY


# ---------------------------------------------------------------------------
# Logic functions
# ---------------------------------------------------------------------------
def issue_book(member_id, book_id, issue_date=None):
    """Issue a book to a member after checking every rule. Returns (ok, message)."""
    member_id = member_id.strip().upper()
    book_id = book_id.strip().upper()
    issue_date = issue_date or utils.today()

    members = load_members()
    books = load_books()
    if member_id not in members:
        return False, f"Member ID {member_id} does not exist."
    if book_id not in books:
        return False, f"Book ID {book_id} does not exist."

    book = books[book_id]
    if book["available_copies"] < 1:
        return False, f"Sorry, no copies of '{book['title']}' are available right now."

    transactions = load_transactions()
    open_loans = member_open_loans(transactions, member_id)
    if len(open_loans) >= utils.MAX_BOOKS_PER_MEMBER:
        return False, (f"{members[member_id]['name']} already holds the maximum of "
                       f"{utils.MAX_BOOKS_PER_MEMBER} books.")
    for loan in open_loans:
        if loan["book_id"] == book_id:
            return False, f"{members[member_id]['name']} already has this book."

    due_date = issue_date + timedelta(days=utils.LOAN_DAYS)
    transactions.append({
        "txn_id": next_txn_id(transactions),
        "book_id": book_id,
        "member_id": member_id,
        "issue_date": str(issue_date),
        "due_date": str(due_date),
        "return_date": "",
        "fine": "",
    })
    book["available_copies"] -= 1
    save_transactions(transactions)
    save_books(books)
    return True, (f"Issued '{book['title']}' to {members[member_id]['name']}. "
                  f"Due date: {due_date}.")


def return_book(member_id, book_id, return_date=None):
    """Return a book, calculate the fine and update the records. Returns (ok, message)."""
    member_id = member_id.strip().upper()
    book_id = book_id.strip().upper()
    return_date = return_date or utils.today()

    transactions = load_transactions()
    loan = None
    for txn in member_open_loans(transactions, member_id):
        if txn["book_id"] == book_id:
            loan = txn
            break
    if loan is None:
        return False, "No open loan found for this member and book (it was not issued)."

    issue_date = utils.parse_date(loan["issue_date"])
    due_date = utils.parse_date(loan["due_date"])
    if return_date < issue_date:
        return False, f"Return date cannot be before the issue date ({issue_date})."

    fine = calculate_fine(due_date, return_date)
    loan["return_date"] = str(return_date)
    loan["fine"] = fine

    books = load_books()
    title = book_id
    if book_id in books:
        books[book_id]["available_copies"] += 1
        title = books[book_id]["title"]
        save_books(books)
    save_transactions(transactions)

    if fine > 0:
        days_late = (return_date - due_date).days
        return True, (f"Returned '{title}'. It was {days_late} day(s) late. "
                      f"Fine to pay: Rs. {fine}.")
    return True, f"Returned '{title}' on time. No fine."


def open_loan_rows(member_id=None):
    """Rows (for printing) of all unreturned books, optionally for one member."""
    books = load_books()
    members = load_members()
    rows = []
    for txn in load_transactions():
        if txn["return_date"] != "":
            continue
        if member_id and txn["member_id"] != member_id:
            continue
        title = books.get(txn["book_id"], {}).get("title", "(deleted book)")
        name = members.get(txn["member_id"], {}).get("name", "(deleted member)")
        rows.append((txn["txn_id"], txn["member_id"], name, txn["book_id"],
                     title, txn["issue_date"], txn["due_date"]))
    return rows


# ---------------------------------------------------------------------------
# User-interface functions
# ---------------------------------------------------------------------------
def issue_book_ui():
    print("\n--- Issue a Book ---")
    member_id = utils.get_id("Member ID: ")
    book_id = utils.get_id("Book ID: ")
    issue_date = utils.get_date_or_today("Issue date (YYYY-MM-DD, Enter for today): ")
    print(" ", issue_book(member_id, book_id, issue_date)[1])


def return_book_ui():
    print("\n--- Return a Book ---")
    member_id = utils.get_id("Member ID: ")
    book_id = utils.get_id("Book ID: ")
    return_date = utils.get_date_or_today("Return date (YYYY-MM-DD, Enter for today): ")
    print(" ", return_book(member_id, book_id, return_date)[1])


def view_open_loans_ui():
    print("\n--- Books Currently Issued ---")
    utils.print_table(["Txn", "Member", "Name", "Book", "Title", "Issued", "Due"],
                      open_loan_rows())


def member_loans_ui():
    print("\n--- Books Held by a Member ---")
    member_id = utils.get_id("Member ID: ")
    if member_id not in load_members():
        print(f"  Member ID {member_id} does not exist.")
        return
    utils.print_table(["Txn", "Member", "Name", "Book", "Title", "Issued", "Due"],
                      open_loan_rows(member_id))


def view_all_transactions_ui():
    print("\n--- Transaction History ---")
    rows = [(t["txn_id"], t["book_id"], t["member_id"], t["issue_date"],
             t["due_date"], t["return_date"] or "-", t["fine"] if t["fine"] != "" else "-")
            for t in load_transactions()]
    utils.print_table(["Txn", "Book", "Member", "Issued", "Due", "Returned", "Fine (Rs.)"], rows)


def transactions_menu():
    while True:
        print("\n===== ISSUE / RETURN =====")
        print("1. Issue a book\n2. Return a book\n3. View all issued books")
        print("4. View books held by a member\n5. View transaction history\n0. Back")
        choice = utils.get_choice("Enter choice: ", ("0", "1", "2", "3", "4", "5"))
        if choice == "0":
            return
        {"1": issue_book_ui, "2": return_book_ui, "3": view_open_loans_ui,
         "4": member_loans_ui, "5": view_all_transactions_ui}[choice]()
