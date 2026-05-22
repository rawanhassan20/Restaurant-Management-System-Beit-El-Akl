
from flask import Flask, request, jsonify, session, send_file
from flask_cors import CORS
import mysql.connector
from mysql.connector import pooling
import os
import hashlib
from functools import wraps
from datetime import datetime, timedelta
from dotenv import load_dotenv
import json
import logging

load_dotenv()

# configure simple logging to stdout for debugging
logging.basicConfig(level=logging.INFO)

# ─────────────────────────────────────────────
# Custom JSON encoder for datetime
# ─────────────────────────────────────────────
class CustomJSONEncoder(json.JSONEncoder):
    def default(self, o):
        if isinstance(o, datetime):
            return o.isoformat()
        return super().default(o)

# ─────────────────────────────────────────────
# App setup
# ─────────────────────────────────────────────
app = Flask(__name__, static_folder="bayt-al-akel", static_url_path="")
app.json_encoder = CustomJSONEncoder
app.secret_key = os.getenv("SECRET_KEY", "bayt-al-akel-secret-2026")
CORS(app, supports_credentials=True)

# ─────────────────────────────────────────────
# Database connection pool
# ─────────────────────────────────────────────
DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "127.0.0.1"),
    "port":     int(os.getenv("DB_PORT", 3306)),
    "user":     os.getenv("DB_USER", "root"),
    "password": os.getenv ("DB_PASSWORD", "root"),
    "database": os.getenv("DB_NAME", "resturant_management_system"),
    "charset":  "utf8mb4",
}

connection_pool = None

def init_connection_pool(retries=3, delay_seconds=2, pool_name="bayt_pool", pool_size=10):
    """Initialize or re-initialize the global connection pool with retries."""
    global connection_pool
    last_exc = None
    for attempt in range(1, retries + 1):
        try:
            connection_pool = pooling.MySQLConnectionPool(
                pool_name=pool_name,
                pool_size=pool_size,
                **DB_CONFIG,
            )
            print(f"[INFO] DB connection pool initialized (attempt {attempt}).")
            return True
        except Exception as e:
            last_exc = e
            print(f"[WARNING] Could not create connection pool (attempt {attempt}): {e}")
            import time
            time.sleep(delay_seconds)
    connection_pool = None
    print(f"[ERROR] Failed to initialize DB connection pool after {retries} attempts: {last_exc}")
    return False

# initialize at startup
init_connection_pool()


def get_db():
    """Return a pooled DB connection, or raise a 503."""
    global connection_pool
    if connection_pool is None:
        # try re-initializing once before failing
        ok = init_connection_pool(retries=2, delay_seconds=1)
        if not ok:
            raise RuntimeError("Database unavailable")
    try:
        return connection_pool.get_connection()
    except Exception as e:
        # force reinit on next call and surface the error
        print(f"[ERROR] get_db failed, dropping pool and will retry on next call: {e}")
        try:
            connection_pool = None
        except Exception:
            pass
        raise


def query(sql, params=(), fetchone=False, commit=False):
    """
    Run a parameterised query.
    Returns rows (list of dicts) or a single dict when fetchone=True.
    On INSERT/UPDATE/DELETE with commit=True returns lastrowid.
    """
    conn = None
    try:
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        if commit:
            conn.commit()
            return cur.lastrowid
        if fetchone:
            return cur.fetchone()
        return cur.fetchall()
    except mysql.connector.Error as e:
        # If the connection fails, reset the pool and retry once.
        print(f"[WARNING] Query failed due to DB error: {e}; resetting pool and retrying.")
        try:
            if conn:
                conn.close()
        except Exception:
            pass
        global connection_pool
        connection_pool = None
        if init_connection_pool(retries=2, delay_seconds=1):
            conn = get_db()
            cur = conn.cursor(dictionary=True)
            cur.execute(sql, params)
            if commit:
                conn.commit()
                return cur.lastrowid
            if fetchone:
                return cur.fetchone()
            return cur.fetchall()
        raise
    finally:
        if conn:
            conn.close()


# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────
def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


def success(data=None, status=200, **kwargs):
    resp = {"success": True}
    if data is not None:
        resp["data"] = data
    resp.update(kwargs)
    return jsonify(resp), status


def error(message, status=400):
    return jsonify({"success": False, "message": message}), status


def db_error(e):
    return error(f"Database error: {e}", 500)


# ─────────────────────────────────────────────
# Auth decorators
# ─────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return error("Authentication required", 401)
        return f(*args, **kwargs)
    return wrapper


def manager_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get("role") != "manager":
            return error("Manager access required", 403)
        return f(*args, **kwargs)
    return wrapper


def staff_or_manager_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get("role") not in ("manager", "staff"):
            return error("Manager or staff access required", 403)
        return f(*args, **kwargs)
    return wrapper


# ═══════════════════════════════════════════════════════════════
# SERVE FRONTEND HTML
# ═══════════════════════════════════════════════════════════════

@app.route("/")
def index():
    html_file = os.path.join(os.path.dirname(__file__), "bayt-al-akel", "index.html")
    return send_file(html_file)


# ═══════════════════════════════════════════════════════════════
# AUTH
# ═══════════════════════════════════════════════════════════════

@app.route("/api/auth/register", methods=["POST"])
def register():
    d = request.json or {}
    name     = d.get("name", "").strip()
    username = d.get("username", "").strip()
    email    = d.get("email", "").strip().lower()
    password = d.get("password", "")
    phone    = d.get("phone", "").strip()
    address  = d.get("address", "").strip()

    if not all([name, username, email, password]):
        return error("name, username, email and password are required")

    try:
        existing = query(
            "SELECT Customer_id FROM Customer WHERE email=%s OR username=%s",
            (email, username), fetchone=True
        )
        if existing:
            return error("Email or username already taken")

        pw_hash = hash_password(password)
        cid = query(
            "INSERT INTO Customer (Name, phone, Address, username, email, password) "
            "VALUES (%s,%s,%s,%s,%s,%s)",
            (name, phone, address, username, email, pw_hash),
            commit=True
        )
        session["user_id"]  = cid
        session["role"]     = "customer"
        session["username"] = username
        return success(
            {"id": cid, "name": name, "username": username, "email": email, "role": "customer"},
            201
        )
    except Exception as e:
        return db_error(e)


@app.route("/api/auth/login", methods=["POST"])
def login():
    d = request.json or {}
    identifier = d.get("identifier", "").strip()   # email OR username
    password   = d.get("password", "")
    role       = d.get("role", "customer")         # "customer" | "manager"

    if not identifier or not password:
        return error("identifier and password are required")

    pw_hash = hash_password(password)

    try:
        if role == "manager":
            mgr = query(
                "SELECT manager_id, Name, username, role FROM Managers "
                "WHERE (username=%s OR CAST(manager_id AS CHAR)=%s) "
                "  AND (password=%s OR password=MD5(%s) OR password=SHA2(%s,256))",
                (identifier, identifier, password, password, password), fetchone=True
            )
            if not mgr:
                return error("Invalid credentials", 401)
            session["user_id"]  = mgr["manager_id"]
            session["role"]     = "manager"
            session["username"] = mgr["username"]
            return success({
                "id":           mgr["manager_id"],
                "name":         mgr["Name"],
                "username":     mgr["username"],
                "role":         "manager",
                "manager_role": mgr["role"],
            })
        else:
            # Try SHA-256 hash first, then plain text (for sample data)
            cust = query(
                "SELECT Customer_id, Name, username, email, phone, Address "
                "FROM Customer WHERE (email=%s OR username=%s) AND password=%s",
                (identifier, identifier, pw_hash), fetchone=True
            )
            if not cust:
                cust = query(
                    "SELECT Customer_id, Name, username, email, phone, Address "
                    "FROM Customer WHERE (email=%s OR username=%s) AND password=%s",
                    (identifier, identifier, password), fetchone=True
                )
            if not cust:
                return error("Invalid credentials", 401)
            session["user_id"]  = cust["Customer_id"]
            session["role"]     = "customer"
            session["username"] = cust["username"]
            return success({
                "id":      cust["Customer_id"],
                "name":    cust["Name"],
                "username": cust["username"],
                "email":   cust["email"],
                "phone":   cust["phone"],
                "address": cust["Address"],
                "role":    "customer",
            })
    except Exception as e:
        return db_error(e)


@app.route("/api/auth/staff-login", methods=["POST"])
def staff_login():
    """
    Staff login — matches by Employee_id (as string), National_id, or Name.
    The Employee table has no password column in the current schema,
    so we accept any non-empty password and just verify the identifier exists.
    To add proper passwords, run:
        ALTER TABLE Employee ADD COLUMN password VARCHAR(255);
        UPDATE Employee SET password = SHA2('yourPassword', 256) WHERE Employee_id = <id>;
    """
    d = request.json or {}
    identifier = d.get("identifier", "").strip()
    password   = d.get("password", "")
    if not identifier or not password:
        return error("identifier and password are required")

    pw_hash = hash_password(password)
    try:
        # Try matching by Employee_id, National_id, or Name
        emp = query(
            "SELECT Employee_id, Name, role, status, salary FROM Employee "
            "WHERE (CAST(Employee_id AS CHAR)=%s OR National_id=%s OR Name=%s) "
            "  AND status='Active'",
            (identifier, identifier, identifier),
            fetchone=True
        )
        if not emp:
            return error("Employee not found or inactive account", 401)

        # If Employee has a password column, verify it; otherwise accept any password
        try:
            emp_with_pw = query(
                "SELECT password FROM Employee WHERE Employee_id=%s",
                (emp["Employee_id"],), fetchone=True
            )
            stored_pw = emp_with_pw.get("password") if emp_with_pw else None
            if stored_pw and stored_pw not in (pw_hash, password):
                return error("Invalid password", 401)
        except Exception:
            pass  # No password column yet — allow login

        session["user_id"]  = emp["Employee_id"]
        session["role"]     = "staff"
        session["username"] = emp["Name"]
        return success({
            "id":         emp["Employee_id"],
            "name":       emp["Name"],
            "role":       "staff",
            "staff_role": emp["role"],
            "salary":     float(emp["salary"]) if emp["salary"] else 0,
        })
    except Exception as e:
        return db_error(e)


