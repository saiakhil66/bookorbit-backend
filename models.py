"""
models.py
Database models for the BookOrbit Bookstore Dashboard backend.

Each model mirrors a table/section that already exists (with hard-coded
demo rows) inside bookorbit-dashboard_7_.html:
    - Books                -> "Book Management" / "Recent Books"
    - Orders                -> "Order Processing Console"
    - Discounts / Coupons  -> "Campaign Discount Structuring"
    - Stationery            -> "Stationery & Supplies"
    - Staff                 -> "Staff Management"
    - MoodBook             -> the `bookDatabase` JS object used by
                               generateBooksByMood()
    - User                  -> admin / customer login accounts
"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(db.Model):
    """Admin & customer accounts (the two login cards on the login page)."""
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), default="Admin")
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    address = db.Column(db.String(255))
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="user")  # "admin" or "user"
    login_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "address": self.address,
            "role": self.role,
            "login_count": self.login_count,
        }


class Book(db.Model):
    """Rows shown in 'Book Management' and 'Recent Books'."""
    __tablename__ = "books"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(150), nullable=False)
    genre = db.Column(db.String(100), default="General")
    stock = db.Column(db.Integer, default=0)
    price = db.Column(db.Float, default=0.0)
    cover_seed = db.Column(db.String(20), default="1")  # picsum.photos seed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    LOW_STOCK_THRESHOLD = 5

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "author": self.author,
            "genre": self.genre,
            "stock": self.stock,
            "price": self.price,
            "cover_url": f"https://picsum.photos/50/70?{self.cover_seed}",
            "low_stock": self.stock < self.LOW_STOCK_THRESHOLD,
        }


class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey("books.id"))
    title = db.Column(db.String(200))
    quantity = db.Column(db.Integer, default=1)
    unit_price = db.Column(db.Float, default=0.0)

    def to_dict(self):
        return {
            "id": self.id,
            "book_id": self.book_id,
            "title": self.title,
            "quantity": self.quantity,
            "unit_price": self.unit_price,
        }


class Order(db.Model):
    """Rows shown in 'Order Processing Console'."""
    __tablename__ = "orders"

    STATUSES = ("Processing", "Dispatched", "Delivered", "Cancelled", "Returned")

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(30), unique=True)  # e.g. #ORD-8842
    customer_name = db.Column(db.String(150), nullable=False)
    status = db.Column(db.String(30), default="Processing")
    total_value = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    items = db.relationship("OrderItem", backref="order", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "customer_name": self.customer_name,
            "items_count": sum(i.quantity for i in self.items) or len(self.items),
            "total_value": self.total_value,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "items": [i.to_dict() for i in self.items],
        }


class Discount(db.Model):
    """Rows shown in 'Campaign Discount Structuring' (coupons)."""
    __tablename__ = "discounts"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(40), unique=True, nullable=False)  # ORBIT10
    allocation_class = db.Column(db.String(150))  # e.g. "Storewide Systematic Bundle"
    percent_off = db.Column(db.Float, default=0.0)
    is_active = db.Column(db.Boolean, default=True)
    expires_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "allocation_class": self.allocation_class,
            "percent_off": self.percent_off,
            "status": "Active Pipeline" if self.is_active else "Terminated",
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
        }


class Stationery(db.Model):
    """Rows shown in 'Stationery & Supplies'."""
    __tablename__ = "stationery"

    id = db.Column(db.Integer, primary_key=True)
    item_code = db.Column(db.String(20), unique=True)  # ST-101
    name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(100))
    stock = db.Column(db.Integer, default=0)
    price = db.Column(db.Float, default=0.0)

    def to_dict(self):
        return {
            "id": self.id,
            "item_code": self.item_code,
            "name": self.name,
            "category": self.category,
            "stock": self.stock,
            "price": self.price,
            "stock_value": round(self.stock * self.price, 2),
        }


class Staff(db.Model):
    """Rows shown in 'Staff Management'."""
    __tablename__ = "staff"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(150))
    role = db.Column(db.String(80), default="Cashier")  # Manager / Cashier / Store Keeper
    is_active = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "phone": self.phone,
            "email": self.email,
            "role": self.role,
            "status": "Active" if self.is_active else "Inactive",
        }


class MoodBook(db.Model):
    """Backs the mood-based recommendation widget (generateBooksByMood)."""
    __tablename__ = "mood_books"

    MOODS = ("happy", "inspired", "stressed", "adventurous", "curious", "cozy")

    id = db.Column(db.Integer, primary_key=True)
    mood = db.Column(db.String(30), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(150))
    cover_seed = db.Column(db.String(20), default="1")
    tag = db.Column(db.String(100))

    def to_dict(self):
        return {
            "title": self.title,
            "author": self.author,
            "cover_url": f"https://picsum.photos/45/65?{self.cover_seed}",
            "tag": self.tag,
        }
