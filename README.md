# BookOrbit Dashboard — Python Backend

A Flask + SQLite REST API built to power `bookorbit-dashboard_7_.html`,
which currently ships as a static front-end mockup (hard-coded table rows,
a canned JS chatbot, and a client-side `bookDatabase` object). This backend
gives every one of those sections a real, persistent data source.

## Setup

```bash
cd bookorbit_backend
pip install -r requirements.txt
python app.py
```

The API starts on `http://localhost:5000` and auto-creates/seeds
`bookorbit.db` (SQLite) on first run with the same demo rows already in
the HTML (Atomic Habits, Deep Work, The Alchemist, the two demo orders,
the ORBIT10/BOOKWORM25 coupons, the 3 staff members, the mood
recommendation lists, and the admin/guest logins).

## Demo credentials (seeded, match the login page)

| Role  | Email                 | Password  |
|-------|-----------------------|-----------|
| Admin | admin@bookstore.com   | password  |
| User  | guest@bookorbit.com   | guestpass |

## Endpoints

| Method | Path                                   | Maps to                          |
|--------|-----------------------------------------|-----------------------------------|
| POST   | `/api/auth/login`                       | Login page (admin/user cards)     |
| POST   | `/api/auth/register`                    | New account creation               |
| GET/PUT| `/api/profile/<user_id>`                | Profile modal                      |
| GET/POST | `/api/books`                          | Book Management / Recent Books    |
| GET/PUT/DELETE | `/api/books/<id>`                | Edit/delete a book                |
| GET/POST | `/api/orders`                         | Order Processing Console          |
| GET/PUT/DELETE | `/api/orders/<id>`               | View/update status/cancel order   |
| GET/POST | `/api/discounts`                      | Campaign Discount Structuring     |
| PUT/DELETE | `/api/discounts/<id>`               | Update/terminate a coupon         |
| GET/POST | `/api/stationery`                     | Stationery & Supplies             |
| PUT/DELETE | `/api/stationery/<id>`              | Update/remove stationery item     |
| GET/POST | `/api/staff`                          | Staff Management                  |
| PUT/DELETE | `/api/staff/<id>`                   | Update/deactivate staff            |
| GET    | `/api/reports/summary`                  | Reports tab summary cards          |
| GET    | `/api/recommendations/mood/<mood>`      | Mood-based book widget (`happy`, `inspired`, `stressed`, `adventurous`, `curious`, `cozy`) |
| POST   | `/api/chat`                             | AI chat panel (`{"message": "..."}`) |
| GET    | `/api/health`                           | Health check                       |

All responses are JSON of the form `{"success": true, "data": ...}` or
`{"success": false, "error": "..."}`.

### Example requests

```bash
# Log in
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@bookstore.com","password":"password"}'

# List books
curl http://localhost:5000/api/books

# Add a book
curl -X POST http://localhost:5000/api/books \
  -H "Content-Type: application/json" \
  -d '{"title":"Sapiens","author":"Yuval Noah Harari","genre":"History","stock":25,"price":599}'

# Place an order
curl -X POST http://localhost:5000/api/orders \
  -H "Content-Type: application/json" \
  -d '{"customer_name":"Aditi Verma","items":[{"book_id":1,"quantity":2}]}'

# Mood recommendations
curl http://localhost:5000/api/recommendations/mood/curious

# Chat
curl -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"any bestsellers?"}'
```

## Wiring it into the existing HTML

The dashboard currently renders everything client-side with static
markup. To connect it to this backend, replace the hard-coded `<tbody>`
rows and the `getBotReply()` / `bookDatabase` lookups with `fetch()` calls
against the endpoints above, e.g.:

```javascript
async function loadBooks(){
  const res = await fetch('http://localhost:5000/api/books');
  const { data } = await res.json();
  // render data into the Book Management table
}

async function sendChatMessage(){
  const res = await fetch('http://localhost:5000/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message: text })
  });
  const { data } = await res.json();
  appendBotMessage(data.reply, true);
}
```

## Project structure

```
bookorbit_backend/
├── app.py          # Flask routes / REST API
├── models.py       # SQLAlchemy models (Book, Order, Discount, Staff, ...)
├── seed.py         # Seeds the DB with the same demo rows as the HTML
├── chatbot.py      # 1:1 Python port of the JS getBotReply() engine
├── requirements.txt
└── README.md
```