@app.route("/api/auth/logout", methods=["POST"])
def logout():
    session.clear()
    return success({"message": "Logged out"})


@app.route("/api/auth/me", methods=["GET"])
@login_required
def me():
    return success({
        "user_id":  session["user_id"],
        "role":     session["role"],
        "username": session["username"],
    })


# ═══════════════════════════════════════════════════════════════
# CATEGORIES
# ═══════════════════════════════════════════════════════════════

@app.route("/api/categories", methods=["GET"])
def get_categories():
    try:
        rows = query("SELECT * FROM Categories ORDER BY category_id")
        return success(rows)
    except Exception as e:
        return db_error(e)


# ═══════════════════════════════════════════════════════════════
# MENU
# ═══════════════════════════════════════════════════════════════

@app.route("/api/menu", methods=["GET"])
def get_menu():
    cat_id = request.args.get("category_id")
    try:
        if cat_id:
            rows = query(
                "SELECT m.*, c.category_name FROM Menu_item m "
                "LEFT JOIN Categories c ON c.category_id = m.category_id "
                "WHERE m.category_id=%s ORDER BY m.item_id",
                (cat_id,)
            )
        else:
            rows = query(
                "SELECT m.*, c.category_name FROM Menu_item m "
                "LEFT JOIN Categories c ON c.category_id = m.category_id "
                "ORDER BY m.category_id, m.item_id"
            )
        return success(rows)
    except Exception as e:
        return db_error(e)


@app.route("/api/menu/<int:item_id>", methods=["GET"])
def get_menu_item(item_id):
    try:
        row = query(
            "SELECT m.*, c.category_name FROM Menu_item m "
            "LEFT JOIN Categories c ON c.category_id = m.category_id "
            "WHERE m.item_id=%s",
            (item_id,), fetchone=True
        )
        if not row:
            return error("Item not found", 404)
        return success(row)
    except Exception as e:
        return db_error(e)


@app.route("/api/menu", methods=["POST"])
@login_required
@manager_required
def create_menu_item():
    d = request.json or {}
    name        = d.get("name", "").strip()
    price       = d.get("price")
    category_id = d.get("category_id")
    if not name or price is None:
        return error("name and price are required")
    try:
        iid = query(
            "INSERT INTO Menu_item (Name, Price, category_id) VALUES (%s,%s,%s)",
            (name, price, category_id), commit=True
        )
        return success({"item_id": iid, "name": name, "price": price, "category_id": category_id}, 201)
    except Exception as e:
        return db_error(e)


@app.route("/api/menu/<int:item_id>", methods=["PUT"])
@login_required
@manager_required
def update_menu_item(item_id):
    d = request.json or {}
    fields, vals = [], []
    for col, key in [("Name", "name"), ("Price", "price"), ("category_id", "category_id")]:
        if key in d:
            fields.append(f"{col}=%s")
            vals.append(d[key])
    if not fields:
        return error("Nothing to update")
    vals.append(item_id)
    try:
        query(f"UPDATE Menu_item SET {','.join(fields)} WHERE item_id=%s", vals, commit=True)
        return success({"updated": item_id})
    except Exception as e:
        return db_error(e)


@app.route("/api/menu/<int:item_id>", methods=["DELETE"])
@login_required
@manager_required
def delete_menu_item(item_id):
    try:
        query("DELETE FROM Menu_item WHERE item_id=%s", (item_id,), commit=True)
        return success({"deleted": item_id})
    except Exception as e:
        return db_error(e)


# ═══════════════════════════════════════════════════════════════
# OFFERS
# ═══════════════════════════════════════════════════════════════

@app.route("/api/offers", methods=["GET"])
def get_offers():
    try:
        rows = query(
            "SELECT o.*, m.Name AS item_name, m.Price AS original_price "
            "FROM Offers o JOIN Menu_item m ON m.item_id = o.Menu_item_item_id "
            "WHERE o.end_date >= NOW() ORDER BY o.Offers_id"
        )
        return success(rows)
    except Exception as e:
        return db_error(e)


@app.route("/api/offers", methods=["POST"])
@login_required
@manager_required
def create_offer():
    d = request.json or {}
    try:
        oid = query(
            "INSERT INTO Offers (title, discount_percentage, start_date, end_date, "
            "Menu_item_item_id) VALUES (%s,%s,%s,%s,%s)",
            (d.get("title"), d.get("discount_percentage"), d.get("start_date"),
             d.get("end_date"), d.get("item_id")),
            commit=True
        )
        return success({"offer_id": oid}, 201)
    except Exception as e:
        return db_error(e)


@app.route("/api/offers/<int:offer_id>", methods=["PUT"])
@login_required
@manager_required
def update_offer(offer_id):
    d = request.json or {}
    fields, vals = [], []
    for col, key in [
        ("title",               "title"),
        ("discount_percentage", "discount_percentage"),
        ("start_date",          "start_date"),
        ("end_date",            "end_date"),
        ("Menu_item_item_id",   "item_id"),
    ]:
        if key in d:
            fields.append(f"{col}=%s")
            vals.append(d[key])
    if not fields:
        return error("Nothing to update")
    vals.append(offer_id)
    try:
        query(f"UPDATE Offers SET {','.join(fields)} WHERE Offers_id=%s", vals, commit=True)
        return success({"updated": offer_id})
    except Exception as e:
        return db_error(e)


@app.route("/api/offers/<int:offer_id>", methods=["DELETE"])
@login_required
@manager_required
def delete_offer(offer_id):
    try:
        query("DELETE FROM Offers WHERE Offers_id=%s", (offer_id,), commit=True)
        return success({"deleted": offer_id})
    except Exception as e:
        return db_error(e)


# ═══════════════════════════════════════════════════════════════
# ORDERS
# ═══════════════════════════════════════════════════════════════

@app.route("/api/orders", methods=["GET"])
@login_required
def get_orders():
    try:
        if session["role"] in ("manager", "staff"):
            rows = query(
                "SELECT o.*, c.Name AS customer_name, e.Employee_id AS employee_id, e.Name AS employee_name "
                "FROM `Order` o "
                "LEFT JOIN Customer c ON c.Customer_id = o.Customer_Customer_id "
                "LEFT JOIN Employee e ON e.Employee_id = o.Employee_Employee_id "
                "ORDER BY o.order_date DESC"
            )
        else:
            rows = query(
                "SELECT o.*, c.Name AS customer_name "
                "FROM `Order` o LEFT JOIN Customer c ON c.Customer_id = o.Customer_Customer_id "
                "WHERE o.Customer_Customer_id=%s ORDER BY o.order_date DESC",
                (session["user_id"],)
            )
        for row in rows:
            row["items"] = query(
                "SELECT mi.Name, mi.Price, oi.quantity "
                "FROM Order_has_Menu_item oi "
                "JOIN Menu_item mi ON mi.item_id = oi.Menu_item_id "
                "WHERE oi.Order_id=%s",
                (row["Order_id"],)
            )
        return success(rows)
    except Exception as e:
        return db_error(e)


def get_available_driver():
    """
    Get an available driver with the least active deliveries (round-robin approach).
    Returns driver_id or None if no drivers available.
    """
    try:
        # Get driver with fewest active deliveries
        driver = query(
            """
            SELECT d.Driver_id, COUNT(dd.Delivery_id) as active_deliveries
            FROM driver d
            LEFT JOIN delivery_details dd ON d.Driver_id = dd.Driver_id 
                AND dd.Delivery_status IN ('Pending', 'Out for Delivery')
            WHERE d.Availability_Status = 'Available'
            GROUP BY d.Driver_id
            ORDER BY active_deliveries ASC, d.Driver_id ASC
            LIMIT 1
            """, fetchone=True
        )
        return driver["Driver_id"] if driver else None
    except Exception:
        return None


def calculate_estimated_time(address):
    """
    Calculate estimated delivery time based on address zones.
    Returns estimated time string (e.g., '30 min', '45 min')
    """
    # Zone-based delivery times (minutes)
    zones = {
        'zamalek': 20, 'زمالك': 20, 'garden city': 20, 'جاردن سيتي': 20,
        'downtown': 20, 'وسط البلد': 20, 'tahrir': 20, 'التحرير': 20,
        'maadi': 25, 'المعادي': 25, 'dokki': 25, 'دقي': 25,
        'mohandessin': 25, 'المهندسين': 25, 'agouza': 25, 'العجوزة': 25,
        'heliopolis': 35, 'مصر الجديدة': 35, 'nasr city': 35, 'مدينة نصر': 35,
        'new cairo': 40, 'القاهرة الجديدة': 40, '5th settlement': 40, 'التجمع': 40,
        '6th october': 45, 'أكتوبر': 45, 'sheikh zayed': 45, 'الشيخ زايد': 45,
        'giza': 35, 'الجيزة': 35, 'haram': 35, 'الهرم': 35, 'faisal': 35, 'فيصل': 35,
    }
    
    address_lower = address.lower() if address else ''
    delivery_minutes = 40  # default
    
    for zone, minutes in zones.items():
        if zone in address_lower:
            delivery_minutes = minutes
            break
    
    # Return time format as "X min"
    return f"{delivery_minutes} min"


