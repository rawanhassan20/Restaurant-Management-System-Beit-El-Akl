# Bayt Al-Akel — Flask REST API Backend

A complete REST API that connects the **Bayt Al-Akel** restaurant frontend to the MySQL database.

---

## 1 — Quick Start

### Prerequisites
- Python 3.10+
- MySQL 8 / MariaDB 10.6+
- The database already created from the SQL script (`resturant_management_system`)

### Install & Run

```bash
# 1. Enter the project directory
cd bayt-al-akel-backend

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure the database connection
cp .env.example .env
#    → open .env and fill in DB_HOST, DB_USER, DB_PASSWORD, etc.

# 5. Start the server
python app.py
#    Server starts at http://localhost:5000
```

---

## 2 — Serving the Frontend Together

The simplest way to avoid CORS issues in development is to serve the HTML
file through Flask by placing it next to `app.py`:

```
bayt-al-akel-backend/
├── app.py
├── bayt-al-akel-final.html   ← copy your HTML here
└── ...
```

Add this route to `app.py`:

```python
from flask import send_file

@app.route("/")
def index():
    return send_file("bayt-al-akel-final.html")
```

Then open `http://localhost:5000` in your browser.

---

## 3 — API Reference

All endpoints return JSON in the shape:

```json
{ "success": true,  "data": <payload> }
{ "success": false, "message": "<error message>" }
```

Sessions are cookie-based (Flask sessions). The frontend must be served
from the same origin, or credentials must be allowed in CORS.

---

### Authentication

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/auth/register` | Register a new customer |
| POST | `/api/auth/login` | Login (customer or manager) |
| POST | `/api/auth/logout` | Clear session |
| GET | `/api/auth/me` | Get current session user |

**POST /api/auth/register**
```json
{ "name":"Ahmed", "username":"ahmed_h", "email":"a@x.com",
  "password":"secret", "phone":"010...", "address":"Cairo" }
```

**POST /api/auth/login**
```json
{ "identifier": "ahmed_h",   // email OR username
  "password":   "secret",
  "role":       "customer"   // or "manager"
}
```

---

### Menu

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/menu` | — | All menu items (`?category_id=2` to filter) |
| GET | `/api/menu/<id>` | — | Single item |
| POST | `/api/menu` | Manager | Create item |
| PUT | `/api/menu/<id>` | Manager | Update item |
| DELETE | `/api/menu/<id>` | Manager | Delete item |

---

### Categories

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/categories` | — | All categories |

---

### Orders

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/orders` | Required | All (manager) / own (customer) |
| POST | `/api/orders` | Required | Place a new order |
| GET | `/api/orders/<id>` | Required | Single order with items |
| PUT | `/api/orders/<id>/status` | Manager | Update order status |
| GET | `/api/orders/latest-delivery` | Required | Latest delivery for tracking |

**POST /api/orders**
```json
{
  "order_type": "Delivery",
  "delivery_address": "5 Tahrir St, Cairo",
  "items": [
    { "item_id": 21, "quantity": 2 },
    { "item_id": 35, "quantity": 1 }
  ]
}
```
`order_type` must be one of `"Dine-in"`, `"Takeaway"`, `"Delivery"`.

---

### Table Reservations

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/tables` | — | All tables (`?type=Vip` to filter) |
| GET | `/api/tables/<table_number>/availability` | — | Check availability |
| GET | `/api/reservations` | Required | All (manager) / own (customer) |
| POST | `/api/reservations` | Required | Make a reservation |
| PUT | `/api/reservations/<id>` | Required | Update reservation |
| DELETE | `/api/reservations/<id>` | Required | Cancel reservation |

**GET /api/tables/T03/availability?datetime=2026-05-10T19:00**

```json
{ "success": true, "data": { "table_number": "T03", "available": true, "table": {...} } }
```

**POST /api/reservations**
```json
{
  "table_number": "T03",
  "guests": 4,
  "datetime": "2026-05-10T19:00",
  "notes": "Birthday celebration",
  "reservation_type": "Online"
}
```

---

### Reviews

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/reviews` | — | All reviews |
| POST | `/api/reviews` | Required | Submit a review |

**POST /api/reviews**
```json
{
  "food_rating": 5,
  "service_rating": 4,
  "delivery_rating": null,
  "comment": "Amazing food!",
  "order_id": 7
}
```

---

### Invoices

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/invoices` | Required | All (manager) / own (customer) |
| GET | `/api/invoices/<id>` | Required | Single invoice |
| PUT | `/api/invoices/<id>/payment` | Manager | Update payment status/method |

---

### Customers

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/customers` | Manager | All customers |
| GET | `/api/customers/<id>` | Required | Own or any (manager) |
| PUT | `/api/customers/<id>` | Required | Update own profile or any (manager) |

---

### Employees

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/employees` | Manager | All employees |
| POST | `/api/employees` | Manager | Add employee |
| PUT | `/api/employees/<id>` | Manager | Update employee |
| DELETE | `/api/employees/<id>` | Manager | Deactivate employee |

---

### Offers

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/offers` | — | Active offers |
| POST | `/api/offers` | Manager | Create offer |
| DELETE | `/api/offers/<id>` | Manager | Delete offer |

---

### Dashboard

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/dashboard/stats` | Manager | KPIs, recent orders, top items |

---

### Health Check

```
GET /api/health
→ { "success": true, "data": { "status": "ok", "db": "connected" } }
```

---

## 4 — Frontend Integration Notes

The HTML frontend already calls these endpoints natively:

| Frontend action | API call |
|----------------|---------|
| Place order | `POST /api/orders` |
| Track delivery | `GET /api/orders/latest-delivery` |
| Check table | `GET /api/tables/<num>/availability` |
| Make reservation | `POST /api/reservations` |
| Submit review | `POST /api/reviews` |

No changes to the HTML are required — the backend is already aligned
with every `fetch()` call in the frontend.

---

## 5 — Project Structure

```
bayt-al-akel-backend/
├── app.py            ← Flask application + all route handlers
├── requirements.txt  ← Python dependencies
├── .env.example      ← Environment variable template
└── README.md         ← This file
```

---

## 6 — Deployment Tips

- Use **Gunicorn** in production: `gunicorn -w 4 app:app`
- Put **Nginx** in front as a reverse proxy
- Store the `.env` file outside the repo; never commit it
- Enable HTTPS and set `SESSION_COOKIE_SECURE=True` in production
