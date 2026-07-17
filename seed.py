"""
seed.py
Populates a fresh database with the same demo data that is hard-coded
into the dashboard HTML tables, so the API responses match the mockup
out of the box.
"""

from datetime import datetime, timedelta
from models import db, User, Book, Order, OrderItem, Discount, Stationery, Staff, MoodBook


def run_seed():
    if User.query.first():
        return  # already seeded

    # ---- Users (login cards: admin / guest) ----
    admin = User(name="Admin", email="admin@bookstore.com", role="admin", login_count=1240)
    admin.set_password("password")

    guest = User(name="Guest", email="guest@bookorbit.com", role="user", login_count=1)
    guest.set_password("guestpass")

    db.session.add_all([admin, guest])

    # ---- Books ----
    books = [
        Book(title="Atomic Habits", author="James Clear", genre="Self Help", stock=32, price=499, cover_seed="1"),
        Book(title="Deep Work", author="Cal Newport", genre="Productivity", stock=20, price=599, cover_seed="2"),
        Book(title="The Alchemist", author="Paulo Coelho", genre="Novel", stock=18, price=399, cover_seed="3"),
    ]
    db.session.add_all(books)
    db.session.flush()  # get book ids

    # ---- Orders ----
    order1 = Order(reference="#ORD-8842", customer_name="Karan Malhotra", status="Dispatched", total_value=1098)
    order2 = Order(reference="#ORD-8843", customer_name="Sneha Roy", status="Processing", total_value=399)
    db.session.add_all([order1, order2])
    db.session.flush()

    db.session.add_all([
        OrderItem(order_id=order1.id, book_id=books[0].id, title=books[0].title, quantity=2, unit_price=499),
        OrderItem(order_id=order2.id, book_id=books[2].id, title=books[2].title, quantity=1, unit_price=399),
    ])

    # ---- Discounts / coupons ----
    db.session.add_all([
        Discount(code="ORBIT10", allocation_class="Storewide Systematic Bundle", percent_off=10,
                  is_active=True, expires_at=datetime.utcnow() + timedelta(days=30)),
        Discount(code="BOOKWORM25", allocation_class="Premium Fiction Guild", percent_off=25,
                  is_active=False, expires_at=datetime.utcnow() - timedelta(days=5)),
    ])

    # ---- Stationery ----
    db.session.add_all([
        Stationery(item_code="ST-101", name="Moleskine Classic Notebook", category="Journals", stock=45, price=899),
        Stationery(item_code="ST-102", name="Parker Vector Rollerball", category="Writing Instruments", stock=12, price=450),
    ])

    # ---- Staff ----
    db.session.add_all([
        Staff(name="Rahul Sharma", phone="9876543210", email="rahul@gmail.com", role="Manager", is_active=True),
        Staff(name="Priya Reddy", phone="9123456780", email="priya@gmail.com", role="Cashier", is_active=True),
        Staff(name="Arjun Kumar", phone="9988776655", email="arjun@gmail.com", role="Store Keeper", is_active=False),
    ])

    # ---- Mood-based recommendations (bookDatabase JS object) ----
    mood_data = {
        "happy": [
            ("The Midnight Library", "Matt Haig", "19", "Joyful Uplifting"),
            ("The Blue Castle", "L.M. Montgomery", "20", "Pure Happiness"),
            ("The Hundred-Year-Old Man", "Jonas Jonasson", "21", "Hilarious Adventure"),
        ],
        "inspired": [
            ("Atomic Habits", "James Clear", "1", "Highly Motivating"),
            ("The Alchemist", "Paulo Coelho", "3", "Dream Chasing"),
            ("Can't Hurt Me", "David Goggins", "4", "Mindset Overhaul"),
        ],
        "stressed": [
            ("Deep Work", "Cal Newport", "2", "Focus Blueprint"),
            ("The Thing About Jellyfish", "Ali Benjamin", "5", "Calming Narrative"),
            ("A New Earth", "Eckhart Tolle", "6", "Zen & Peace"),
        ],
        "adventurous": [
            ("The Hobbit", "J.R.R. Tolkien", "7", "Epic Journey"),
            ("Into thin Air", "Jon Krakauer", "8", "Survival Thrill"),
            ("Treasure Island", "R.L. Stevenson", "9", "Classic Quest"),
        ],
        "curious": [
            ("Sapiens", "Yuval Noah Harari", "13", "Mind Expanding"),
            ("The Silent Patient", "Alex Michaelides", "14", "Thrilling Mystery"),
            ("G\u00f6del, Escher, Bach", "Douglas Hofstadter", "15", "Deep Concept"),
        ],
        "cozy": [
            ("The House in the Cerulean Sea", "TJ Klune", "16", "Heartwarming Tale"),
            ("A Man Called Ove", "Fredrik Backman", "17", "Wholesome & Sweet"),
            ("Sweet Bean Paste", "Durian Sukegawa", "18", "Comforting Read"),
        ],
    }
    for mood, entries in mood_data.items():
        for title, author, seed, tag in entries:
            db.session.add(MoodBook(mood=mood, title=title, author=author, cover_seed=seed, tag=tag))

    db.session.commit()