@app.route("/api/orders", methods=["POST"])
@login_required
def create_order():
    d = request.json or {}
    order_type = d.get("order_type", "Dine-in")
    items      = d.get("items", [])
    address    = d.get("delivery_address", "")
    table_id   = d.get("table_id")

    if not items:
        return error("Order must contain at least one item")

    try:
        total = 0
        for it in items:
            row = query("SELECT Price FROM Menu_item WHERE item_id=%s", (it["item_id"],), fetchone=True)
            if not row:
                return error(f"Menu item {it['item_id']} not found", 404)
            total += float(row["Price"]) * int(it.get("quantity", 1))

        # Validate table_id if dine-in
        if order_type == "Dine-in" and table_id:
            table_row = query(
                "SELECT Restaurant_Table_id FROM Restaurant_Table WHERE Restaurant_Table_id=%s",
                (table_id,), fetchone=True
            )
            if not table_row:
                return error(f"Table {table_id} not found", 404)
        
        oid = query(
            "INSERT INTO `Order` (total_price, order_type, order_status, Customer_Customer_id, Restaurant_Table_id, order_date) "
            "VALUES (%s,%s,'Pending',%s,%s,NOW())",
            (total, order_type, session["user_id"], table_id), commit=True
        )

        for it in items:
            query(
                "INSERT INTO Order_has_Menu_item (Order_id, Menu_item_id, quantity) "
                "VALUES (%s,%s,%s)",
                (oid, it["item_id"], it.get("quantity", 1)), commit=True
            )

        order_row = query(
            "SELECT order_date FROM `Order` WHERE Order_id=%s",
            (oid,), fetchone=True
        )
        order_date = order_row["order_date"] if order_row else datetime.now()

        delivery_data = {}
        if order_type == "Delivery" and address:
            # Auto-assign driver
            driver_id = get_available_driver()
            # Auto-calculate estimated time
            estimated_time = calculate_estimated_time(address)
            
            delivery_id = query(
                "INSERT INTO Delivery_Details (Address, Delivery_status, Order_id, Driver_id, estimated_arrival_time) "
                "VALUES (%s,'Pending',%s,%s,%s)",
                (address, oid, driver_id, estimated_time), commit=True
            )
            
            # Get driver info if assigned
            if driver_id:
                driver_info = query(
                    "SELECT Driver_id, Driver_Name, Vehicle_Type FROM driver WHERE Driver_id=%s",
                    (driver_id,), fetchone=True
                )
                if driver_info:
                    delivery_data = {
                        "driver_id": driver_id,
                        "driver_name": driver_info.get("Driver_Name"),
                        "vehicle_type": driver_info.get("Vehicle_Type"),
                        "estimated_time": estimated_time,
                    }

        return success({
            "order_id": oid, 
            "total": total,
            "order_date": order_date.isoformat(),
            "delivery": delivery_data
        }, 201)
    except Exception as e:
        return db_error(e)


@app.route("/api/orders/<int:order_id>", methods=["GET"])
@login_required
def get_order(order_id):
    try:
        cond   = "o.Order_id=%s"
        params = [order_id]
        if session["role"] != "manager":
            cond += " AND o.Customer_Customer_id=%s"
            params.append(session["user_id"])

        row = query(
            f"SELECT o.*, c.Name AS customer_name FROM `Order` o "
            f"LEFT JOIN Customer c ON c.Customer_id=o.Customer_Customer_id "
            f"WHERE {cond}",
            params, fetchone=True
        )
        if not row:
            return error("Order not found", 404)

        row["items"] = query(
            "SELECT mi.item_id, mi.Name, mi.Price, oi.quantity "
            "FROM Order_has_Menu_item oi "
            "JOIN Menu_item mi ON mi.item_id=oi.Menu_item_id "
            "WHERE oi.Order_id=%s",
            (order_id,)
        )
        return success(row)
    except Exception as e:
        return db_error(e)


@app.route("/api/orders/<int:order_id>", methods=["PUT"])
@login_required
def update_order(order_id):
    """Update order details: table_number, table_type, guests_count (for dine-in orders)."""
    d = request.json or {}
    
    try:
        # Verify order exists and belongs to current user
        order_row = query(
            "SELECT Customer_Customer_id, order_type FROM `Order` WHERE Order_id=%s",
            (order_id,), fetchone=True
        )
        if not order_row:
            return error("Order not found", 404)
        if order_row["order_type"] != "Dine-in":
            return error("Table details only for dine-in orders", 400)
        
        # Allow customer to update their own order, or staff/manager to update any
        if session["role"] == "customer" and session["user_id"] != order_row["Customer_Customer_id"]:
            return error("Forbidden", 403)
        
        # Build update query
        fields, vals = [], []
        if "table_number" in d:
            fields.append("table_number=%s")
            vals.append(d.get("table_number"))
        if "table_type" in d:
            fields.append("table_type=%s")
            vals.append(d.get("table_type"))
        if "guests_count" in d:
            guests = d.get("guests_count")
            if guests and not isinstance(guests, int):
                try:
                    guests = int(guests)
                except:
                    return error("guests_count must be an integer")
            fields.append("guests_count=%s")
            vals.append(guests)
        
        if not fields:
            return error("Nothing to update")
        
        vals.append(order_id)
        query(f"UPDATE `Order` SET {','.join(fields)} WHERE Order_id=%s", vals, commit=True)
        return success({"order_id": order_id, "updated": True})
    except Exception as e:
        return db_error(e)


@app.route("/api/orders/<int:order_id>/status", methods=["PUT"])
@login_required
@staff_or_manager_required
def update_order_status(order_id):
    d      = request.json or {}
    status = d.get("status")
    valid  = ("Pending", "Preparing", "Ready", "Delivered", "Cancelled")
    if status not in valid:
        return error(f"status must be one of {valid}")
    try:
        query("UPDATE `Order` SET order_status=%s WHERE Order_id=%s", (status, order_id), commit=True)
        return success({"order_id": order_id, "status": status})
    except Exception as e:
        return db_error(e)


@app.route("/api/orders/latest-delivery", methods=["GET"])
@login_required
def latest_delivery():
    """Most recent delivery for the logged-in customer."""
    try:
        row = query(
            "SELECT dd.Delivery_id, dd.Address, dd.Delivery_status, "
            "       dd.estimated_arrival_time, "
            "       d.Driver_Name AS driver_name, d.Vehicle_Type, "
            "       o.Order_id, o.order_status, o.total_price, o.order_date "
            "FROM delivery_details dd "
            "LEFT JOIN driver d ON d.Driver_id = dd.Driver_id "
            "JOIN `Order` o ON o.Order_id = dd.Order_id "
            "WHERE o.Customer_Customer_id=%s "
            "ORDER BY dd.Delivery_id DESC LIMIT 1",
            (session["user_id"],), fetchone=True
        )
        if not row:
            return error("No delivery found", 404)
        return success(row)
    except Exception as e:
        return db_error(e)


@app.route("/api/orders/<int:order_id>/tracking", methods=["GET", "PUT"])
@login_required
def update_order_tracking(order_id):
    if request.method == "GET":
        try:
            row = query(
                "SELECT dd.Delivery_id, dd.Address, dd.Delivery_status, dd.estimated_arrival_time, "
                "       dd.Driver_id, d.Driver_Name AS driver_name, d.Vehicle_Type, "
                "       o.Order_id, o.order_status, o.total_price, o.order_date, o.Customer_Customer_id "
                "FROM delivery_details dd "
                "LEFT JOIN driver d ON d.Driver_id = dd.Driver_id "
                "JOIN `order` o ON o.Order_id = dd.Order_id "
                "WHERE o.Order_id=%s",
                (order_id,), fetchone=True
            )
            if not row:
                return error("Delivery tracking not found", 404)
            if session.get("role") != "manager" and row.get("Customer_Customer_id") != session.get("user_id"):
                return error("Access denied", 403)
            return success(row)
        except Exception as e:
            return db_error(e)

    d = request.json or {}
    fields, vals = [], []
    for col, key in [
        ("Driver_id",             "driver_id"),
        ("Delivery_status",       "status"),
        ("estimated_arrival_time","estimated_arrival_time"),
    ]:
        if key in d:
            fields.append(f"{col}=%s")
            vals.append(d[key])
    if not fields:
        return error("Nothing to update")
    vals.append(order_id)
    try:
        query(f"UPDATE delivery_details SET {','.join(fields)} WHERE Order_id=%s", vals, commit=True)
        return success({"updated": order_id})
    except Exception as e:
        return db_error(e)


# ═══════════════════════════════════════════════════════════════
# DELIVERIES
# ═══════════════════════════════════════════════════════════════

@app.route("/api/deliveries", methods=["GET"])
@login_required
@manager_required
def get_all_deliveries():
    try:
        rows = query(
            "SELECT dd.Delivery_id, dd.Driver_id, dd.Address, dd.Delivery_status, "
            "       dd.estimated_arrival_time, "
            "       d.Driver_Name AS driver_name, d.Vehicle_Type, "
            "       o.Order_id, o.order_status, o.total_price, "
            "       c.Name AS customer_name, c.phone AS customer_phone "
            "FROM delivery_details dd "
            "LEFT JOIN driver d ON d.Driver_id = dd.Driver_id "
            "JOIN `Order` o ON o.Order_id = dd.Order_id "
            "JOIN customer c ON c.Customer_id = o.Customer_Customer_id "
            "ORDER BY dd.Delivery_id DESC"
        )
        return success(rows)
    except Exception as e:
        return db_error(e)


@app.route("/api/deliveries/<int:delivery_id>", methods=["PUT"])
@login_required
@manager_required
def update_delivery(delivery_id):
    d = request.json or {}
    fields, vals = [], []
    for col, key in [
        ("Driver_id",             "driver_id"),
        ("Delivery_status",       "status"),
        ("estimated_arrival_time","estimated_arrival_time"),
    ]:
        if key in d:
            fields.append(f"{col}=%s")
            vals.append(d[key])
    if not fields:
        return error("Nothing to update")
    vals.append(delivery_id)
    try:
        query(f"UPDATE delivery_details SET {','.join(fields)} WHERE Delivery_id=%s", vals, commit=True)
        return success({"updated": delivery_id})
    except Exception as e:
        return db_error(e)


