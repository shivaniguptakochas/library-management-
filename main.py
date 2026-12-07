"""
main.py
Smart Library Management and Recommendation System
Course: Computational Thinking and Programming (2026CSAE100)

Run with:  python main.py
"""

import utils
from books import books_menu
from members import members_menu
from transactions import transactions_menu
from analytics import analytics_menu, report_ui


def main_menu():
    utils.ensure_data_files()
    print("=" * 50)
    print("   SMART LIBRARY MANAGEMENT SYSTEM")
    print("=" * 50)
    print("Team Members:")
    print("  1. AVOY KUMAR SINGH       (S26CSEU3139)")
    print("  2. HANNU KUMAR GUPTA      (S26CSEU3130)")
    print("  3. ANAND BASAPPA JAINAPUR (S26CSEU3140)")
    print("  4. SHOURYA GUPTA          (S26CSEU3134)")
    print("  5. SAMIR KUMAR            (S26CSEU3117)")
    print("-" * 50)
    print(f"Rules: loan period {utils.LOAN_DAYS} days | fine Rs. {utils.FINE_PER_DAY}/day | "
          f"max {utils.MAX_BOOKS_PER_MEMBER} books per member")
    while True:
        print("\n========== MAIN MENU ==========")
        print("1. Book Management")
        print("2. Member Management")
        print("3. Issue / Return Books")
        print("4. Analytics & Recommendations")
        print("5. Monthly Report")
        print("0. Exit")
        choice = utils.get_choice("Enter choice: ", ("0", "1", "2", "3", "4", "5"))
        if choice == "0":
            print("\nThank you for using the Library Management System. Goodbye!")
            return
        {"1": books_menu, "2": members_menu, "3": transactions_menu,
         "4": analytics_menu, "5": report_ui}[choice]()


if __name__ == "__main__":
    try:
        main_menu()
    except (KeyboardInterrupt, EOFError):
        print("\n\nProgram closed. Your data has been saved. Goodbye!")
