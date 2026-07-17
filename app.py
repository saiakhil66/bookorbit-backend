"""
app.py
BookOrbit Bookstore Dashboard - Flask REST API backend.

This backend implements the server side for every section that exists
in bookorbit-dashboard_7_.html (which is currently a static, front-end-only
mockup with hard-coded table rows):

    /api/auth/login             login page (admin + user cards)
    /api/books                  Book Management / Recent Books
    /api/orders                 Order Processing Console
    /api/discounts              Campaign Discount Structuring (coupons)
    /api/stationery             Stationery & Supplies
    /api/staff                  Staff Management
    /api/reports/summary        System Infrastructure Reports (cards)
    /api/recommendations/mood/<mood>   generateBooksByMood() widget
    /api/chat                   AI Core Engine chat panel
    /api/profile                Profile modal (name/email/phone/address)

Run:
    pip install -r requirements.txt
    python app.py
Server starts on http://localhost:5000
"""

from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS

from models import db, User, Book, Order, OrderItem, Discount, Stationery, Staff, MoodBook
from chatbot import get_bot_reply
from seed import run_seed

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///bookorbit.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
CORS(app)  # allow the HTML dashboard (served from anywhere) to call this API

with app.app_context():
    db.create_all()
    run_seed()


def error(msg, code=400):
    return jsonify({"success": False, "error": msg}), code


def ok(data=None, code=200):
    payload = {"success": True}
    if data is not None:
        payload["data"] = data
    return jsonify(payload), code


# ---------------------------------------------------------------------------
# Auth  (mirrors the two login cards: user + admin)
# ---------------------------------------------------------------------------
@app.route("/api/auth/login", methods=["POST"])
def login():
    payload = request.get_json(silent=True) or {}
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""

    user = User.query.filter(db.func.lower(User.email) == email).first()
    if not user or not user.check_password(password):
        return error("Invalid email or password", 401)

    user.login_count = (user.login_count or 0) + 1
    db.session.commit()
    return ok({"user": user.to_dict()})


@app.route("/api/auth/register", methods=["POST"])
def register():
    payload = request.get_json(silent=True) or {}
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""
    name = payload.get("name") or "New User"

    if not email or not password:
        return error("email and password are required")
    if User.query.filter(db.func.lower(User.email) == email).first():
        return error("An account with that email already exists", 409)

    user = User(name=name, email=email, role="user")
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return ok({"user": user.to_dict()}, 201)


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------
@app.route("/api/profile/<int:user_id>", methods=["GET", "PUT"])
def profile(user_id):
    user = User.query.get(user_id)
    if not user:
        return error("User not found", 404)

    if request.method == "GET":
        return ok(user.to_dict())

    payload = request.get_json(silent=True) or {}
    for field in ("name", "phone", "address"):
        if field in payload:
            setattr(user, field, payload[field])
    if payload.get("email"):
        user.email = payload["email"]
    db.session.commit()
    return ok(user.to_dict())


# ---------------------------------------------------------------------------
# Books
# ---------------------------------------------------------------------------
@app.route("/api/books", methods=["GET", "POST"])
def books_collection():
    if request.method == "GET":
        q = request.args.get("q", "").strip().lower()
        query = Book.query
        if q:
            like = f"%{q}%"
            query = query.filter(db.or_(Book.title.ilike(like), Book.author.ilike(like), Book.genre.ilike(like)))
        books = query.order_by(Book.id).all()
        return ok([b.to_dict() for b in books])

    payload = request.get_json(silent=True) or {}
    required = ("title", "author")
    if not all(payload.get(f) for f in required):
        return error("title and author are required")

    book = Book(
        title=payload["title"],
        author=payload["author"],
        genre=payload.get("genre", "General"),
        stock=int(payload.get("stock", 0)),
        price=float(payload.get("price", 0)),
        cover_seed=str(payload.get("cover_seed", "1")),
    )
    db.session.add(book)
    db.session.commit()
    return ok(book.to_dict(), 201)