@app.route("/api/drivers", methods=["GET"])
@login_required
@manager_required
def get_drivers():
    try:
        rows = query("SELECT * FROM driver ORDER BY Driver_id")
        return success(rows)
    except Exception as e:
        return db_error(e)


def manager_ai_answer(question):
    q = str(question or "").strip().lower()
    today = datetime.now().date()

    def contains(*terms):
        return any(term in q for term in terms)

    def get_count(sql, params=()):
        return query(sql, params, fetchone=True)['cnt']

    def count_orders(order_type=None):
        if order_type:
            return get_count(
                "SELECT COUNT(*) AS cnt FROM `Order` WHERE DATE(order_date)=%s AND order_type=%s",
                (today, order_type)
            )
        return get_count(
            "SELECT COUNT(*) AS cnt FROM `Order` WHERE DATE(order_date)=%s",
            (today,)
        )

    def get_revenue():
        return query(
            "SELECT COALESCE(SUM(total_price),0) AS total FROM `Order` WHERE DATE(order_date)=%s",
            (today,), fetchone=True
        )['total']

    def get_unpaid_invoices():
        return get_count("SELECT COUNT(*) AS cnt FROM Inovices WHERE payment_status != 'Paid'")

    def get_active_employees():
        return get_count("SELECT COUNT(*) AS cnt FROM Employee WHERE status='Active'")

    def get_menu_count():
        return get_count("SELECT COUNT(*) AS cnt FROM Menu_item")

    def get_positive_reviews():
        return get_count("SELECT COUNT(*) AS cnt FROM Review WHERE food_rating >= 4")

    def get_reservations_today():
        return get_count(
            "SELECT COUNT(*) AS cnt FROM Reservation WHERE DATE(reservation_time)=%s",
            (today,)
        )

    def get_available_drivers():
        rows = query("SELECT Driver_Name, Availability_Status FROM Driver ORDER BY Driver_id")
        available = [d['Driver_Name'] for d in rows if d.get('Availability_Status', '').lower() == 'available']
        return available

    def get_top_selling_dish():
        rows = query(
            "SELECT mi.Name, SUM(oi.quantity) AS total_count "
            "FROM Order_has_Menu_item oi JOIN Menu_item mi ON mi.item_id=oi.Menu_item_id "
            "GROUP BY mi.item_id ORDER BY total_count DESC LIMIT 1"
        )
        return rows[0] if rows else None

    def get_top_booking_customer():
        rows = query(
            "SELECT c.Name, COUNT(r.reservation_id) AS cnt "
            "FROM Reservation r JOIN Customer c ON c.Customer_id = r.Customer_Customer_id "
            "GROUP BY c.Customer_id ORDER BY cnt DESC LIMIT 1"
        )
        return rows[0] if rows else None

    def get_recent_customer_phones(limit=5):
        return query(
            "SELECT Name, phone FROM Customer "
            "WHERE phone IS NOT NULL AND phone != '' "
            "ORDER BY Customer_id DESC LIMIT %s",
            (limit,)
        )

    def get_recent_employee_phones(limit=5):
        try:
            return query(
                "SELECT Name, phone FROM Employee "
                "WHERE phone IS NOT NULL AND phone != '' "
                "ORDER BY Employee_id DESC LIMIT %s",
                (limit,)
            )
        except Exception:
            return []

    def get_employee_list():
        return query(
            "SELECT Employee_id, Name, role, status, salary, Hire_date "
            "FROM Employee ORDER BY Employee_id"
        )

    def get_customer_count():
        return get_count("SELECT COUNT(*) AS cnt FROM Customer")

    def get_last_order_customer_phone():
        return query(
            "SELECT o.Order_id, c.Name AS customer_name, c.phone "
            "FROM `Order` o "
            "JOIN Customer c ON c.Customer_id = o.Customer_Customer_id "
            "WHERE c.phone IS NOT NULL AND c.phone != '' "
            "ORDER BY o.order_date DESC LIMIT 1",
            fetchone=True
        )

    def get_order_summary():
        return {
            'total': count_orders(),
            'delivery': count_orders('Delivery'),
            'takeaway': count_orders('Takeaway'),
            'dinein': count_orders('Dine-in')
        }

    def asks_count(*terms):
        count_terms = ['عدد', 'كم', 'كمية', 'total', 'how many', 'count', 'إجمالي', 'جملة']
        return contains(*terms) and any(ct in q for ct in count_terms)

    def asks_list(*terms):
        list_terms = ['ارقام', 'list', 'قائمة', 'show', 'اعطني', 'دلني', 'عرض']
        return contains(*terms) and any(lt in q for lt in list_terms)

    def asks_about(*terms):
        return contains(*terms)

    try:
        # General data requests
        if contains('كل', 'جميع', 'بيانات', 'داتا', 'export') or contains('اي سؤال', 'أي سؤال', 'anything', 'anything'):
            orders = get_order_summary()
            revenue = get_revenue()
            employees = get_employee_list()
            menu_count = get_menu_count()
            reviews = get_positive_reviews()
            reservations = get_reservations_today()
            unpaid = get_unpaid_invoices()
            available_drivers = get_available_drivers()
            top_dish = get_top_selling_dish()
            top_customer = get_top_booking_customer()

            top_dish_text = f"، أكثر أكلة مبيعاً {top_dish['Name']} ({int(top_dish['total_count'])} قطعة)" if top_dish else ""
            top_customer_text = f"، أكثر عميل بيحجز {top_customer['Name']} ({top_customer['cnt']} حجز)" if top_customer else ""

            return (
                f"البيانات الحالية من الموقع: إجمالي الطلبات اليوم {orders['total']} (دليفري {orders['delivery']}, تيك أواي {orders['takeaway']}, مطعم {orders['dinein']}), "
                f"الإيراد {float(revenue):.2f} EGP, الفواتير غير المدفوعة {unpaid}, عدد الموظفين {len(employees)}, "
                f"عدد العملاء {get_customer_count()}, عدد أصناف القائمة {menu_count}, التقييمات الإيجابية {reviews}, الحجوزات اليوم {reservations}, "
                f"السائقين المتاحين {len(available_drivers)}{top_dish_text}{top_customer_text}."
            )

        if asks_count('طلب', 'طلبات', 'اوردر', 'اوردرات', 'order'):
            if contains('dine-in', 'مطعم', 'داخلية', 'سيت ان'):
                return f"عدد أوردرات المطعم النهاردة هو {count_orders('Dine-in')} طلب."
            if contains('delivery', 'دليفري', 'توصيل', 'deliver'):
                return f"عدد طلبات الدليفري النهاردة هو {count_orders('Delivery')} طلب."
            if contains('takeaway', 'تيك اواي', 'تيك اوى', 'تاكاوي'):
                return f"عدد طلبات التيك أواي النهاردة هو {count_orders('Takeaway')} طلب."
            return f"عدد كل الطلبات النهاردة هو {count_orders()} طلب."

        if contains('ايراد', 'إيراد', 'revenue', 'sales', 'مبيعات', 'فلوس'):
            return f"إجمالي إيرادات المطعم النهاردة هو {float(get_revenue()):.2f} EGP."

        if contains('فاتورة', 'فواتير', 'invoices', 'مدفوع', 'دفع'):
            unpaid = get_unpaid_invoices()
            return f"عدد الفواتير غير المدفوعة حالياً هو {unpaid}."

        if contains('موظف', 'موظفين', 'العاملين', 'employee', 'staff'):
            employees = get_employee_list()
            if not employees:
                return "لا يوجد بيانات موظفين حالياً."
            return 'الموظفين: ' + ', '.join(
                f"{e['Name']} ({e['role']}, {e['status']}, {float(e['salary'] or 0):.0f} EGP)" for e in employees[:10]
            ) + ("..." if len(employees) > 10 else "")

        if contains('تقييم', 'review', 'رضا', 'عجب'):
            return f"عدد التقييمات الإيجابية للأكل هو {get_positive_reviews()} تقييم."

        if contains('حجز', 'reserv', 'booking', 'حجوزات'):
            return f"عدد الحجوزات النهاردة هو {get_reservations_today()} حجز."

        if contains('سائق', 'driver', 'delivery man'):
            available_drivers = get_available_drivers()
            if available_drivers:
                return f"السائقين المتاحين الآن: {', '.join(available_drivers)}."
            return "لا يوجد سائقين متاحين حالياً."

        if contains('أكلة', 'طبق', 'وجبة', 'menu', 'صنف'):
            top_dish = get_top_selling_dish()
            if top_dish:
                return f"أكتر أكلة مبيعاً هي {top_dish['Name']} بعدد {int(top_dish['total_count'])} طلب."
            return "لا يوجد بيانات عن أصناف القائمة حالياً."

        if contains('عميل', 'customer', 'زبون'):
            top_customer = get_top_booking_customer()
            if top_customer:
                return f"أكثر عميل بيحجز هو {top_customer['Name']} بعدد {top_customer['cnt']} حجز."
            return "لا يوجد بيانات عملاء حالياً."

        if contains('رقم', 'ارقام', 'numbers') or (contains('تليفون', 'هاتف', 'phone') and not contains('عنوان', 'العنوان', 'address')):
            if contains('آخر', 'اخر', 'اخير', 'latest', 'last') and contains('عميل', 'customer', 'زبون') and not contains('موظف', 'موظفين', 'العاملين', 'employee', 'staff'):
                last_phone = get_last_order_customer_phone()
                if last_phone:
                    return f"آخر رقم تليفون اتعمل منه أوردر هو {last_phone['phone']} لعميل {last_phone['customer_name']} (طلب #{last_phone['Order_id']})."
                return 'لا يوجد بيانات لآخر طلب عملاء يحتوي على رقم تليفون.'

            if (contains('ويب', 'website', 'موقع', 'الويب') or contains('العمله', 'عملاء', 'زبائن')) and contains('تطلب', 'طلب', 'order', 'اوردر'):
                customers = get_recent_customer_phones(8)
                if customers:
                    return 'آخر أرقام التليفون للعملاء اللي دخلوا الموقع وطلبوا: ' + ', '.join(f"{row['Name']} {row['phone']}" for row in customers)
                return 'لا يوجد أرقام تليفون لطلبات الموقع الحالية.'

            if contains('موظف', 'موظفين', 'العاملين', 'employee', 'staff') and contains('عميل', 'customer', 'زبون'):
                customers = get_recent_customer_phones(5)
                employees = get_recent_employee_phones(5)
                parts = []
                if customers:
                    parts.append('أحدث أرقام العملاء: ' + ', '.join(f"{row['Name']} {row['phone']}" for row in customers))
                if employees:
                    parts.append('أحدث أرقام الموظفين: ' + ', '.join(f"{row['Name']} {row['phone']}" for row in employees))
                if parts:
                    return ' | '.join(parts)
                return 'لا يوجد أرقام تليفون للعملاء أو الموظفين حالياً.'

            if contains('موظف', 'موظفين', 'العاملين', 'employee', 'staff'):
                employees = get_recent_employee_phones(8)
                if employees:
                    return 'آخر أرقام التليفون للموظفين: ' + ', '.join(f"{row['Name']} {row['phone']}" for row in employees)
                return 'لا يوجد أرقام تليفون للموظفين متاحة حالياً.'

            customers = get_recent_customer_phones(8)
            if customers:
                return 'آخر أرقام التليفون للعملاء: ' + ', '.join(f"{row['Name']} {row['phone']}" for row in customers)
            return 'لا يوجد أرقام تليفون متاحة حالياً.'

        # Address / phone requests for delivery orders
        if contains('عنوان', 'العنوان', 'address', 'تليفون', 'هاتف', 'phone', 'رقم'):
            import re
            # try to find an order id in the question
            m = re.search(r"\b(\d{2,8})\b", q)
            if m:
                try:
                    oid = int(m.group(1))
                    row = query(
                        "SELECT o.Order_id, dd.Address, c.phone, c.Name AS customer_name, dd.estimated_arrival_time "
                        "FROM Delivery_Details dd JOIN `Order` o ON o.Order_id = dd.Order_id "
                        "LEFT JOIN Customer c ON c.Customer_id = o.Customer_Customer_id "
                        "WHERE o.Order_id=%s",
                        (oid,), fetchone=True
                    )
                    if row:
                        eta = row.get('estimated_arrival_time') or '—'
                        return f"طلب #{row['Order_id']}: العنوان {row.get('Address','—')}, تليفون {row.get('phone','—')}, اسم العميل {row.get('customer_name','—')}, الوقت المتوقع {eta}"
                    return "لم أجد طلب دليفري بهذا الرقم."
                except Exception as e:
                    return f"حدث خطأ عند البحث عن الطلب: {e}"

            # otherwise return latest delivery order address + phone
            try:
                row = query(
                    "SELECT o.Order_id, dd.Address, c.phone, c.Name AS customer_name, dd.estimated_arrival_time "
                    "FROM Delivery_Details dd JOIN `Order` o ON o.Order_id = dd.Order_id "
                    "LEFT JOIN Customer c ON c.Customer_id = o.Customer_Customer_id "
                    "ORDER BY dd.Delivery_id DESC LIMIT 1",
                    fetchone=True
                )
                if not row:
                    return "لا يوجد طلبات دليفري حالياً لأعرض عنوان أو تليفون."
                eta = row.get('estimated_arrival_time') or '—'
                return f"آخر طلب دليفري #{row['Order_id']}: العنوان {row.get('Address','—')}, تليفون {row.get('phone','—')}, اسم العميل {row.get('customer_name','—')}, الوقت المتوقع {eta}"
            except Exception as e:
                return f"حدث خطأ عند استرجاع بيانات الدليفري: {e}"

        # If no specific category matched, return a current site summary instead of generic prompt.
        orders = get_order_summary()
        revenue = get_revenue()
        unpaid = get_unpaid_invoices()
        reservations = get_reservations_today()
        available_drivers = get_available_drivers()
        return (
            f"هذه أهم بيانات الموقع الآن: الطلبات اليوم {orders['total']} (دليفري {orders['delivery']}, تيك أواي {orders['takeaway']}, مطعم {orders['dinein']}), "
            f"الإيراد {float(revenue):.2f} EGP، الفواتير غير المدفوعة {unpaid}, الحجوزات اليوم {reservations}, "
            f"السائقين المتاحين {len(available_drivers)}."
        )

    except Exception as e:
        return f"حدث خطأ عند التحقق من قاعدة البيانات: {e}"


