"""
web_app.py
Lightweight web interface for the Smart Library Management System.
Uses only Python's standard library and reuses books.py, members.py,
transactions.py, analytics.py, and utils.py without altering the CLI app.

Run with:  python3 web_app.py
"""

import html
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

import analytics
import books
import members
import transactions
import utils

HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8765"))


def esc(value):
    return html.escape(str(value), quote=True)


def render_table(headers, rows, empty_msg="No records found."):
    if not rows:
        return f'<p class="empty">{esc(empty_msg)}</p>'
    ths = "".join(f"<th>{esc(h)}</th>" for h in headers)
    trs = []
    for row in rows:
        tds = "".join(f"<td>{esc(cell)}</td>" for cell in row)
        trs.append(f"<tr>{tds}</tr>")
    return f'<div class="table-wrap"><table><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'


def render_page(active_tab, msg="", ok=True, query_params=None):
    query_params = query_params or {}
    utils.ensure_data_files()

    tabs = [
        ("books", "Books"),
        ("members", "Members"),
        ("issue", "Issue / Return"),
        ("analytics", "Analytics & Recommendations"),
        ("report", "Monthly Report"),
    ]
    nav_html = "".join(
        f'<a class="tab {"active" if key == active_tab else ""}" href="/?tab={key}">{esc(label)}</a>'
        for key, label in tabs
    )

    banner_html = ""
    if msg:
        cls = "alert ok" if ok else "alert err"
        banner_html = f'<div class="{cls}">{esc(msg)}</div>'

    body_html = ""

    if active_tab == "books":
        q = query_params.get("q", [""])[0]
        field = query_params.get("field", ["all"])[0]
        book_list = (
            books.search_books(q, field)
            if q.strip()
            else sorted(books.load_books().values(), key=lambda b: b["book_id"])
        )
        rows = books.book_rows(book_list)
        body_html = f"""
        <div class="grid">
          <div class="card">
            <h2>Add New Book</h2>
            <form method="post" action="/action">
              <input type="hidden" name="action" value="add_book">
              <input type="hidden" name="tab" value="books">
              <label>Book ID (e.g. B016)<input name="book_id" required placeholder="B016"></label>
              <label>Title<input name="title" required placeholder="Clean Architecture"></label>
              <label>Author<input name="author" required placeholder="Robert C. Martin"></label>
              <label>Genre<input name="genre" required placeholder="Programming"></label>
              <label>Copies<input name="copies" type="number" min="1" value="1" required></label>
              <button type="submit">Add Book</button>
            </form>
          </div>
          <div class="card">
            <h2>Update / Delete Book</h2>
            <form method="post" action="/action">
              <input type="hidden" name="action" value="update_book">
              <input type="hidden" name="tab" value="books">
              <label>Book ID to Update<input name="book_id" required placeholder="B001"></label>
              <label>New Title (optional)<input name="title" placeholder="Leave blank to keep"></label>
              <label>New Author (optional)<input name="author" placeholder="Leave blank to keep"></label>
              <label>New Genre (optional)<input name="genre" placeholder="Leave blank to keep"></label>
              <label>New Total Copies (optional)<input name="copies" type="number" min="1" placeholder="Leave blank to keep"></label>
              <button type="submit">Update Book</button>
            </form>
            <hr>
            <form method="post" action="/action" class="inline-form">
              <input type="hidden" name="action" value="delete_book">
              <input type="hidden" name="tab" value="books">
              <input name="book_id" required placeholder="Book ID to delete (e.g. B016)">
              <button type="submit" class="danger">Delete</button>
            </form>
          </div>
        </div>
        <div class="card">
          <div class="card-head">
            <h2>All Books ({len(rows)})</h2>
            <form method="get" action="/" class="inline-form">
              <input type="hidden" name="tab" value="books">
              <select name="field">
                <option value="all" {"selected" if field == "all" else ""}>All fields</option>
                <option value="title" {"selected" if field == "title" else ""}>Title</option>
                <option value="author" {"selected" if field == "author" else ""}>Author</option>
                <option value="genre" {"selected" if field == "genre" else ""}>Genre</option>
              </select>
              <input name="q" value="{esc(q)}" placeholder="Search books...">
              <button type="submit">Search</button>
              {"<a class='btn-link' href='/?tab=books'>Clear</a>" if q.strip() else ""}
            </form>
          </div>
          {render_table(books.BOOK_HEADERS, rows)}
        </div>
        """

    elif active_tab == "members":
        q = query_params.get("q", [""])[0]
        member_list = (
            members.search_members(q)
            if q.strip()
            else sorted(members.load_members().values(), key=lambda m: m["member_id"])
        )
        rows = members.member_rows(member_list)
        body_html = f"""
        <div class="grid">
          <div class="card">
            <h2>Register Member</h2>
            <form method="post" action="/action">
              <input type="hidden" name="action" value="register_member">
              <input type="hidden" name="tab" value="members">
              <label>Member ID (e.g. M007)<input name="member_id" required placeholder="M007"></label>
              <label>Name<input name="name" required placeholder="Priya Nair"></label>
              <label>Department<input name="department" required placeholder="CSE"></label>
              <label>Phone (10 digits)<input name="phone" required pattern="\\d{{10}}" placeholder="9876500007"></label>
              <button type="submit">Register Member</button>
            </form>
          </div>
          <div class="card">
            <h2>Update / Delete Member</h2>
            <form method="post" action="/action">
              <input type="hidden" name="action" value="update_member">
              <input type="hidden" name="tab" value="members">
              <label>Member ID to Update<input name="member_id" required placeholder="M001"></label>
              <label>New Name (optional)<input name="name" placeholder="Leave blank to keep"></label>
              <label>New Department (optional)<input name="department" placeholder="Leave blank to keep"></label>
              <label>New Phone (optional, 10 digits)<input name="phone" pattern="(\\d{{10}})?" placeholder="Leave blank to keep"></label>
              <button type="submit">Update Member</button>
            </form>
            <hr>
            <form method="post" action="/action" class="inline-form">
              <input type="hidden" name="action" value="delete_member">
              <input type="hidden" name="tab" value="members">
              <input name="member_id" required placeholder="Member ID to delete (e.g. M007)">
              <button type="submit" class="danger">Delete</button>
            </form>
          </div>
        </div>
        <div class="card">
          <div class="card-head">
            <h2>Registered Members ({len(rows)})</h2>
            <form method="get" action="/" class="inline-form">
              <input type="hidden" name="tab" value="members">
              <input name="q" value="{esc(q)}" placeholder="Search by name, dept, or ID...">
              <button type="submit">Search</button>
              {"<a class='btn-link' href='/?tab=members'>Clear</a>" if q.strip() else ""}
            </form>
          </div>
          {render_table(members.MEMBER_HEADERS, rows)}
        </div>
        """

    elif active_tab == "issue":
        today_str = str(utils.today())
        open_rows = transactions.open_loan_rows()
        all_txns = [
            (t["txn_id"], t["book_id"], t["member_id"], t["issue_date"],
             t["due_date"], t["return_date"] or "-", t["fine"] if t["fine"] != "" else "-")
            for t in reversed(transactions.load_transactions())
        ]
        body_html = f"""
        <div class="grid">
          <div class="card">
            <h2>Issue a Book</h2>
            <form method="post" action="/action">
              <input type="hidden" name="action" value="issue_book">
              <input type="hidden" name="tab" value="issue">
              <label>Member ID<input name="member_id" required placeholder="M001"></label>
              <label>Book ID<input name="book_id" required placeholder="B001"></label>
              <label>Issue Date<input name="issue_date" type="date" value="{today_str}"></label>
              <button type="submit">Issue Book</button>
            </form>
          </div>
          <div class="card">
            <h2>Return a Book</h2>
            <form method="post" action="/action">
              <input type="hidden" name="action" value="return_book">
              <input type="hidden" name="tab" value="issue">
              <label>Member ID<input name="member_id" required placeholder="M001"></label>
              <label>Book ID<input name="book_id" required placeholder="B001"></label>
              <label>Return Date<input name="return_date" type="date" value="{today_str}"></label>
              <button type="submit">Return Book</button>
            </form>
          </div>
        </div>
        <div class="card">
          <h2>Currently Issued Books ({len(open_rows)})</h2>
          {render_table(["Txn", "Member", "Name", "Book", "Title", "Issued", "Due"], open_rows)}
        </div>
        <div class="card">
          <h2>Transaction History ({len(all_txns)})</h2>
          {render_table(["Txn", "Book", "Member", "Issued", "Due", "Returned", "Fine (Rs.)"], all_txns)}
        </div>
        """

    elif active_tab == "analytics":
        rec_member = query_params.get("rec_member", ["M001"])[0]
        also_book = query_params.get("also_book", ["B001"])[0]

        pop_rows = [(i, *r) for i, r in enumerate(analytics.popular_books(5), start=1)]
        act_rows = [(i, *r) for i, r in enumerate(analytics.active_members(5), start=1)]
        ov_rows = analytics.overdue_list()
        g_counts = analytics.genre_counts()
        genre_rows = analytics.rank(g_counts, len(g_counts))

        rec_reason, rec_rows = analytics.recommend_books(rec_member)
        rec_block = (
            f'<p class="empty">Member ID {esc(rec_member.upper())} does not exist.</p>'
            if rec_reason is None
            else f'<p class="muted">{esc(rec_reason)}</p>'
                 + render_table(["Book ID", "Title", "Author", "Genre", "Popularity", "Available"], rec_rows)
        )

        also_title, also_rows = analytics.readers_also_borrowed(also_book)
        also_block = (
            f'<p class="empty">Book ID {esc(also_book.upper())} does not exist.</p>'
            if also_title is None
            else f'<p class="muted">Members who borrowed <strong>{esc(also_title)}</strong> also borrowed:</p>'
                 + render_table(["Book ID", "Title", "Author", "Members"], also_rows)
        )

        body_html = f"""
        <div class="grid">
          <div class="card">
            <h2>Most Popular Books</h2>
            {render_table(["Rank", "Book ID", "Title", "Author", "Times Borrowed"], pop_rows)}
          </div>
          <div class="card">
            <h2>Most Active Members</h2>
            {render_table(["Rank", "Member ID", "Name", "Books Borrowed"], act_rows)}
          </div>
        </div>
        <div class="grid">
          <div class="card">
            <h2>Genre-wise Borrowing</h2>
            {render_table(["Genre", "Times Borrowed"], genre_rows)}
          </div>
          <div class="card">
            <h2>Overdue Books (as of {utils.today()})</h2>
            {render_table(["Txn", "Member", "Name", "Book", "Title", "Due", "Days Late", "Fine (Rs.)"], ov_rows)}
          </div>
        </div>
        <div class="grid">
          <div class="card">
            <div class="card-head">
              <h2>Recommend Books for Member</h2>
              <form method="get" action="/" class="inline-form">
                <input type="hidden" name="tab" value="analytics">
                <input type="hidden" name="also_book" value="{esc(also_book)}">
                <input name="rec_member" value="{esc(rec_member)}" placeholder="Member ID (M001)">
                <button type="submit">Recommend</button>
              </form>
            </div>
            {rec_block}
          </div>
          <div class="card">
            <div class="card-head">
              <h2>Readers Also Borrowed</h2>
              <form method="get" action="/" class="inline-form">
                <input type="hidden" name="tab" value="analytics">
                <input type="hidden" name="rec_member" value="{esc(rec_member)}">
                <input name="also_book" value="{esc(also_book)}" placeholder="Book ID (B001)">
                <button type="submit">Check</button>
              </form>
            </div>
            {also_block}
          </div>
        </div>
        """

    elif active_tab == "report":
        month = query_params.get("month", ["2026-10"])[0].strip() or utils.today().strftime("%Y-%m")
        r_ok, text, path = analytics.generate_monthly_report(month)
        report_html = (
            f'<p class="muted">Saved to <code>{esc(path)}</code></p><pre>{esc(text)}</pre>'
            if r_ok
            else f'<div class="alert err">{esc(text)}</div>'
        )
        body_html = f"""
        <div class="card">
          <div class="card-head">
            <h2>Monthly Summary Report</h2>
            <form method="get" action="/" class="inline-form">
              <input type="hidden" name="tab" value="report">
              <input name="month" value="{esc(month)}" placeholder="YYYY-MM">
              <button type="submit">Generate Report</button>
            </form>
          </div>
          {report_html}
        </div>
        """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Smart Library Management System</title>
