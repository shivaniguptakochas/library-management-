"""
books.py
Book management: add, update, delete, view and search books.
Data is stored in data/books.csv.

The logic functions (add_book, update_book, ...) never call input() or print();
they return (success, message). The *_ui functions do the asking and printing.
This keeps the logic easy to test and easy to explain.
"""

import utils

SEARCH_FIELDS = ("title", "author", "genre")


# ---------------------------------------------------------------------------
# Loading and saving
# ---------------------------------------------------------------------------
def load_books():
    """Return all books as a dictionary: {book_id: book_record}."""
    books = {}
    for row in utils.read_csv(utils.BOOKS_FILE):
        try:
            row["total_copies"] = int(row["total_copies"])
            row["available_copies"] = int(row["available_copies"])
        except (ValueError, KeyError, TypeError):
            print(f"  Warning: skipped an invalid book record: {row}")
            continue
        books[row["book_id"]] = row
    return books


def save_books(books):
    """Write the books dictionary back to the CSV file."""
    utils.write_csv(utils.BOOKS_FILE, utils.BOOK_FIELDS, list(books.values()))


# ---------------------------------------------------------------------------
# Logic functions
# ---------------------------------------------------------------------------
def add_book(book_id, title, author, genre, copies):
    book_id = book_id.strip().upper()
    if not (book_id and title.strip() and author.strip() and genre.strip()):
        return False, "ID, title, author and genre cannot be empty."
    if copies < 1:
        return False, "Number of copies must be at least 1."
    books = load_books()
    if book_id in books:
        return False, f"A book with ID {book_id} already exists."
    books[book_id] = {
        "book_id": book_id,
        "title": title.strip(),
        "author": author.strip(),
        "genre": genre.strip().title(),
        "total_copies": copies,
        "available_copies": copies,
    }
    save_books(books)
    return True, f"Book '{title.strip()}' added with ID {book_id}."


def update_book(book_id, title="", author="", genre="", total_copies=None):
    """Update a book. Blank text / None means 'keep the old value'."""
    book_id = book_id.strip().upper()
    books = load_books()
    if book_id not in books:
        return False, f"No book found with ID {book_id}."
    book = books[book_id]
    if total_copies is not None:
        issued = book["total_copies"] - book["available_copies"]
        if total_copies < max(1, issued):
            return False, (f"Total copies cannot be below {max(1, issued)} "
                           f"({issued} copies are currently issued).")
        book["total_copies"] = total_copies
        book["available_copies"] = total_copies - issued
    if title.strip():
        book["title"] = title.strip()
    if author.strip():
        book["author"] = author.strip()
    if genre.strip():
        book["genre"] = genre.strip().title()
    save_books(books)
    return True, f"Book {book_id} updated."


def delete_book(book_id):
    book_id = book_id.strip().upper()
    books = load_books()
    if book_id not in books:
        return False, f"No book found with ID {book_id}."
    book = books[book_id]
    if book["available_copies"] != book["total_copies"]:
        return False, "This book cannot be deleted because some copies are currently issued."
    del books[book_id]
    save_books(books)
    return True, f"Book {book_id} deleted."


def search_books(keyword, field="all"):
    """Case-insensitive search. field is 'title', 'author', 'genre' or 'all'."""
    keyword = keyword.strip().lower()
    fields = SEARCH_FIELDS if field == "all" else (field,)
    found = []
    for book in load_books().values():
        if any(keyword in book[f].lower() for f in fields):
            found.append(book)
    return sorted(found, key=lambda b: b["book_id"])


def book_rows(book_list):
    """Convert book records into table rows for printing."""
    return [(b["book_id"], b["title"], b["author"], b["genre"],
             b["total_copies"], b["available_copies"]) for b in book_list]


BOOK_HEADERS = ["ID", "Title", "Author", "Genre", "Total", "Available"]


# ---------------------------------------------------------------------------
# User-interface functions
# ---------------------------------------------------------------------------
def add_book_ui():
    print("\n--- Add a New Book ---")
    book_id = utils.get_id("Book ID (e.g. B016): ")
    title = utils.get_text("Title: ")
    author = utils.get_text("Author: ")
    genre = utils.get_text("Genre: ")
    copies = utils.get_int("Number of copies: ", minimum=1)
    print(" ", add_book(book_id, title, author, genre, copies)[1])


def update_book_ui():
    print("\n--- Update a Book (press Enter to keep the old value) ---")
    book_id = utils.get_id("Book ID to update: ")
    title = utils.get_text("New title: ", allow_empty=True)
    author = utils.get_text("New author: ", allow_empty=True)
    genre = utils.get_text("New genre: ", allow_empty=True)
    copies = utils.get_int("New total copies: ", minimum=1, allow_empty=True)
    print(" ", update_book(book_id, title, author, genre, copies)[1])


def delete_book_ui():
    print("\n--- Delete a Book ---")
    book_id = utils.get_id("Book ID to delete: ")
    if utils.confirm(f"Are you sure you want to delete {book_id}?"):
        print(" ", delete_book(book_id)[1])
    else:
        print("  Deletion cancelled.")


def view_books_ui():
    print("\n--- All Books ---")
    books = sorted(load_books().values(), key=lambda b: b["book_id"])
    utils.print_table(BOOK_HEADERS, book_rows(books))


def search_books_ui():
    print("\n--- Search Books ---")
    print("  1. By title\n  2. By author\n  3. By genre\n  4. Anywhere")
    choice = utils.get_choice("Search by (1-4): ", ("1", "2", "3", "4"))
    field = {"1": "title", "2": "author", "3": "genre", "4": "all"}[choice]
    keyword = utils.get_text("Search keyword: ")
    utils.print_table(BOOK_HEADERS, book_rows(search_books(keyword, field)))


def books_menu():
    while True:
        print("\n===== BOOK MANAGEMENT =====")
        print("1. Add book\n2. Update book\n3. Delete book")
        print("4. View all books\n5. Search books\n0. Back")
        choice = utils.get_choice("Enter choice: ", ("0", "1", "2", "3", "4", "5"))
        if choice == "0":
            return
        {"1": add_book_ui, "2": update_book_ui, "3": delete_book_ui,
         "4": view_books_ui, "5": search_books_ui}[choice]()