@app.route("/api/manager/assistant", methods=["POST"])
@login_required
@manager_required
def manager_assistant():
    d = request.json or {}
    question = d.get('question', '').strip()
    if not question:
        return error('Question is required')
    answer = manager_ai_answer(question)
    return success({'question': question, 'answer': answer})


@app.route("/api/admin/reinit-db", methods=["POST"])
@login_required
@manager_required
def reinit_db():
    """Manager can force re-initialize the DB connection pool."""
    ok = init_connection_pool(retries=3, delay_seconds=1)
    if ok:
        return success({"reinitialized": True})
    return error("Failed to reinitialize DB connection pool", 500)


@app.route("/api/manager/export-all", methods=["GET"])
@login_required
@manager_required
def export_all_data():
    """Return a JSON export of the main application tables for managers."""
    try:
        data = {}
        data['employees'] = query("SELECT Employee_id, Name, role, status, salary, Hire_date FROM Employee ORDER BY Employee_id")
        data['customers'] = query("SELECT Customer_id, Name, phone, email, created_at FROM Customer ORDER BY Customer_id LIMIT 500")
        data['menu_items'] = query("SELECT item_id, Name, Price, Description FROM Menu_item ORDER BY item_id")
        data['orders_recent'] = query(
            "SELECT o.Order_id, o.order_date, o.order_type, o.order_status, o.total_price, c.Name AS customer_name "
            "FROM `Order` o LEFT JOIN Customer c ON c.Customer_id = o.Customer_Customer_id ORDER BY o.Order_id DESC LIMIT 500"
        )
        data['order_items'] = query("SELECT * FROM Order_has_Menu_item ORDER BY Order_id DESC LIMIT 1000")
        data['deliveries'] = query("SELECT * FROM delivery_details ORDER BY Delivery_id DESC LIMIT 500")
        data['invoices'] = query("SELECT * FROM Inovices ORDER BY Inovices_id DESC LIMIT 500")
        data['reviews'] = query("SELECT * FROM Review ORDER BY Review_id DESC LIMIT 500")
        data['reservations'] = query("SELECT * FROM Reservation ORDER BY reservation_id DESC LIMIT 500")
        data['drivers'] = query("SELECT Driver_id, Driver_Name, Vehicle_Type, Availability_Status FROM Driver ORDER BY Driver_id")
        data['ingredients'] = query("SELECT * FROM Ingredients ORDER BY Ingredients_id")
        data['payroll'] = query("SELECT * FROM payroll ORDER BY Payroll_id DESC LIMIT 200")
        data['shifts'] = query(
            "SELECT s.Shift_id, s.start_time, s.end_time, s.day_of_week, se.Employee_Employee_id "
            "FROM Shifts s LEFT JOIN Shifts_has_Employee se ON se.Shifts_Shift_id = s.Shift_id ORDER BY s.Shift_id DESC"
        )
        data['restaurant_tables'] = query("SELECT * FROM Restaurant_Table")
        return success(data)
    except Exception as e:
        return db_error(e)


# ═══════════════════════════════════════════════════════════════
# TABLES
# ═══════════════════════════════════════════════════════════════

@app.route("/api/tables", methods=["GET"])
def get_tables():
    table_type = request.args.get("type")
    try:
        if table_type == "dinin":
            # For dine-in: return all available tables (regardless of table type)
            rows = query(
                "SELECT * FROM Restaurant_Table WHERE Status='Available' ORDER BY Table_Number"
            )
        elif table_type:
            # Filter by Table_type (Indoor, Outdoor, Vip, Bar)
            rows = query(
                "SELECT * FROM Restaurant_Table WHERE Table_type=%s ORDER BY Table_Number",
                (table_type,)
            )
        else:
            rows = query("SELECT * FROM Restaurant_Table ORDER BY Table_Number")
        return success(rows)
    except Exception as e:
        return db_error(e)


@app.route("/api/tables/<table_number>/availability", methods=["GET"])
def check_table_availability(table_number):
    dt_str = request.args.get("datetime")
    if not dt_str:
        return error("datetime query param required")
    try:
        dt = datetime.fromisoformat(dt_str)
    except ValueError:
        return error("Invalid datetime format. Use ISO-8601 (YYYY-MM-DDTHH:MM)")

    window_start = dt - timedelta(hours=2)
    window_end   = dt + timedelta(hours=2)

    try:
        table = query(
            "SELECT * FROM Restaurant_Table WHERE Table_Number=%s",
            (table_number,), fetchone=True
        )
        if not table:
            return error(f"Table {table_number} not found", 404)

        conflict = query(
            "SELECT r.reservation_id FROM Reservation r "
            "WHERE r.Restaurant_Table_id=%s "
            "  AND r.status NOT IN ('Cancelled') "
            "  AND r.reservation_time BETWEEN %s AND %s",
            (table["Restaurant_Table_id"], window_start, window_end),
            fetchone=True
        )
        return success({"table_number": table_number, "available": conflict is None, "table": table})
    except Exception as e:
        return db_error(e)