<style>
  :root {{
    --bg: #0f172a; --card: #1e293b; --border: #334155;
    --text: #f8fafc; --muted: #94a3b8; --accent: #38bdf8;
    --ok-bg: #064e3b; --ok-bd: #10b981; --err-bg: #7f1d1d; --err-bd: #ef4444;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); }}
  header {{ background: #020617; border-bottom: 1px solid var(--border); padding: 18px 24px; }}
  header h1 {{ margin: 0; font-size: 20px; }}
  header p {{ margin: 6px 0 0; font-size: 13px; color: var(--muted); }}
  nav {{ display: flex; gap: 8px; flex-wrap: wrap; padding: 12px 24px; background: #0b1120; border-bottom: 1px solid var(--border); }}
  .tab {{ color: var(--muted); text-decoration: none; padding: 8px 14px; border-radius: 8px; font-size: 14px; font-weight: 500; }}
  .tab:hover {{ background: var(--card); color: var(--text); }}
  .tab.active {{ background: var(--accent); color: #020617; font-weight: 600; }}
  main {{ max-width: 1200px; margin: 20px auto; padding: 0 20px 40px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 16px; margin-bottom: 16px; }}
  .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 18px; margin-bottom: 16px; }}
  .card h2 {{ margin: 0 0 14px; font-size: 16px; }}
  .card-head {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 12px; }}
  .card-head h2 {{ margin: 0; }}
  form label {{ display: block; font-size: 13px; color: var(--muted); margin-bottom: 10px; }}
  input, select {{ width: 100%; margin-top: 4px; padding: 8px 10px; border-radius: 8px; border: 1px solid var(--border); background: #0f172a; color: var(--text); font-size: 14px; }}
  .inline-form {{ display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }}
  .inline-form input, .inline-form select {{ width: auto; margin-top: 0; min-width: 140px; }}
  button {{ background: var(--accent); color: #020617; border: none; border-radius: 8px; padding: 9px 14px; font-weight: 600; cursor: pointer; font-size: 14px; }}
  button.danger {{ background: #ef4444; color: white; }}
  .btn-link {{ color: var(--accent); text-decoration: none; font-size: 13px; }}
  hr {{ border: none; border-top: 1px solid var(--border); margin: 14px 0; }}
  .table-wrap {{ overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); white-space: nowrap; }}
  th {{ color: var(--muted); font-weight: 600; }}
  .alert {{ padding: 12px 16px; border-radius: 10px; margin-bottom: 16px; border: 1px solid; font-size: 14px; }}
  .alert.ok {{ background: var(--ok-bg); border-color: var(--ok-bd); }}
  .alert.err {{ background: var(--err-bg); border-color: var(--err-bd); }}
  .muted, .empty {{ color: var(--muted); font-size: 13px; }}
  .team-bar {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }}
  .member-pill {{ background: var(--card); border: 1px solid var(--border); border-radius: 999px; padding: 4px 11px; font-size: 12px; color: var(--text); }}
  .member-pill span {{ color: var(--accent); font-weight: 600; }}
  .header-row {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; flex-wrap: wrap; }}
  .dl-btn {{ background: var(--accent); color: #020617; text-decoration: none; padding: 7px 12px; border-radius: 8px; font-size: 13px; font-weight: 600; white-space: nowrap; }}
  pre {{ background: #0f172a; border: 1px solid var(--border); border-radius: 8px; padding: 14px; overflow-x: auto; font-size: 13px; line-height: 1.45; }}
</style>
</head>
<body>
  <header>
    <div class="header-row">
      <div>
        <h1>Smart Library Management &amp; Recommendation System</h1>
        <p>Loan period: {utils.LOAN_DAYS} days | Fine: Rs. {utils.FINE_PER_DAY}/day | Max {utils.MAX_BOOKS_PER_MEMBER} books per member</p>
      </div>
      <a class="dl-btn" href="/download/all_code.txt">Download All Code + README (.txt)</a>
    </div>
    <div class="team-bar">
      <div class="member-pill"><span>MEM 1:</span> AVOY KUMAR SINGH (S26CSEU3139)</div>
      <div class="member-pill"><span>MEM 2:</span> HANNU KUMAR GUPTA (S26CSEU3130)</div>
      <div class="member-pill"><span>MEM 3:</span> ANAND BASAPPA JAINAPUR (S26CSEU3140)</div>
      <div class="member-pill"><span>MEM 4:</span> SHOURYA GUPTA (S26CSEU3134)</div>
      <div class="member-pill"><span>MEM 5:</span> SAMIR KUMAR (S26CSEU3117)</div>
    </div>
  </header>
  <nav>{nav_html}</nav>
  <main>
    {banner_html}
    {body_html}
  </main>
</body>
</html>"""


ALL_CODE_FILES = (
    "README.txt", "main.py", "utils.py", "books.py", "members.py",
    "transactions.py", "analytics.py", "web_app.py", "tests/test_library.py",
    "data/books.csv", "data/members.csv", "data/transactions.csv",
    "render.yaml", "requirements.txt",
)


def build_all_code_text():
    parts = [
        "SMART LIBRARY MANAGEMENT AND RECOMMENDATION SYSTEM - ALL CODE",
        "=" * 72,
        "",
    ]
    for rel in ALL_CODE_FILES:
        path = os.path.join(utils.BASE_DIR, rel)
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8") as f:
            content = f.read().rstrip()
        parts.extend(["=" * 72, f"FILE: {rel}", "=" * 72, content, ""])
    return "\n".join(parts) + "\n"


class LibraryHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/download/all_code.txt":
            body = build_all_code_text().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="library_project_all_code.txt"')
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if parsed.path != "/":
            self.send_error(404, "Not Found")
            return
        params = parse_qs(parsed.query)
        tab = params.get("tab", ["books"])[0]
        if tab not in ("books", "members", "issue", "analytics", "report"):
            tab = "books"
        msg = params.get("msg", [""])[0]
        ok = params.get("ok", ["1"])[0] == "1"
        body = render_page(tab, msg=msg, ok=ok, query_params=params).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/action":
            self.send_error(404, "Not Found")
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        form = {k: v[0] for k, v in parse_qs(raw, keep_blank_values=True).items()}
        action = form.get("action", "")
        tab = form.get("tab", "books")
        ok, msg = False, "Unknown action."

        try:
            if action == "add_book":
                ok, msg = books.add_book(
                    form.get("book_id", ""),
                    form.get("title", ""),
                    form.get("author", ""),
                    form.get("genre", ""),
                    int(form.get("copies", "0")),
                )
            elif action == "update_book":
                copies_raw = form.get("copies", "").strip()
                copies = int(copies_raw) if copies_raw else None
                ok, msg = books.update_book(
                    form.get("book_id", ""),
                    form.get("title", ""),
                    form.get("author", ""),
                    form.get("genre", ""),
                    copies,
                )
            elif action == "delete_book":
                ok, msg = books.delete_book(form.get("book_id", ""))
            elif action == "register_member":
                ok, msg = members.register_member(
                    form.get("member_id", ""),
                    form.get("name", ""),
                    form.get("department", ""),
                    form.get("phone", ""),
                )
            elif action == "update_member":
                ok, msg = members.update_member(
                    form.get("member_id", ""),
                    form.get("name", ""),
                    form.get("department", ""),
                    form.get("phone", ""),
                )
            elif action == "delete_member":
                ok, msg = members.delete_member(form.get("member_id", ""))
            elif action == "issue_book":
                date_str = form.get("issue_date", "").strip()
                issue_dt = utils.parse_date(date_str) if date_str else None
                ok, msg = transactions.issue_book(
                    form.get("member_id", ""),
                    form.get("book_id", ""),
                    issue_dt,
                )
            elif action == "return_book":
                date_str = form.get("return_date", "").strip()
                return_dt = utils.parse_date(date_str) if date_str else None
                ok, msg = transactions.return_book(
                    form.get("member_id", ""),
                    form.get("book_id", ""),
                    return_dt,
                )
        except ValueError as exc:
            ok, msg = False, f"Invalid input: {exc}"

        query = urlencode({"tab": tab, "msg": msg, "ok": "1" if ok else "0"})
        self.send_response(303)
        self.send_header("Location", f"/?{query}")
        self.end_headers()

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    utils.ensure_data_files()
    server = ThreadingHTTPServer((HOST, PORT), LibraryHandler)
    print(f"Smart Library web UI running at http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