@app.route("/api/books/<int:book_id>", methods=["GET", "PUT", "DELETE"])
def book_item(book_id):
    book = Book.query.get(book_id)
    if not book:
        return error("Book not found", 404)

    if request.method == "GET":
        return ok(book.to_dict())

    if request.method == "DELETE":
        db.session.delete(book)
        db.session.commit()
        return ok({"deleted": book_id})

    payload = request.get_json(silent=True) or {}
    for field in ("title", "author", "genre", "cover_seed"):
        if field in payload:
            setattr(book, field, payload[field])
    if "stock" in payload:
        book.stock = int(payload["stock"])
    if "price" in payload:
        book.price = float(payload["price"])
    db.session.commit()
    return ok(book.to_dict())


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------
@app.route("/api/orders", methods=["GET", "POST"])
def orders_collection():
    if request.method == "GET":
        q = request.args.get("q", "").strip().lower()
        query = Order.query
        if q:
            like = f"%{q}%"
            query = query.filter(db.or_(Order.reference.ilike(like), Order.customer_name.ilike(like)))
        orders = query.order_by(Order.id.desc()).all()
        return ok([o.to_dict() for o in orders])

    payload = request.get_json(silent=True) or {}
    customer_name = payload.get("customer_name")
    items = payload.get("items", [])  # [{book_id, quantity}]
    if not customer_name or not items:
        return error("customer_name and at least one item are required")

    next_seq = Order.query.count() + 8842
    order = Order(reference=f"#ORD-{next_seq}", customer_name=customer_name, status="Processing")
    db.session.add(order)
    db.session.flush()

    total = 0.0
    for entry in items:
        book = Book.query.get(entry.get("book_id"))
        if not book:
            continue
        qty = int(entry.get("quantity", 1))
        if book.stock < qty:
            return error(f"Not enough stock for '{book.title}'", 409)
        book.stock -= qty
        line_total = book.price * qty
        total += line_total
        db.session.add(OrderItem(order_id=order.id, book_id=book.id, title=book.title,
                                  quantity=qty, unit_price=book.price))

    order.total_value = round(total, 2)
    db.session.commit()
    return ok(order.to_dict(), 201)


@app.route("/api/orders/<int:order_id>", methods=["GET", "PUT", "DELETE"])
def order_item_route(order_id):
    order = Order.query.get(order_id)
    if not order:
        return error("Order not found", 404)

    if request.method == "GET":
        return ok(order.to_dict())

    if request.method == "DELETE":
        db.session.delete(order)
        db.session.commit()
        return ok({"deleted": order_id})

    payload = request.get_json(silent=True) or {}
    if "status" in payload:
        if payload["status"] not in Order.STATUSES:
            return error(f"status must be one of {Order.STATUSES}")
        order.status = payload["status"]
    db.session.commit()
    return ok(order.to_dict())


# ---------------------------------------------------------------------------
# Discounts / Coupons
# ---------------------------------------------------------------------------
@app.route("/api/discounts", methods=["GET", "POST"])
def discounts_collection():
    if request.method == "GET":
        return ok([d.to_dict() for d in Discount.query.order_by(Discount.id).all()])

    payload = request.get_json(silent=True) or {}
    code = (payload.get("code") or "").strip().upper()
    if not code:
        return error("code is required")
    if Discount.query.filter_by(code=code).first():
        return error("A coupon with that code already exists", 409)

    expires_at = None
    if payload.get("expires_at"):
        try:
            expires_at = datetime.fromisoformat(payload["expires_at"])
        except ValueError:
            return error("expires_at must be an ISO date string")

    discount = Discount(
        code=code,
        allocation_class=payload.get("allocation_class", "Storewide Systematic Bundle"),
        percent_off=float(payload.get("percent_off", 10)),
        is_active=bool(payload.get("is_active", True)),
        expires_at=expires_at,
    )
    db.session.add(discount)
    db.session.commit()
    return ok(discount.to_dict(), 201)


@app.route("/api/discounts/<int:discount_id>", methods=["PUT", "DELETE"])
def discount_item(discount_id):
    discount = Discount.query.get(discount_id)
    if not discount:
        return error("Coupon not found", 404)

    if request.method == "DELETE":
        db.session.delete(discount)
        db.session.commit()
        return ok({"deleted": discount_id})

    payload = request.get_json(silent=True) or {}
    if "percent_off" in payload:
        discount.percent_off = float(payload["percent_off"])
    if "is_active" in payload:
        discount.is_active = bool(payload["is_active"])
    if "allocation_class" in payload:
        discount.allocation_class = payload["allocation_class"]
    db.session.commit()
    return ok(discount.to_dict())