# ═══════════════════════════════════════════════════════════════
# RESERVATIONS
# ═══════════════════════════════════════════════════════════════

@app.route("/api/reservations", methods=["GET"])
@login_required
def get_reservations():
    try:
        if session["role"] in ("manager", "staff"):
            rows = query("SELECT * FROM v_reservations ORDER BY reservation_time DESC")
        else:
            rows = query(
                "SELECT * FROM v_reservations WHERE customer_name IN ("
                "  SELECT Name FROM Customer WHERE Customer_id=%s"
                ") ORDER BY reservation_time DESC",
                (session["user_id"],)
            )
        return success(rows)
    except Exception as e:
        return db_error(e)


@app.route("/api/reservations/<int:res_id>", methods=["GET"])
@login_required
def get_reservation(res_id):
    try:
        if session["role"] in ("manager", "staff"):
            row = query("SELECT * FROM v_reservations WHERE reservation_id=%s", (res_id,), fetchone=True)
        else:
            row = query(
                "SELECT * FROM v_reservations WHERE reservation_id=%s "
                "AND customer_name IN (SELECT Name FROM Customer WHERE Customer_id=%s)",
                (res_id, session["user_id"]), fetchone=True
            )
        if not row:
            return error("Reservation not found", 404)
        return success(row)
    except Exception as e:
        return db_error(e)


@app.route("/api/reservations", methods=["POST"])
@login_required
def create_reservation():
    d = request.json or {}
    table_number = d.get("table_number", "").strip()
    guests       = d.get("guests")
    datetime_str = d.get("datetime")
    notes        = d.get("notes", "")
    res_type     = d.get("reservation_type", "Online")

    if not all([table_number, guests, datetime_str]):
        return error("table_number, guests, and datetime are required")

    try:
        table = query(
            "SELECT * FROM Restaurant_Table WHERE Table_Number=%s",
            (table_number,), fetchone=True
        )
        if not table:
            return error(f"Table {table_number} not found", 404)

        if int(guests) > int(table["Capacity"]):
            return error(f"Table {table_number} capacity is {table['Capacity']} (you need {guests})")

        try:
            dt = datetime.fromisoformat(datetime_str)
        except ValueError:
            return error("Invalid datetime format. Use ISO-8601 (YYYY-MM-DDTHH:MM)")

        window_start = dt - timedelta(hours=2)
        window_end   = dt + timedelta(hours=2)
        conflict = query(
            "SELECT reservation_id FROM Reservation "
            "WHERE Restaurant_Table_id=%s AND status NOT IN ('Cancelled') "
            "AND reservation_time BETWEEN %s AND %s",
            (table["Restaurant_Table_id"], window_start, window_end),
            fetchone=True
        )
        if conflict:
            return error(f"Table {table_number} is already reserved for that time slot")

        rid = query(
            "INSERT INTO Reservation "
            "(reservation_time, number_of_people, status, Customer_Customer_id, "
            " Restaurant_Table_id, Special_request, reservation_type) "
            "VALUES (%s,%s,'Confirmed',%s,%s,%s,%s)",
            (datetime_str, guests, session["user_id"],
             table["Restaurant_Table_id"], notes, res_type),
            commit=True
        )
        return success({"reservation_id": rid, "table_number": table_number, "guests": guests}, 201)
    except Exception as e:
        return db_error(e)


@app.route("/api/reservations/<int:res_id>", methods=["PUT"])
@login_required
def update_reservation(res_id):
    d = request.json or {}
    try:
        if session["role"] not in ("manager", "staff"):
            r = query(
                "SELECT r.reservation_id FROM Reservation r "
                "WHERE r.reservation_id=%s AND r.Customer_Customer_id=%s",
                (res_id, session["user_id"]), fetchone=True
            )
            if not r:
                return error("Reservation not found or access denied", 403)
        # normalize inputs: handle empty values and validate types
        if "datetime" in d:
            raw_dt = d.get("datetime")
            if raw_dt is None or str(raw_dt).strip() == "":
                # empty — user didn't set a value, so ignore this field
                d.pop("datetime", None)
            else:
                try:
                    dt = datetime.fromisoformat(raw_dt)
                    d["datetime"] = dt.strftime("%Y-%m-%d %H:%M:%S")
                except Exception:
                    logging.exception("Failed to parse reservation datetime: %s", raw_dt)
                    return error("Invalid datetime format. Use ISO-8601 or browser datetime-local value")

        if "guests" in d:
            raw_g = d.get("guests")
            if raw_g is None or str(raw_g).strip() == "":
                d.pop("guests", None)
            else:
                try:
                    d["guests"] = int(raw_g)
                except Exception:
                    logging.exception("Invalid guests value: %s", raw_g)
                    return error("Invalid guests value; must be a number")

        fields, vals = [], []
        for col, key in [
            ("status",            "status"),
            ("Special_request",   "notes"),
            ("number_of_people",  "guests"),
            ("reservation_time",  "datetime"),
        ]:
            # only include fields that are present and non-empty after normalization
            if key in d:
                fields.append(f"{col}=%s")
                vals.append(d[key])
        if not fields:
            return error("Nothing to update")
        vals.append(res_id)
        query(f"UPDATE Reservation SET {','.join(fields)} WHERE reservation_id=%s", vals, commit=True)
        return success({"updated": res_id})
    except Exception as e:
        logging.exception("Error updating reservation %s", res_id)
        return db_error(e)


@app.route("/api/reservations/<int:res_id>", methods=["DELETE"])
@login_required
def cancel_reservation(res_id):
    try:
        if session["role"] not in ("manager", "staff"):
            r = query(
                "SELECT reservation_id FROM Reservation "
                "WHERE reservation_id=%s AND Customer_Customer_id=%s",
                (res_id, session["user_id"]), fetchone=True
            )
            if not r:
                return error("Not found or access denied", 403)

        query(
            "UPDATE Reservation SET status='Cancelled' WHERE reservation_id=%s",
            (res_id,), commit=True
        )
        return success({"cancelled": res_id})
    except Exception as e:
        return db_error(e)


# ═══════════════════════════════════════════════════════════════
# REVIEWS
# ═══════════════════════════════════════════════════════════════

@app.route("/api/reviews", methods=["GET"])
def get_reviews():
    try:
        rows = query(
            "SELECT r.*, c.Name AS customer_name FROM Review r "
            "LEFT JOIN Customer c ON c.Customer_id=r.Customer_Customer_id "
            "ORDER BY r.review_date DESC"
        )
        return success(rows)
    except Exception as e:
        return db_error(e)


@app.route("/api/reviews", methods=["POST"])
@login_required
def create_review():
    d = request.json or {}
    food_rating     = d.get("food_rating")
    service_rating  = d.get("service_rating")
    delivery_rating = d.get("delivery_rating")
    comment         = d.get("comment", "")
    raw_oid         = d.get("order_id")
    order_id        = int(raw_oid) if raw_oid and str(raw_oid).isdigit() else None

    if not food_rating:
        return error("food_rating is required")

    try:
        rid = query(
            "INSERT INTO Review "
            "(food_rating, comment, Customer_Customer_id, Order_Order_id, "
            " service_rating, driver_rating) "
            "VALUES (%s,%s,%s,%s,%s,%s)",
            (food_rating, comment, session["user_id"], order_id,
             service_rating, delivery_rating),
            commit=True
        )
        return success({"review_id": rid}, 201)
    except Exception as e:
        return db_error(e)


# ═══════════════════════════════════════════════════════════════
# INVOICES
# ═══════════════════════════════════════════════════════════════

@app.route("/api/invoices", methods=["GET"])
@login_required
def get_invoices():
    try:
        if session["role"] == "manager":
            rows = query("SELECT * FROM v_invoices ORDER BY invoice_date DESC")
        else:
            rows = query(
                "SELECT * FROM v_invoices WHERE customer_phone IN ("
                "  SELECT phone FROM Customer WHERE Customer_id=%s) "
                "ORDER BY invoice_date DESC",
                (session["user_id"],)
            )
        return success(rows)
    except Exception as e:
        return db_error(e)


@app.route("/api/invoices/<int:inv_id>", methods=["GET"])
@login_required
def get_invoice(inv_id):
    try:
        row = query("SELECT * FROM v_invoices WHERE Inovices_id=%s", (inv_id,), fetchone=True)
        if not row:
            return error("Invoice not found", 404)
        return success(row)
    except Exception as e:
        return db_error(e)


@app.route("/api/invoices/<int:inv_id>/payment", methods=["PUT"])
@login_required
@manager_required
def update_invoice_payment(inv_id):
    d = request.json or {}
    fields, vals = [], []
    if d.get("payment_status"):
        fields.append("payment_status=%s"); vals.append(d["payment_status"])
    if d.get("payment_method"):
        fields.append("payment_method=%s"); vals.append(d["payment_method"])
    if not fields:
        return error("Nothing to update")
    vals.append(inv_id)
    try:
        query(f"UPDATE Inovices SET {','.join(fields)} WHERE Inovices_id=%s", vals, commit=True)
        return success({"updated": inv_id})
    except Exception as e:
        return db_error(e)


# ═══════════════════════════════════════════════════════════════
# CUSTOMERS
# ═══════════════════════════════════════════════════════════════

@app.route("/api/customers", methods=["GET"])
@login_required
@manager_required
def get_customers():
    try:
        rows = query(
            "SELECT Customer_id, Name, phone, Address, username, email, created_at "
            "FROM Customer ORDER BY Customer_id"
        )
        return success(rows)
    except Exception as e:
        return db_error(e)


