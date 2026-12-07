SMART LIBRARY MANAGEMENT AND RECOMMENDATION SYSTEM
Course: Computational Thinking and Programming (2026CSAE100)
Language: Python 3 (only the standard library is required)

TEAM MEMBERS
    1. AVOY KUMAR SINGH       - S26CSEU3139
    2. HANNU KUMAR GUPTA      - S26CSEU3130
    3. ANAND BASAPPA JAINAPUR - S26CSEU3140
    4. SHOURYA GUPTA          - S26CSEU3134
    5. SAMIR KUMAR            - S26CSEU3117

HOW TO RUN
    python main.py

OPTIONAL
    pip install matplotlib      (only needed for the "popular books chart")

HOW TO RUN THE TESTS
    python -m unittest discover tests -v

FILES
    main.py          main menu, connects all modules
    utils.py         constants (loan days, fine, limit), CSV helpers, input validation
    books.py         add / update / delete / view / search books
    members.py       register / update / delete / view / search members
    transactions.py  issue and return books, due dates, fine calculation
    analytics.py     rankings, overdue list, recommendations, chart, monthly report
    data/            books.csv, members.csv, transactions.csv (sample data included)
    reports/         monthly TXT reports and the chart are saved here
    tests/           automated test cases (26 tests)

BUSINESS RULES (change them in utils.py)
    Loan period: 14 days | Fine: Rs. 2 per day late | Max 3 books per member

NOTE ON ISSUE/RETURN DATES
    When issuing or returning, press Enter to use today's date, or type a date
    (YYYY-MM-DD). Typing a date is useful for demonstrating fines.
