"""
test_library.py
Automated tests for the Library Management System.
Run from the project folder with:   python -m unittest discover tests -v

Every test uses a temporary folder, so your real data files are never touched.
"""

import os
import sys
import tempfile
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import utils
import books
import members
import transactions
import analytics


class LibraryTestCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        utils.DATA_DIR = os.path.join(self.temp.name, "data")
        utils.REPORT_DIR = os.path.join(self.temp.name, "reports")
        utils.ensure_data_files()
        books.add_book("B001", "Python Basics", "Author A", "Programming", 2)
        books.add_book("B002", "Space Story", "Author B", "Science", 1)
        books.add_book("B003", "Data Tools", "Author C", "Programming", 3)
        books.add_book("B004", "Old Tales", "Author D", "History", 2)
        books.add_book("B005", "More Python", "Author E", "Programming", 2)
        members.register_member("M001", "Asha", "CSE", "9999999991")
        members.register_member("M002", "Bhanu", "ECE", "9999999992")

    def tearDown(self):
        self.temp.cleanup()

    def available(self, book_id):
        return books.load_books()[book_id]["available_copies"]


class TestBooks(LibraryTestCase):
    def test_01_add_valid_book(self):
        ok, _ = books.add_book("B100", "New Book", "Someone", "Fiction", 2)
        self.assertTrue(ok)
        self.assertIn("B100", books.load_books())

    def test_02_duplicate_book_id_rejected(self):
        ok, _ = books.add_book("B001", "Another", "X", "Fiction", 1)
        self.assertFalse(ok)

    def test_03_zero_copies_rejected(self):
        ok, _ = books.add_book("B101", "Zero", "X", "Fiction", 0)
        self.assertFalse(ok)

    def test_04_search_by_title_and_genre(self):
        self.assertEqual(len(books.search_books("python", "title")), 2)
        self.assertEqual(len(books.search_books("science", "genre")), 1)

    def test_05_cannot_delete_issued_book(self):
        transactions.issue_book("M001", "B001")
        ok, _ = books.delete_book("B001")
        self.assertFalse(ok)

    def test_06_update_total_copies_keeps_issued_count(self):
        transactions.issue_book("M001", "B001")
        books.update_book("B001", total_copies=5)
        book = books.load_books()["B001"]
        self.assertEqual((book["total_copies"], book["available_copies"]), (5, 4))


class TestMembers(LibraryTestCase):
    def test_07_invalid_phone_rejected(self):
        ok, _ = members.register_member("M009", "Test", "CSE", "12345")
        self.assertFalse(ok)

    def test_08_duplicate_member_rejected(self):
        ok, _ = members.register_member("M001", "Again", "CSE", "9999999999")
        self.assertFalse(ok)

    def test_09_cannot_delete_member_with_open_loan(self):
        transactions.issue_book("M001", "B001")
        ok, _ = members.delete_member("M001")
        self.assertFalse(ok)


class TestIssueReturn(LibraryTestCase):
    def test_10_issue_reduces_copies_and_sets_due_date(self):
        ok, _ = transactions.issue_book("M001", "B001", date(2026, 10, 1))
        self.assertTrue(ok)
        self.assertEqual(self.available("B001"), 1)
        self.assertEqual(transactions.load_transactions()[0]["due_date"], "2026-10-15")

    def test_11_no_copies_available(self):
        transactions.issue_book("M001", "B002")
        ok, _ = transactions.issue_book("M002", "B002")
        self.assertFalse(ok)

    def test_12_fourth_book_rejected(self):
        for book_id in ("B001", "B003", "B004"):
            self.assertTrue(transactions.issue_book("M001", book_id)[0])
        ok, _ = transactions.issue_book("M001", "B005")
        self.assertFalse(ok)

    def test_13_same_book_twice_rejected(self):
        transactions.issue_book("M001", "B001")
        ok, _ = transactions.issue_book("M001", "B001")
        self.assertFalse(ok)

    def test_14_unknown_ids_rejected(self):
        self.assertFalse(transactions.issue_book("M777", "B001")[0])
        self.assertFalse(transactions.issue_book("M001", "B777")[0])

    def test_15_return_on_time_no_fine(self):
        transactions.issue_book("M001", "B001", date(2026, 10, 1))
        ok, _ = transactions.return_book("M001", "B001", date(2026, 10, 15))
        self.assertTrue(ok)
        self.assertEqual(int(transactions.load_transactions()[0]["fine"]), 0)
        self.assertEqual(self.available("B001"), 2)

    def test_16_return_five_days_late_fine_is_10(self):
        transactions.issue_book("M001", "B001", date(2026, 10, 1))
        transactions.return_book("M001", "B001", date(2026, 10, 20))
        self.assertEqual(int(transactions.load_transactions()[0]["fine"]), 10)

    def test_17_return_book_never_issued(self):
        ok, _ = transactions.return_book("M001", "B001")
        self.assertFalse(ok)

    def test_18_return_before_issue_date_rejected(self):
        transactions.issue_book("M001", "B001", date(2026, 10, 10))
        ok, _ = transactions.return_book("M001", "B001", date(2026, 10, 5))
        self.assertFalse(ok)

    def test_19_calculate_fine_function(self):
        due = date(2026, 10, 15)
        self.assertEqual(transactions.calculate_fine(due, date(2026, 10, 15)), 0)
        self.assertEqual(transactions.calculate_fine(due, date(2026, 10, 14)), 0)
        self.assertEqual(transactions.calculate_fine(due, date(2026, 10, 18)), 6)