@app.route("/api/customers/<int:cid>", methods=["GET"])
@login_required
def get_customer(cid):
    if session["role"] != "manager" and session["user_id"] != cid:
        return error("Forbidden", 403)
    try:
        row = query(
            "SELECT Customer_id, Name, phone, Address, username, email, created_at "
            "FROM Customer WHERE Customer_id=%s",
            (cid,), fetchone=True
        )
        if not row:
            return error("Customer not found", 404)
        return success(row)
    except Exception as e:
        return db_error(e)


@app.route("/api/customers/<int:cid>", methods=["PUT"])
@login_required
def update_customer(cid):
    if session["role"] != "manager" and session["user_id"] != cid:
        return error("Forbidden", 403)
    d = request.json or {}
    fields, vals = [], []
    for col, key in [("Name", "name"), ("phone", "phone"), ("Address", "address"), ("email", "email")]:
        if key in d:
            fields.append(f"{col}=%s"); vals.append(d[key])
    if "password" in d:
        fields.append("password=%s"); vals.append(hash_password(d["password"]))
    if not fields:
        return error("Nothing to update")
    vals.append(cid)
    try:
        query(f"UPDATE Customer SET {','.join(fields)} WHERE Customer_id=%s", vals, commit=True)
        return success({"updated": cid})
    except Exception as e:
        return db_error(e)


# ═══════════════════════════════════════════════════════════════
# EMPLOYEES
# ═══════════════════════════════════════════════════════════════

@app.route("/api/employees", methods=["GET"])
@login_required
@manager_required
def get_employees():
    try:
        rows = query("SELECT * FROM Employee ORDER BY Employee_id")
        return success(rows)
    except Exception as e:
        return db_error(e)


@app.route("/api/employees", methods=["POST"])
@login_required
@manager_required
def create_employee():
    d = request.json or {}
    name        = d.get("name", "").strip()
    phone       = d.get("phone", "").strip()
    role        = d.get("role", "Waiter")
    salary      = d.get("salary")
    national_id = d.get("national_id", "")
    hire_date   = d.get("hire_date", datetime.now().strftime("%Y-%m-%d"))
    status      = d.get("status", "Active")
    if not name:
        return error("name is required")
    try:
        eid = query(
            "INSERT INTO Employee (Name, phone, role, National_id, Hire_date, status, salary) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (name, phone or None, role, national_id or None, hire_date, status, salary),
            commit=True
        )
        return success({"employee_id": eid}, 201)
    except Exception as e:
        return db_error(e)


@app.route("/api/employees/<int:eid>", methods=["GET"])
@login_required
def get_employee(eid):
    # staff can fetch their own, manager can fetch any
    if session["role"] not in ("manager", "staff") and session["user_id"] != eid:
        return error("Forbidden", 403)
    try:
        row = query("SELECT * FROM Employee WHERE Employee_id=%s", (eid,), fetchone=True)
        if not row:
            return error("Employee not found", 404)
        row.pop("password", None)
        return success(row)
    except Exception as e:
        return db_error(e)


@app.route("/api/employees/<int:eid>", methods=["PUT"])
@login_required
@manager_required
def update_employee(eid):
    d = request.json or {}
    fields, vals = [], []
    for col, key in [("Name", "name"), ("phone", "phone"), ("role", "role"), ("status", "status"), ("salary", "salary")]:
        if key in d:
            fields.append(f"{col}=%s"); vals.append(d[key])
    if not fields:
        return error("Nothing to update")
    vals.append(eid)
    try:
        query(f"UPDATE Employee SET {','.join(fields)} WHERE Employee_id=%s", vals, commit=True)
        return success({"updated": eid})
    except Exception as e:
        return db_error(e)


@app.route("/api/employees/<int:eid>", methods=["DELETE"])
@login_required
@manager_required
def delete_employee(eid):
    try:
        query("UPDATE Employee SET status='Inactive' WHERE Employee_id=%s", (eid,), commit=True)
        return success({"deactivated": eid})
    except Exception as e:
        return db_error(e)


# ═══════════════════════════════════════════════════════════════
# PAYROLL
# ═══════════════════════════════════════════════════════════════

@app.route("/api/payroll", methods=["GET"])
@login_required
@manager_required
def get_payroll():
    try:
        rows = query(
            "SELECT p.Payroll_id AS payroll_id, p.Employee_Employee_id AS employee_id, "
            "       p.basic_salary, p.bonuses, p.deductions, p.payment_date, "
            "       e.Name AS employee_name "
            "FROM payroll p "
            "JOIN employee e ON e.Employee_id = p.Employee_Employee_id "
            "ORDER BY p.payment_date DESC"
        )
        return success(rows)
    except Exception as e:
        return db_error(e)


@app.route("/api/payroll", methods=["POST"])
@login_required
@manager_required
def create_payroll():
    d = request.json or {}
    emp_id      = d.get("employee_id")
    basic       = d.get("basic_salary")
    bonuses     = d.get("bonuses", 0)
    deductions  = d.get("deductions", 0)
    pay_date    = d.get("payment_date")
    if not all([emp_id, basic, pay_date]):
        return error("employee_id, basic_salary, payment_date are required")
    try:
        pid = query(
            "INSERT INTO payroll (Employee_Employee_id, basic_salary, bonuses, deductions, payment_date) "
            "VALUES (%s,%s,%s,%s,%s)",
            (emp_id, basic, bonuses, deductions, pay_date), commit=True
        )
        return success({"payroll_id": pid}, 201)
    except Exception as e:
        return db_error(e)


@app.route("/api/payroll/<int:pid>", methods=["GET"])
@login_required
@manager_required
def get_payroll_record(pid):
    try:
        row = query(
            "SELECT p.Payroll_id AS payroll_id, p.Employee_Employee_id AS employee_id, p.basic_salary, p.bonuses, p.deductions, p.payment_date, e.Name AS employee_name "
            "FROM payroll p "
            "JOIN employee e ON e.Employee_id = p.Employee_Employee_id "
            "WHERE p.Payroll_id=%s", (pid,), fetchone=True
        )
        if not row:
            return error("Payroll record not found", 404)
        return success(row)
    except Exception as e:
        return db_error(e)


@app.route("/api/payroll/<int:pid>", methods=["PUT"])
@login_required
@manager_required
def update_payroll(pid):
    d = request.json or {}
    fields, vals = [], []
    for col, key in [
        ("basic_salary", "basic_salary"),
        ("bonuses",      "bonuses"),
        ("deductions",   "deductions"),
        ("payment_date", "payment_date"),
    ]:
        if key in d:
            fields.append(f"{col}=%s")
            vals.append(d[key])
    if not fields:
        return error("Nothing to update")
    vals.append(pid)
    try:
        query(f"UPDATE payroll SET {','.join(fields)} WHERE Payroll_id=%s", vals, commit=True)
        return success({"updated": pid})
    except Exception as e:
        return db_error(e)


@app.route("/api/payroll/<int:pid>", methods=["DELETE"])
@login_required
@manager_required
def delete_payroll(pid):
    try:
        query("DELETE FROM payroll WHERE Payroll_id=%s", (pid,), commit=True)
        return success({"deleted": pid})
    except Exception as e:
        return db_error(e)


# ═══════════════════════════════════════════════════════════════
# INGREDIENTS
# ═══════════════════════════════════════════════════════════════

@app.route("/api/ingredients", methods=["GET"])
@login_required
@manager_required
def get_ingredients():
    try:
        rows = query("SELECT * FROM Ingredients ORDER BY Ingredients_id")
        return success(rows)
    except Exception as e:
        return db_error(e)


@app.route("/api/ingredients", methods=["POST"])
@login_required
@manager_required
def create_ingredient():
    d = request.json or {}
    name   = d.get("name", "").strip()
    unit   = d.get("unit", "")
    qty    = d.get("quantity", "0")
    minstk = d.get("min_stock", "0")
    if not name:
        return error("name is required")
    try:
        iid = query(
            "INSERT INTO Ingredients (ingredient_Name, unit, stock_quantity, min_required_stock) "
            "VALUES (%s,%s,%s,%s)",
            (name, unit, qty, minstk), commit=True
        )
        return success({"ingredient_id": iid}, 201)
    except Exception as e:
        return db_error(e)


@app.route("/api/ingredients/<int:ing_id>", methods=["PUT"])
@login_required
@manager_required
def update_ingredient(ing_id):
    d = request.json or {}
    fields, vals = [], []
    for col, key in [
        ("ingredient_Name",    "name"),
        ("unit",               "unit"),
        ("stock_quantity",     "quantity"),
        ("min_required_stock", "min_stock"),
    ]:
        if key in d:
            fields.append(f"{col}=%s"); vals.append(d[key])
    if not fields:
        return error("Nothing to update")
    vals.append(ing_id)
    try:
        query(f"UPDATE Ingredients SET {','.join(fields)} WHERE Ingredients_id=%s", vals, commit=True)
        return success({"updated": ing_id})
    except Exception as e:
        return db_error(e)


@app.route("/api/ingredients/<int:ing_id>", methods=["DELETE"])
@login_required
@manager_required
def delete_ingredient(ing_id):
    try:
        query("DELETE FROM Ingredients WHERE Ingredients_id=%s", (ing_id,), commit=True)
        return success({"deleted": ing_id})
    except Exception as e:
        return db_error(e)


# ═══════════════════════════════════════════════════════════════
# SHIFTS  (uses Shifts_has_Employee junction table)
# ═══════════════════════════════════════════════════════════════

