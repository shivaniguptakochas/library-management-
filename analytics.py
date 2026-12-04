"""
analytics.py
Analysis of the borrowing data: rankings, overdue books, genre statistics,
rule-based recommendations, an optional chart and the monthly TXT report.
"""

import os
from datetime import datetime

import utils
from books import load_books
from members import load_members
from transactions import load_transactions, calculate_fine


# ---------------------------------------------------------------------------
# Counting helper
# ---------------------------------------------------------------------------
def count_by(transactions, key):
    """Count how many transactions each value of `key` (book_id / member_id) has."""
    counts = {}
    for txn in transactions:
        counts[txn[key]] = counts.get(txn[key], 0) + 1
    return counts


def rank(counts, limit):
    """Sort a {name: count} dictionary into [(name, count), ...], highest first.
    Ties are broken alphabetically so the output is always predictable."""
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit]


# ---------------------------------------------------------------------------
# Rankings and statistics
# ---------------------------------------------------------------------------
def popular_books(limit=5, transactions=None):
    """Most borrowed books: list of (book_id, title, author, times_borrowed)."""
    transactions = load_transactions() if transactions is None else transactions
    books = load_books()
    result = []
    for book_id, count in rank(count_by(transactions, "book_id"), limit):
        book = books.get(book_id, {"title": "(deleted book)", "author": "-"})
        result.append((book_id, book["title"], book["author"], count))
    return result


def active_members(limit=5, transactions=None):
    """Most active members: list of (member_id, name, books_borrowed)."""
    transactions = load_transactions() if transactions is None else transactions
    members = load_members()
    result = []
    for member_id, count in rank(count_by(transactions, "member_id"), limit):
        name = members.get(member_id, {"name": "(deleted member)"})["name"]
        result.append((member_id, name, count))
    return result


def genre_counts(transactions=None):
    """How many times each genre was borrowed: {genre: count}."""
    transactions = load_transactions() if transactions is None else transactions
    books = load_books()
    counts = {}
    for txn in transactions:
        if txn["book_id"] in books:
            genre = books[txn["book_id"]]["genre"]
            counts[genre] = counts.get(genre, 0) + 1
    return counts


def overdue_list(as_of=None):
    """Open loans whose due date has passed.
    Returns rows: (txn_id, member_id, name, book_id, title, due_date, days_overdue, fine_so_far)"""
    as_of = as_of or utils.today()
    books = load_books()
    members = load_members()
    rows = []
    for txn in load_transactions():
        if txn["return_date"] != "":
            continue
        due = utils.parse_date(txn["due_date"])
        if due < as_of:
            rows.append((txn["txn_id"], txn["member_id"],
                         members.get(txn["member_id"], {}).get("name", "(deleted member)"),
                         txn["book_id"],
                         books.get(txn["book_id"], {}).get("title", "(deleted book)"),
                         str(due), (as_of - due).days, calculate_fine(due, as_of)))
    return sorted(rows, key=lambda r: -r[6])


# ---------------------------------------------------------------------------
# Recommendations (rule based)
# ---------------------------------------------------------------------------
def recommend_books(member_id, limit=5):
    """Rule 1: recommend books from the genres the member borrows most,
    skipping books already borrowed, most popular first.
    Returns (reason_text, rows) or (None, []) if the member does not exist.
    Rows: (book_id, title, author, genre, times_borrowed, available_copies)"""
    member_id = member_id.strip().upper()
    if member_id not in load_members():
        return None, []

    books = load_books()
    transactions = load_transactions()
    popularity = count_by(transactions, "book_id")

    already_borrowed = set()   # a set: each book is stored only once
    genre_tally = {}
    for txn in transactions:
        if txn["member_id"] == member_id:
            already_borrowed.add(txn["book_id"])
            if txn["book_id"] in books:
                genre = books[txn["book_id"]]["genre"]
                genre_tally[genre] = genre_tally.get(genre, 0) + 1

    def by_popularity(book):
        return (-popularity.get(book["book_id"], 0), book["title"])

    ordered_genres = [g for g, _ in rank(genre_tally, len(genre_tally))]
    results = []
    for genre in ordered_genres:
        candidates = [b for b in books.values()
                      if b["genre"] == genre and b["book_id"] not in already_borrowed]
        results.extend(sorted(candidates, key=by_popularity))
    # Fill the list with popular books from other genres
    others = [b for b in books.values()
              if b["book_id"] not in already_borrowed and b not in results]
    results.extend(sorted(others, key=by_popularity))

    if ordered_genres:
        reason = f"Based on your most borrowed genre: {ordered_genres[0]}"
    else:
        reason = "No borrowing history yet - showing the most popular books overall."
    if not results:
        reason = "You have already borrowed every book in the library."

    rows = [(b["book_id"], b["title"], b["author"], b["genre"],
             popularity.get(b["book_id"], 0), b["available_copies"])
            for b in results[:limit]]
    return reason, rows


