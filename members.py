"""
members.py
Member management: register, update, delete, view and search members.
Data is stored in data/members.csv.
"""

import utils


# ---------------------------------------------------------------------------
# Loading and saving
# ---------------------------------------------------------------------------
def load_members():
    """Return all members as a dictionary: {member_id: member_record}."""
    return {row["member_id"]: row for row in utils.read_csv(utils.MEMBERS_FILE)}


def save_members(members):
    utils.write_csv(utils.MEMBERS_FILE, utils.MEMBER_FIELDS, list(members.values()))


# ---------------------------------------------------------------------------
# Logic functions
# ---------------------------------------------------------------------------
def register_member(member_id, name, department, phone):
    member_id = member_id.strip().upper()
    if not (member_id and name.strip() and department.strip()):
        return False, "ID, name and department cannot be empty."
    if not (phone.isdigit() and len(phone) == 10):
        return False, "Phone number must have exactly 10 digits."
    members = load_members()
    if member_id in members:
        return False, f"A member with ID {member_id} already exists."
    members[member_id] = {
        "member_id": member_id,
        "name": name.strip().title(),
        "department": department.strip().upper(),
        "phone": phone,
        "join_date": str(utils.today()),
    }
    save_members(members)
    return True, f"Member '{name.strip().title()}' registered with ID {member_id}."


def update_member(member_id, name="", department="", phone=""):
    """Update a member. Blank values mean 'keep the old value'."""
    member_id = member_id.strip().upper()
    members = load_members()
    if member_id not in members:
        return False, f"No member found with ID {member_id}."
    if phone and not (phone.isdigit() and len(phone) == 10):
        return False, "Phone number must have exactly 10 digits."
    member = members[member_id]
    if name.strip():
        member["name"] = name.strip().title()
    if department.strip():
        member["department"] = department.strip().upper()
    if phone:
        member["phone"] = phone
    save_members(members)
    return True, f"Member {member_id} updated."


def has_open_loans(member_id):
    """True if the member still holds at least one unreturned book."""
    for txn in utils.read_csv(utils.TRANSACTIONS_FILE):
        if txn["member_id"] == member_id and txn["return_date"] == "":
            return True
    return False


def delete_member(member_id):
    member_id = member_id.strip().upper()
    members = load_members()
    if member_id not in members:
        return False, f"No member found with ID {member_id}."
    if has_open_loans(member_id):
        return False, "This member cannot be deleted because books are still issued to them."
    del members[member_id]
    save_members(members)
    return True, f"Member {member_id} deleted."


def search_members(keyword):
    """Case-insensitive search in name, department and ID."""
    keyword = keyword.strip().lower()
    found = [m for m in load_members().values()
             if keyword in m["name"].lower()
             or keyword in m["department"].lower()
             or keyword in m["member_id"].lower()]
    return sorted(found, key=lambda m: m["member_id"])


def member_rows(member_list):
    return [(m["member_id"], m["name"], m["department"], m["phone"], m["join_date"])
            for m in member_list]


MEMBER_HEADERS = ["ID", "Name", "Department", "Phone", "Joined"]


# ---------------------------------------------------------------------------
# User-interface functions
# ---------------------------------------------------------------------------
def register_member_ui():
    print("\n--- Register a New Member ---")
    member_id = utils.get_id("Member ID (e.g. M007): ")
    name = utils.get_text("Name: ")
    department = utils.get_text("Department: ")
    phone = utils.get_phone("Phone (10 digits): ")
    print(" ", register_member(member_id, name, department, phone)[1])


def update_member_ui():
    print("\n--- Update a Member (press Enter to keep the old value) ---")
    member_id = utils.get_id("Member ID to update: ")
    name = utils.get_text("New name: ", allow_empty=True)
    department = utils.get_text("New department: ", allow_empty=True)
    phone = ""
    while True:
        phone = utils.get_text("New phone (10 digits): ", allow_empty=True)
        if phone == "" or (phone.isdigit() and len(phone) == 10):
            break
        print("  A phone number must have exactly 10 digits.")
    print(" ", update_member(member_id, name, department, phone)[1])


def delete_member_ui():
    print("\n--- Delete a Member ---")
    member_id = utils.get_id("Member ID to delete: ")
    if utils.confirm(f"Are you sure you want to delete {member_id}?"):
        print(" ", delete_member(member_id)[1])
    else:
        print("  Deletion cancelled.")


def view_members_ui():
    print("\n--- All Members ---")
    members = sorted(load_members().values(), key=lambda m: m["member_id"])
    utils.print_table(MEMBER_HEADERS, member_rows(members))


def search_members_ui():
    print("\n--- Search Members ---")
    keyword = utils.get_text("Search by name, department or ID: ")
    utils.print_table(MEMBER_HEADERS, member_rows(search_members(keyword)))


def members_menu():
    while True:
        print("\n===== MEMBER MANAGEMENT =====")
        print("1. Register member\n2. Update member\n3. Delete member")
        print("4. View all members\n5. Search members\n0. Back")
        choice = utils.get_choice("Enter choice: ", ("0", "1", "2", "3", "4", "5"))
        if choice == "0":
            return
        {"1": register_member_ui, "2": update_member_ui, "3": delete_member_ui,
         "4": view_members_ui, "5": search_members_ui}[choice]()