# ---------------------------------------------------------------------------
# Stationery
# ---------------------------------------------------------------------------
@app.route("/api/stationery", methods=["GET", "POST"])
def stationery_collection():
    if request.method == "GET":
        return ok([s.to_dict() for s in Stationery.query.order_by(Stationery.id).all()])

    payload = request.get_json(silent=True) or {}
    if not payload.get("name"):
        return error("name is required")

    next_seq = Stationery.query.count() + 101
    item = Stationery(
        item_code=payload.get("item_code", f"ST-{next_seq}"),
        name=payload["name"],
        category=payload.get("category", "General"),
        stock=int(payload.get("stock", 0)),
        price=float(payload.get("price", 0)),
    )
    db.session.add(item)
    db.session.commit()
    return ok(item.to_dict(), 201)


@app.route("/api/stationery/<int:item_id>", methods=["PUT", "DELETE"])
def stationery_item(item_id):
    item = Stationery.query.get(item_id)
    if not item:
        return error("Item not found", 404)

    if request.method == "DELETE":
        db.session.delete(item)
        db.session.commit()
        return ok({"deleted": item_id})

    payload = request.get_json(silent=True) or {}
    for field in ("name", "category", "item_code"):
        if field in payload:
            setattr(item, field, payload[field])
    if "stock" in payload:
        item.stock = int(payload["stock"])
    if "price" in payload:
        item.price = float(payload["price"])
    db.session.commit()
    return ok(item.to_dict())


# ---------------------------------------------------------------------------
# Staff
# ---------------------------------------------------------------------------
@app.route("/api/staff", methods=["GET", "POST"])
def staff_collection():
    if request.method == "GET":
        return ok([s.to_dict() for s in Staff.query.order_by(Staff.id).all()])

    payload = request.get_json(silent=True) or {}
    if not payload.get("name"):
        return error("name is required")

    member = Staff(
        name=payload["name"],
        phone=payload.get("phone"),
        email=payload.get("email"),
        role=payload.get("role", "Cashier"),
        is_active=bool(payload.get("is_active", True)),
    )
    db.session.add(member)
    db.session.commit()
    return ok(member.to_dict(), 201)


@app.route("/api/staff/<int:staff_id>", methods=["PUT", "DELETE"])
def staff_item(staff_id):
    member = Staff.query.get(staff_id)
    if not member:
        return error("Staff member not found", 404)

    if request.method == "DELETE":
        db.session.delete(member)
        db.session.commit()
        return ok({"deleted": staff_id})

    payload = request.get_json(silent=True) or {}
    for field in ("name", "phone", "email", "role"):
        if field in payload:
            setattr(member, field, payload[field])
    if "is_active" in payload:
        member.is_active = bool(payload["is_active"])
    db.session.commit()
    return ok(member.to_dict())


# ---------------------------------------------------------------------------
# Reports  (the summary cards on the dashboard + reports tab)
# ---------------------------------------------------------------------------
@app.route("/api/reports/summary", methods=["GET"])
def reports_summary():
    total_books = db.session.query(db.func.coalesce(db.func.sum(Book.stock), 0)).scalar()
    active_staff = Staff.query.filter_by(is_active=True).count()
    total_logins = db.session.query(db.func.coalesce(db.func.sum(User.login_count), 0)).scalar()
    total_orders = Order.query.count()
    low_stock = Book.query.filter(Book.stock < Book.LOW_STOCK_THRESHOLD).count()

    return ok({
        "total_book_assets": int(total_books),
        "active_staff": active_staff,
        "login_count": int(total_logins),
        "purchase_count": total_orders,
        "low_stock_warnings": low_stock,
    })


# ---------------------------------------------------------------------------
# Mood-based recommendations (generateBooksByMood widget)
# ---------------------------------------------------------------------------
@app.route("/api/recommendations/mood/<mood>", methods=["GET"])
def recommendations_by_mood(mood):
    mood = mood.lower()
    if mood not in MoodBook.MOODS:
        return error(f"mood must be one of {MoodBook.MOODS}")
    books = MoodBook.query.filter_by(mood=mood).all()
    return ok([b.to_dict() for b in books])


# ---------------------------------------------------------------------------
# Chat (AI Core Engine panel)
# ---------------------------------------------------------------------------
@app.route("/api/chat", methods=["POST"])
def chat():
    payload = request.get_json(silent=True) or {}
    message = payload.get("message", "")
    if not message.strip():
        return error("message is required")
    reply = get_bot_reply(message)
    return ok({"reply": reply})


@app.route("/api/health", methods=["GET"])
def health():
    return ok({"status": "up"})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