def readers_also_borrowed(book_id, limit=5):
    """Rule 2: find members who borrowed this book and count what ELSE they borrowed.
    Returns (title, rows) or (None, []) if the book does not exist.
    Rows: (book_id, title, author, members_who_also_borrowed)"""
    book_id = book_id.strip().upper()
    books = load_books()
    if book_id not in books:
        return None, []
    transactions = load_transactions()
    readers = {t["member_id"] for t in transactions if t["book_id"] == book_id}
    counts = {}
    for txn in transactions:
        if txn["member_id"] in readers and txn["book_id"] != book_id:
            counts[txn["book_id"]] = counts.get(txn["book_id"], 0) + 1
    rows = []
    for other_id, count in rank(counts, limit):
        if other_id in books:
            rows.append((other_id, books[other_id]["title"], books[other_id]["author"], count))
    return books[book_id]["title"], rows


# ---------------------------------------------------------------------------
# Optional chart (needs matplotlib; the program works fine without it)
# ---------------------------------------------------------------------------
def save_popular_books_chart(limit=5):
    """Save a bar chart of the most borrowed books. Returns (ok, message)."""
    try:
        import matplotlib
        matplotlib.use("Agg")          # draw to a file, no window needed
        import matplotlib.pyplot as plt
    except ImportError:
        return False, "Matplotlib is not installed. Install it with: pip install matplotlib"
    data = popular_books(limit)
    if not data:
        return False, "No borrowing data available for a chart."
    titles = [row[1] if len(row[1]) <= 22 else row[1][:20] + ".." for row in data]
    counts = [row[3] for row in data]
    plt.figure(figsize=(9, 5))
    plt.bar(titles, counts, color="steelblue")
    plt.title("Most Borrowed Books")
    plt.ylabel("Times borrowed")
    plt.xticks(rotation=20, ha="right")
    plt.tight_layout()
    os.makedirs(utils.REPORT_DIR, exist_ok=True)
    path = os.path.join(utils.REPORT_DIR, "popular_books.png")
    plt.savefig(path)
    plt.close()
    return True, f"Chart saved to {path}"