class TestAnalytics(LibraryTestCase):
    def borrow(self, member, book, issue, ret):
        transactions.issue_book(member, book, issue)
        transactions.return_book(member, book, ret)

    def test_20_popularity_ranking_order(self):
        self.borrow("M001", "B001", date(2026, 9, 1), date(2026, 9, 5))
        self.borrow("M002", "B001", date(2026, 9, 2), date(2026, 9, 6))
        self.borrow("M001", "B002", date(2026, 9, 8), date(2026, 9, 9))
        top = analytics.popular_books(5)
        self.assertEqual([row[0] for row in top], ["B001", "B002"])
        self.assertEqual(top[0][3], 2)

    def test_21_recommendation_skips_borrowed_and_uses_genre(self):
        self.borrow("M001", "B001", date(2026, 9, 1), date(2026, 9, 5))   # Programming
        self.borrow("M002", "B003", date(2026, 9, 2), date(2026, 9, 6))   # Programming
        reason, rows = analytics.recommend_books("M001")
        ids = [row[0] for row in rows]
        self.assertNotIn("B001", ids)
        self.assertEqual(ids[0], "B003")            # popular Programming book first
        self.assertIn("Programming", reason)

    def test_22_overdue_detection(self):
        transactions.issue_book("M001", "B001", date(2026, 9, 1))        # due 2026-09-15
        rows = analytics.overdue_list(date(2026, 9, 20))
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0][6], rows[0][7]), (5, 10))

    def test_23_readers_also_borrowed(self):
        self.borrow("M001", "B001", date(2026, 9, 1), date(2026, 9, 5))
        self.borrow("M001", "B004", date(2026, 9, 6), date(2026, 9, 8))
        title, rows = analytics.readers_also_borrowed("B001")
        self.assertEqual(rows[0][0], "B004")

    def test_24_monthly_report_file_created_with_totals(self):
        self.borrow("M001", "B001", date(2026, 9, 1), date(2026, 9, 20))  # 5 days late -> Rs. 10
        ok, text, path = analytics.generate_monthly_report("2026-09")
        self.assertTrue(ok)
        self.assertTrue(os.path.exists(path))
        self.assertIn("Books issued           : 1", text)
        self.assertIn("Fines collected        : Rs. 10", text)

    def test_25_invalid_month_rejected(self):
        ok, _, path = analytics.generate_monthly_report("September")
        self.assertFalse(ok)


class TestFiles(unittest.TestCase):
    def test_26_missing_csv_files_created_with_headers(self):
        with tempfile.TemporaryDirectory() as folder:
            utils.DATA_DIR = os.path.join(folder, "data")
            utils.REPORT_DIR = os.path.join(folder, "reports")
            utils.ensure_data_files()
            for name in (utils.BOOKS_FILE, utils.MEMBERS_FILE, utils.TRANSACTIONS_FILE):
                self.assertTrue(os.path.exists(utils.file_path(name)))
            self.assertEqual(books.load_books(), {})


if __name__ == "__main__":
    unittest.main()