@app.route("/api/shifts", methods=["GET"])
@login_required
def get_shifts():
    try:
        if session["role"] in ("manager", "staff"):
            rows = query(
                "SELECT s.Shift_id, s.start_time, s.end_time, s.day_of_week, "
                "       e.Employee_id, e.Name AS employee_name, e.role AS employee_role, e.salary "
                "FROM Shifts s "
                "JOIN Shifts_has_Employee se ON se.Shifts_Shift_id = s.Shift_id "
                "JOIN Employee e ON e.Employee_id = se.Employee_Employee_id "
                "ORDER BY s.Shift_id DESC"
            )
        else:
            rows = query(
                "SELECT s.Shift_id, s.start_time, s.end_time, s.day_of_week, "
                "       e.Employee_id, e.Name AS employee_name, e.role AS employee_role "
                "FROM Shifts s "
                "JOIN Shifts_has_Employee se ON se.Shifts_Shift_id = s.Shift_id "
                "JOIN Employee e ON e.Employee_id = se.Employee_Employee_id "
                "WHERE e.Employee_id=%s ORDER BY s.Shift_id DESC",
                (session["user_id"],)
            )
        return success(rows)
    except Exception as e:
        return db_error(e)


@app.route("/api/shifts", methods=["POST"])
@login_required
@manager_required
def create_shift():
    d = request.json or {}
    emp_id     = d.get("employee_id")
    start_time = d.get("start_time")
    end_time   = d.get("end_time")
    day        = d.get("day_of_week")
    if not all([emp_id, start_time, end_time, day]):
        return error("employee_id, start_time, end_time, day_of_week are required")
    try:
        sid = query(
            "INSERT INTO Shifts (start_time, end_time, day_of_week) VALUES (%s,%s,%s)",
            (start_time, end_time, day), commit=True
        )
        query(
            "INSERT INTO Shifts_has_Employee (Shifts_Shift_id, Employee_Employee_id) VALUES (%s,%s)",
            (sid, emp_id), commit=True
        )
        return success({"shift_id": sid}, 201)
    except Exception as e:
        return db_error(e)


@app.route("/api/shifts/<int:shift_id>", methods=["DELETE"])
@login_required
@manager_required
def delete_shift(shift_id):
    try:
        query("DELETE FROM Shifts_has_Employee WHERE Shifts_Shift_id=%s", (shift_id,), commit=True)
        query("DELETE FROM Shifts WHERE Shift_id=%s", (shift_id,), commit=True)
        return success({"deleted": shift_id})
    except Exception as e:
        return db_error(e)


@app.route("/api/shifts/<int:shift_id>", methods=["PUT"])
@login_required
@manager_required
def update_shift(shift_id):
    d = request.json or {}
    fields, vals = [], []
    for col, key in [
        ("start_time",   "start_time"),
        ("end_time",     "end_time"),
        ("day_of_week",  "day_of_week"),
    ]:
        if key in d:
            fields.append(f"{col}=%s")
            vals.append(d[key])
    if not fields:
        return error("Nothing to update")
    vals.append(shift_id)
    try:
        query(f"UPDATE Shifts SET {','.join(fields)} WHERE Shift_id=%s", vals, commit=True)
        return success({"updated": shift_id})
    except Exception as e:
        return db_error(e)


# ═══════════════════════════════════════════════════════════════
# EXPENSES
# ═══════════════════════════════════════════════════════════════

@app.route("/api/expenses", methods=["GET"])
@login_required
@manager_required
def get_expenses():
    try:
        rows = query("SELECT * FROM Expenses ORDER BY Expenses_id DESC")
        return success(rows)
    except Exception as e:
        return db_error(e)


@app.route("/api/expenses", methods=["POST"])
@login_required
@manager_required
def create_expense():
    d = request.json or {}
    category    = d.get("category", "").strip()
    amount      = d.get("amount")
    description = d.get("description", "")
    exp_date    = d.get("date", datetime.now().strftime("%Y-%m-%d"))
    if not category or amount is None:
        return error("category and amount are required")
    try:
        eid = query(
            "INSERT INTO Expenses (category, amount, description, expense_date) VALUES (%s,%s,%s,%s)",
            (category, amount, description, exp_date), commit=True
        )
        return success({"expense_id": eid}, 201)
    except Exception as e:
        return db_error(e)


@app.route("/api/expenses/<int:exp_id>", methods=["PUT"])
@login_required
@manager_required
def update_expense(exp_id):
    d = request.json or {}
    fields, vals = [], []
    for col, key in [("category", "category"), ("amount", "amount"),
                     ("description", "description"), ("expense_date", "date")]:
        if key in d:
            fields.append(f"{col}=%s"); vals.append(d[key])
    if not fields:
        return error("Nothing to update")
    vals.append(exp_id)
    try:
        query(f"UPDATE Expenses SET {','.join(fields)} WHERE Expenses_id=%s", vals, commit=True)
        return success({"updated": exp_id})
    except Exception as e:
        return db_error(e)


@app.route("/api/expenses/<int:exp_id>", methods=["DELETE"])
@login_required
@manager_required
def delete_expense(exp_id):
    try:
        query("DELETE FROM Expenses WHERE Expenses_id=%s", (exp_id,), commit=True)
        return success({"deleted": exp_id})
    except Exception as e:
        return db_error(e)


# ═══════════════════════════════════════════════════════════════
# DASHBOARD
# ═══════════════════════════════════════════════════════════════

@app.route("/api/dashboard/stats", methods=["GET"])
@login_required
@manager_required
def dashboard_stats():
    try:
        total_orders      = query("SELECT COUNT(*) AS n FROM `Order`", fetchone=True)["n"]
        total_revenue     = float(query(
            "SELECT COALESCE(SUM(grand_total),0) AS rev FROM Inovices WHERE payment_status='Paid'",
            fetchone=True
        )["rev"])
        active_employees  = query("SELECT COUNT(*) AS n FROM Employee WHERE status='Active'", fetchone=True)["n"]
        pending_orders    = query("SELECT COUNT(*) AS n FROM `Order` WHERE order_status='Pending'", fetchone=True)["n"]
        total_customers   = query("SELECT COUNT(*) AS n FROM Customer", fetchone=True)["n"]
        menu_items        = query("SELECT COUNT(*) AS n FROM Menu_item", fetchone=True)["n"]

        recent_orders = query(
            "SELECT o.Order_id, c.Name AS customer, o.order_type, o.total_price, "
            "       o.order_status, o.order_date, e.Employee_id AS employee_id, e.Name AS employee_name "
            "FROM `Order` o JOIN Customer c ON c.Customer_id=o.Customer_Customer_id "
            "LEFT JOIN Employee e ON e.Employee_id = o.Employee_Employee_id "
            "ORDER BY o.order_date DESC LIMIT 10"
        )

        revenue_by_type = query(
            "SELECT o.order_type, COALESCE(SUM(i.grand_total),0) AS revenue, COUNT(*) AS count "
            "FROM `Order` o JOIN Inovices i ON i.Order_Order_id=o.Order_id "
            "WHERE i.payment_status='Paid' GROUP BY o.order_type"
        )

        top_items = query(
            "SELECT mi.Name, SUM(oi.quantity) AS total_ordered "
            "FROM Order_has_Menu_item oi JOIN Menu_item mi ON mi.item_id=oi.Menu_item_id "
            "GROUP BY mi.Name ORDER BY total_ordered DESC LIMIT 5"
        )

        expenses_summary = query(
            "SELECT category, SUM(amount) AS total FROM Expenses GROUP BY category"
        )

        return success({
            "total_orders":      total_orders,
            "total_revenue":     total_revenue,
            "active_employees":  active_employees,
            "pending_orders":    pending_orders,
            "total_customers":   total_customers,
            "menu_items":        menu_items,
            "recent_orders":     recent_orders,
            "revenue_by_type":   revenue_by_type,
            "top_items":         top_items,
            "expenses_summary":  expenses_summary,
        })
    except Exception as e:
        return db_error(e)


# ═══════════════════════════════════════════════════════════════
# HEALTH CHECK
# ═══════════════════════════════════════════════════════════════

@app.route("/api/health", methods=["GET"])
def health():
    try:
        query("SELECT 1", fetchone=True)
        return success({"status": "ok", "db": "connected"})
    except Exception as e:
        return jsonify({"success": False, "status": "db_error", "message": str(e)}), 503


@app.route("/api/init-db", methods=["POST"])
def init_db():
    """Initialize missing tables and columns if needed."""
    try:
        # Add missing columns to Order table for dine-in table details
        try:
            query("ALTER TABLE `Order` ADD COLUMN table_number VARCHAR(45)", commit=True)
        except:
            pass  # Column might already exist
        
        try:
            query("ALTER TABLE `Order` ADD COLUMN table_type ENUM('Bar','VIP','Indoor','Outdoor')", commit=True)
        except:
            pass
        
        try:
            query("ALTER TABLE `Order` ADD COLUMN guests_count INT", commit=True)
        except:
            pass
        
        # Check if Payroll table exists
        try:
            query("SELECT 1 FROM Payroll LIMIT 1", fetchone=True)
        except:
            # Create Payroll table
            query("""
                CREATE TABLE Payroll (
                    payroll_id INT AUTO_INCREMENT PRIMARY KEY,
                    employee_id INT NOT NULL,
                    basic_salary DECIMAL(10,2) DEFAULT 0,
                    bonuses DECIMAL(10,2) DEFAULT 0,
                    deductions DECIMAL(10,2) DEFAULT 0,
                    payment_date DATE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (employee_id) REFERENCES Employee(Employee_id)
                )
            """, commit=True)
        
        # Add sample payroll data if empty
        if not query("SELECT 1 FROM Payroll LIMIT 1", fetchone=True):
            employees = query("SELECT Employee_id, salary FROM Employee WHERE status='Active' LIMIT 5")
            for emp in employees:
                query(
                    "INSERT INTO Payroll (employee_id, basic_salary, bonuses, deductions, payment_date) VALUES (%s, %s, %s, %s, CURDATE())",
                    (emp['Employee_id'], emp['salary'] or 5000, 500, 200, ), commit=True
                )
        
        return success({"message": "Database initialized successfully"})
    except Exception as e:
        return db_error(e)


# ─────────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)