# ---------------------------------------------------------------------------
# Monthly report
# ---------------------------------------------------------------------------
def generate_monthly_report(month=None):
    """Build the monthly report, save it as a TXT file and return (ok, text_or_error, path)."""
    month = month or utils.today().strftime("%Y-%m")
    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        return False, "Invalid month. Use the format YYYY-MM (for example 2026-09).", None

    books = load_books()
    members = load_members()
    transactions = load_transactions()

    issued = [t for t in transactions if t["issue_date"].startswith(month)]
    returned = [t for t in transactions if t["return_date"].startswith(month)]
    fines_collected = sum(int(t["fine"]) for t in returned if t["fine"] != "")
    total_copies = sum(b["total_copies"] for b in books.values())

    lines = []
    add = lines.append
    add("=" * 56)
    add(f"LIBRARY MONTHLY REPORT - {month}")
    add(f"Generated on: {utils.today()}")
    add("=" * 56)
    add("")
    add("LIBRARY SUMMARY")
    add(f"  Book titles registered : {len(books)}")
    add(f"  Total copies           : {total_copies}")
    add(f"  Registered members     : {len(members)}")
    add("")
    add("ACTIVITY IN THIS MONTH")
    add(f"  Books issued           : {len(issued)}")
    add(f"  Books returned         : {len(returned)}")
    add(f"  Fines collected        : Rs. {fines_collected}")
    add("")
    add("TOP BOOKS THIS MONTH")
    top_books = popular_books(5, issued)
    if top_books:
        for position, (book_id, title, author, count) in enumerate(top_books, start=1):
            add(f"  {position}. {title} ({book_id}) - {count} time(s)")
    else:
        add("  No books were issued this month.")
    add("")
    add("MOST ACTIVE MEMBERS THIS MONTH")
    top_members = active_members(3, issued)
    if top_members:
        for position, (member_id, name, count) in enumerate(top_members, start=1):
            add(f"  {position}. {name} ({member_id}) - {count} book(s)")
    else:
        add("  No member activity this month.")
    add("")
    add("GENRE-WISE ISSUES THIS MONTH")
    month_genres = genre_counts(issued)
    if month_genres:
        for genre, count in rank(month_genres, len(month_genres)):
            add(f"  {genre}: {count}")
    else:
        add("  No data.")
    add("")
    add(f"CURRENTLY OVERDUE BOOKS (as of {utils.today()})")
    overdue = overdue_list()
    if overdue:
        for (txn_id, member_id, name, book_id, title, due, days, fine) in overdue:
            add(f"  {title} - {name} ({member_id}), due {due}, "
                f"{days} day(s) overdue, fine so far Rs. {fine}")
    else:
        add("  None")
    add("")
    add("=" * 56)

    text = "\n".join(lines)
    os.makedirs(utils.REPORT_DIR, exist_ok=True)
    path = os.path.join(utils.REPORT_DIR, f"monthly_report_{month}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    return True, text, path


# ---------------------------------------------------------------------------
# User-interface functions
# ---------------------------------------------------------------------------
def popular_books_ui():
    print("\n--- Most Popular Books ---")
    rows = popular_books(5)
    utils.print_table(["Rank", "Book ID", "Title", "Author", "Times borrowed"],
                      [(i, *row) for i, row in enumerate(rows, start=1)])


def active_members_ui():
    print("\n--- Most Active Members ---")
    rows = active_members(5)
    utils.print_table(["Rank", "Member ID", "Name", "Books borrowed"],
                      [(i, *row) for i, row in enumerate(rows, start=1)])


def overdue_ui():
    print(f"\n--- Overdue Books (as of {utils.today()}) ---")
    rows = overdue_list()
    utils.print_table(["Txn", "Member", "Name", "Book", "Title", "Due", "Days late", "Fine (Rs.)"],
                      rows)


def genre_counts_ui():
    print("\n--- Genre-wise Borrowing ---")
    counts = genre_counts()
    utils.print_table(["Genre", "Times borrowed"], rank(counts, len(counts)))


def recommend_ui():
    print("\n--- Book Recommendations for a Member ---")
    member_id = utils.get_id("Member ID: ")
    reason, rows = recommend_books(member_id)
    if reason is None:
        print(f"  Member ID {member_id} does not exist.")
        return
    print(" ", reason)
    utils.print_table(["Book ID", "Title", "Author", "Genre", "Popularity", "Available"], rows)


def also_borrowed_ui():
    print("\n--- Readers Also Borrowed ---")
    book_id = utils.get_id("Book ID: ")
    title, rows = readers_also_borrowed(book_id)
    if title is None:
        print(f"  Book ID {book_id} does not exist.")
        return
    print(f"  Members who borrowed '{title}' also borrowed:")
    utils.print_table(["Book ID", "Title", "Author", "Members"], rows)


def chart_ui():
    print("\n--- Popular Books Chart ---")
    print(" ", save_popular_books_chart()[1])


def report_ui():
    print("\n--- Monthly Report ---")
    default_month = utils.today().strftime("%Y-%m")
    month = utils.get_text(f"Month (YYYY-MM, Enter for {default_month}): ", allow_empty=True)
    ok, text, path = generate_monthly_report(month or None)
    if ok:
        print("\n" + text)
        print(f"\n  Report saved to {path}")
    else:
        print(" ", text)


def analytics_menu():
    while True:
        print("\n===== ANALYTICS & RECOMMENDATIONS =====")
        print("1. Most popular books\n2. Most active members\n3. Overdue books")
        print("4. Genre-wise borrowing\n5. Recommend books for a member")
        print("6. Readers also borrowed\n7. Save popular-books chart\n0. Back")
        choice = utils.get_choice("Enter choice: ", tuple("01234567"))
        if choice == "0":
            return
        {"1": popular_books_ui, "2": active_members_ui, "3": overdue_ui,
         "4": genre_counts_ui, "5": recommend_ui, "6": also_borrowed_ui,
         "7": chart_ui}[choice]()
