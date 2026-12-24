"""The demo company: four systems, each with its own database.

    shop        products, carts, coupons, and the order status the customer sees
    orders      order management: orders, lines and charges
    warehouse   stock, picking and shipping
    events      the analytics feed

An order passes through all four, so a test can follow it and compare what each one recorded.
Prices are kept in halalas (100 halalas = 1 SAR) to avoid rounding errors.
"""

import json
import sqlite3
import threading
import time
import uuid
from collections import defaultdict
from contextlib import contextmanager
from datetime import UTC, date, datetime
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal, InvalidOperation
from functools import wraps
from pathlib import Path

from .faults import FAULTS

CURRENCY = "SAR"
ROLES = ("customer", "seller", "reviewer", "warehouse")
SERVICES = ("payment", "coupons", "events")
DECLINED_CARD = "demo-card-declined"

SCHEMAS = {
    "shop": """
        CREATE TABLE people(token TEXT PRIMARY KEY, id TEXT, name TEXT, role TEXT, phone TEXT);
        CREATE TABLE products(sku TEXT PRIMARY KEY, name_en TEXT, name_ar TEXT,
                              price INTEGER, first_price INTEGER, live INTEGER);
        CREATE TABLE cart_lines(customer TEXT, sku TEXT, quantity INTEGER, PRIMARY KEY(customer, sku));
        CREATE TABLE cart_coupons(customer TEXT PRIMARY KEY, code TEXT);
        CREATE TABLE coupons(code TEXT PRIMARY KEY, percent INTEGER, last_day TEXT);
        CREATE TABLE coupon_uses(code TEXT, customer TEXT);
        CREATE TABLE order_status(order_id TEXT PRIMARY KEY, status TEXT);
    """,
    "orders": """
        CREATE TABLE orders(id TEXT PRIMARY KEY, customer TEXT, request_key TEXT, status TEXT,
                            subtotal INTEGER, discount INTEGER, total INTEGER, created TEXT);
        CREATE TABLE lines(order_id TEXT, sku TEXT, name_en TEXT, name_ar TEXT, quantity INTEGER, price INTEGER);
        CREATE TABLE charges(id TEXT PRIMARY KEY, order_id TEXT, amount INTEGER);
    """,
    "warehouse": """
        CREATE TABLE stock(sku TEXT PRIMARY KEY, free INTEGER, reserved INTEGER);
        CREATE TABLE jobs(order_id TEXT PRIMARY KEY, status TEXT);
        CREATE TABLE job_lines(order_id TEXT, sku TEXT, quantity INTEGER, picked INTEGER);
    """,
    "events": "CREATE TABLE events(id INTEGER PRIMARY KEY, name TEXT, customer TEXT, body TEXT, at TEXT);",
}


class Refused(Exception):
    """The shop says no, in words the customer can read."""

    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def to_halalas(price):
    try:
        value = Decimal(str(price))
        if value <= 0 or value != value.quantize(Decimal("0.01")):
            raise InvalidOperation
    except InvalidOperation:
        raise Refused(400, "bad_price", "Enter a price above zero with at most two decimals.") from None
    return int(value * 100)


def to_text(halalas):
    return f"{halalas // 100}.{halalas % 100:02d}"


def new_id(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:10].upper()}"


def one_at_a_time(action):
    """Changes to one order wait for each other: two cancels, or a cancel while it ships."""

    @wraps(action)
    def wait_for_turn(self, *given):
        order_id = next(value for value in given if isinstance(value, str))
        with self._lock_for("order", order_id):
            return action(self, *given)

    return wait_for_turn


class Company:
    def __init__(self, folder, fault=None):
        if fault and fault not in FAULTS:
            raise ValueError(f"unknown fault: {fault}")
        self.folder = Path(folder)
        self.fault = fault
        self.down = set()
        self.today = date.today  # a test can move the shop to another day
        self._locks = defaultdict(threading.Lock)
        self._locks_guard = threading.Lock()
        self.folder.mkdir(parents=True, exist_ok=True)
        for name, schema in SCHEMAS.items():
            (self.folder / f"{name}.db").unlink(missing_ok=True)
            with self.db(name) as db:
                db.execute("PRAGMA journal_mode = WAL")
                db.executescript(schema)

    @contextmanager
    def db(self, name):
        connection = sqlite3.connect(self.folder / f"{name}.db", timeout=10, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA synchronous = OFF")
        try:
            yield connection
        finally:
            connection.close()

    def set_outage(self, service, down):
        if service not in SERVICES:
            raise Refused(400, "unknown_service", f"Choose one of: {', '.join(SERVICES)}.")
        (self.down.add if down else self.down.discard)(service)
        return {"down": sorted(self.down)}

    # People

    def login(self, name, role=None, phone=None):
        role = role or "customer"
        if role not in ROLES:
            raise Refused(400, "unknown_role", f"Choose one of these roles: {', '.join(ROLES)}.")
        person = {"token": uuid.uuid4().hex, "id": new_id("USR"), "name": name, "role": role, "phone": phone or ""}
        with self.db("shop") as db:
            db.execute("INSERT INTO people VALUES(:token, :id, :name, :role, :phone)", person)
        return person

    def who(self, token):
        with self.db("shop") as db:
            row = db.execute("SELECT * FROM people WHERE token = ?", (token,)).fetchone()
        if row is None:
            raise Refused(401, "sign_in", "Please sign in first.")
        return dict(row)

    # Catalogue

    def add_product(self, name_en, name_ar, price, stock):
        if not name_en or not name_ar:
            raise Refused(400, "missing_name", "Enter the name in English and in Arabic.")
        if not isinstance(stock, int) or stock < 0:
            raise Refused(400, "bad_stock", "Enter the stock as a whole number, zero or more.")
        sku, halalas = new_id("SKU"), to_halalas(price)
        with self.db("shop") as db:
            live = 1 if self.fault == "unapproved-visible" else 0
            db.execute("INSERT INTO products VALUES(?,?,?,?,?,?)", (sku, name_en, name_ar, halalas, halalas, live))
        with self.db("warehouse") as db:
            db.execute("INSERT INTO stock VALUES(?, ?, 0)", (sku, stock))
        return {"sku": sku, "status": "live" if live else "waiting for approval"}

    def approve_product(self, sku):
        with self.db("shop") as db:
            if db.execute("UPDATE products SET live = 1 WHERE sku = ?", (sku,)).rowcount == 0:
                raise Refused(404, "no_such_product", "We can't find this product.")
        return {"sku": sku, "status": "live"}

    def change_price(self, sku, price):
        with self.db("shop") as db:
            if db.execute("UPDATE products SET price = ? WHERE sku = ?", (to_halalas(price), sku)).rowcount == 0:
                raise Refused(404, "no_such_product", "We can't find this product.")
        return {"sku": sku, "price": to_text(to_halalas(price))}

    def add_coupon(self, code, percent, last_day):
        most = 150 if self.fault == "coupon-over-100" else 100
        if not code or type(percent) is not int or not 1 <= percent <= most:
            raise Refused(400, "bad_coupon", "Enter a code and a whole percentage from 1 to 100.")
        try:
            last_day = date.fromisoformat(last_day).isoformat()  # 20261231 is a date too
        except (TypeError, ValueError):
            raise Refused(400, "bad_date", "Enter the last day as a date, like 2026-12-31.") from None
        try:
            with self.db("shop") as db:
                db.execute("INSERT INTO coupons VALUES(?, ?, ?)", (code, percent, last_day))
        except sqlite3.IntegrityError:
            raise Refused(409, "coupon_exists", "There is already a coupon with this code.") from None
        return {"code": code, "percent": percent, "last_day": last_day}

    def _price(self, product):
        return product["first_price"] if self.fault == "old-price" else product["price"]

    def _free_stock(self):
        with self.db("warehouse") as db:
            return {row["sku"]: row["free"] for row in db.execute("SELECT sku, free FROM stock")}

    def products(self, search=None):
        with self.db("shop") as db:
            rows = db.execute("SELECT * FROM products WHERE live = 1 ORDER BY rowid").fetchall()
        free, wanted = self._free_stock(), (search or "").strip().casefold()
        found = []
        for row in rows:
            names = [row["name_en"]] if self.fault == "search-skips-arabic" else [row["name_en"], row["name_ar"]]
            if any(wanted in name.casefold() for name in names):
                found.append(
                    {
                        "sku": row["sku"],
                        "name_en": row["name_en"],
                        "name_ar": row["name_ar"],
                        "price": to_text(self._price(row)),
                        "sold_out": free.get(row["sku"], 0) < 1,
                    }
                )
        return found

    # Cart and coupons

    def set_quantity(self, customer, sku, quantity):
        most = 11 if self.fault == "quantity-eleven" else 10
        if type(quantity) is not int or not 1 <= quantity <= most:
            raise Refused(400, "bad_quantity", "Choose a whole number from 1 to 10.")
        with self.db("shop") as db:
            if db.execute("SELECT 1 FROM products WHERE sku = ? AND live = 1", (sku,)).fetchone() is None:
                raise Refused(404, "no_such_product", "We can't find this product.")
            if self._free_stock().get(sku, 0) < 1 and self.fault != "sold-out-buyable":
                raise Refused(409, "sold_out", "Sorry, this product is sold out.")
            db.execute(
                "INSERT INTO cart_lines VALUES(?, ?, ?) ON CONFLICT DO UPDATE SET quantity = excluded.quantity",
                (customer["id"], sku, quantity),
            )
        self.track("added_to_cart", customer, sku=sku, quantity=quantity)
        return self.cart(customer)

    def remove_line(self, customer, sku):
        with self.db("shop") as db:
            db.execute("DELETE FROM cart_lines WHERE customer = ? AND sku = ?", (customer["id"], sku))
        return self.cart(customer)

    def use_coupon(self, customer, code):
        if "coupons" in self.down:
            message = "Coupons are not available right now. You can still buy at the full price."
            raise Refused(503, "coupons_down", message)
        with self.db("shop") as db:
            coupon = db.execute("SELECT * FROM coupons WHERE code = ?", (code,)).fetchone()
            if coupon is None:
                raise Refused(404, "no_such_coupon", "We don't know this coupon. Check the spelling.")
            if self._expired(coupon):
                raise Refused(409, "coupon_expired", "This coupon has expired.")
            used = db.execute(
                "SELECT 1 FROM coupon_uses WHERE code = ? AND customer = ?", (code, customer["id"])
            ).fetchone()
            if used and self.fault != "coupon-twice":
                raise Refused(409, "coupon_used", "You have already used this coupon.")
            db.execute("INSERT OR REPLACE INTO cart_coupons VALUES(?, ?)", (customer["id"], code))
        return self.cart(customer)

    def _expired(self, coupon):
        return self.today().isoformat() > coupon["last_day"] and self.fault != "expired-coupon"

    def cart(self, customer):
        with self.db("shop") as db:
            rows = db.execute(
                "SELECT p.*, c.quantity FROM cart_lines c JOIN products p ON p.sku = c.sku"
                " WHERE c.customer = ? OR ? ORDER BY c.rowid",
                (customer["id"], self.fault == "shared-cart"),
            ).fetchall()
            coupon = db.execute(
                "SELECT k.* FROM cart_coupons c JOIN coupons k ON k.code = c.code WHERE c.customer = ?",
                (customer["id"],),
            ).fetchone()
        subtotal, lines = 0, []
        for row in rows:
            price = self._price(row)
            subtotal += price if self.fault == "quantity-ignored" else price * row["quantity"]
            lines.append(
                {
                    "sku": row["sku"],
                    "name_en": row["name_en"],
                    "name_ar": row["name_ar"],
                    "price": to_text(price),
                    "quantity": row["quantity"],
                    "total": to_text(price * row["quantity"]),
                }
            )
        discount, notice, reason = 0, "", ""
        if coupon and "coupons" in self.down:
            reason = "coupons_down"
            notice = "Coupons are not available right now. You can still buy at the full price."
            if self.fault == "coupon-outage-blocks":
                raise Refused(503, "cart_down", "Something went wrong.")
        elif coupon and self._expired(coupon):
            reason, notice = "coupon_expired", "This coupon has expired."
        elif coupon:
            rounding = ROUND_DOWN if self.fault == "coupon-rounds-down" else ROUND_HALF_UP
            exact = Decimal(subtotal) * coupon["percent"] / 100
            discount = int(exact.quantize(Decimal(1), rounding=rounding))
        return {
            "lines": lines,
            "coupon": coupon["code"] if coupon else None,
            "subtotal": to_text(subtotal),
            "discount": to_text(discount),
            "total": to_text(subtotal - discount),
            "currency": CURRENCY,
            "notice": notice,
            "notice_code": reason,
        }

    # Checkout

    def _lock_for(self, *key):
        with self._locks_guard:
            return self._locks[key]

    def checkout(self, customer, card, address, request_key):
        """Turn the cart into a paid order.

        The app sends the same request key when it repeats a request, for example after a lost
        connection. One customer's checkouts wait for each other, so neither a repeat nor a second
        window can pay for the same cart again.
        """
        if not request_key:
            raise Refused(400, "no_request_key", "The request has no key, so it can't be repeated safely.")
        lock = (customer["id"], request_key) if self.fault == "two-windows" else (customer["id"],)
        with self._lock_for(*lock):
            with self.db("orders") as db:
                earlier = db.execute(
                    "SELECT id, total FROM orders WHERE customer = ? AND request_key = ?",
                    (customer["id"], request_key),
                ).fetchone()
                if earlier and self.fault == "double-charge":
                    db.execute("INSERT INTO charges VALUES(?,?,?)", (new_id("CHG"), earlier["id"], earlier["total"]))
            if earlier:
                return self.order(customer, earlier["id"])
            return self._new_order(customer, card, address, request_key)

    def _new_order(self, customer, card, address, request_key):
        cart = self.cart(customer)
        if not cart["lines"]:
            raise Refused(409, "empty_cart", "Your cart is empty.")
        if cart["notice_code"] == "coupon_expired":
            # The customer agreed to a lower total, so show the new one before taking any money.
            with self.db("shop") as db:
                db.execute("DELETE FROM cart_coupons WHERE customer = ?", (customer["id"],))
            message = "Your coupon has expired, so the total has changed. Please check it and pay again."
            raise Refused(409, "total_changed", message)
        if self.fault == "two-windows":
            time.sleep(0.05)
        if not address:
            raise Refused(400, "no_address", "Enter the delivery address.")
        if "payment" in self.down and self.fault != "order-without-payment":
            message = "Payment is not available right now. Your cart is saved, so please try again in a few minutes."
            raise Refused(503, "payment_down", message)
        self._reserve(cart["lines"])
        if card == DECLINED_CARD and self.fault != "declined-order":
            self._put_back(cart["lines"])
            raise Refused(402, "card_declined", "Your card was declined. Please try another card.")

        order_id = new_id("ORD")
        subtotal, discount, total = (to_halalas_or_zero(cart[k]) for k in ("subtotal", "discount", "total"))
        amount = subtotal if self.fault == "charge-before-coupon" else total
        with self.db("orders") as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "INSERT INTO orders VALUES(?,?,?,?,?,?,?,?)",
                (order_id, customer["id"], request_key, "placed", subtotal, discount, total, now()),
            )
            db.executemany(
                "INSERT INTO lines VALUES(?,?,?,?,?,?)",
                [
                    (order_id, n["sku"], n["name_en"], n["name_ar"], n["quantity"], to_halalas(n["price"]))
                    for n in cart["lines"]
                ],
            )
            db.execute("INSERT INTO charges VALUES(?, ?, ?)", (new_id("CHG"), order_id, amount))
            db.execute("COMMIT")

        lines = cart["lines"]
        if self.fault == "line-lost" and len(lines) > 1:
            lines = lines[:-1]
        with self.db("warehouse") as db:
            db.execute("INSERT INTO jobs VALUES(?, 'placed')", (order_id,))
            db.executemany(
                "INSERT INTO job_lines VALUES(?, ?, ?, 0)", [(order_id, n["sku"], n["quantity"]) for n in lines]
            )
        with self.db("shop") as db:
            db.execute("INSERT INTO order_status VALUES(?, 'placed')", (order_id,))
            db.execute("DELETE FROM cart_lines WHERE customer = ?", (customer["id"],))
            db.execute("DELETE FROM cart_coupons WHERE customer = ?", (customer["id"],))
            if cart["coupon"] and discount:
                db.execute("INSERT INTO coupon_uses VALUES(?, ?)", (cart["coupon"], customer["id"]))

        event = {"order": order_id, "total": to_text(total), "currency": CURRENCY, "lines": len(cart["lines"])}
        if self.fault == "event-without-total":
            del event["total"]
        if self.fault == "phone-in-event":
            event["phone"] = customer["phone"]
        self.track("purchase", customer, **event)
        return self.order(customer, order_id)

    def _reserve(self, lines):
        """Hold the stock of every line, or of none."""
        if self.fault == "no-reservation":
            return
        if self.fault == "oversell":
            free = self._free_stock()
            time.sleep(0.05)
            if any(free[line["sku"]] < line["quantity"] for line in lines):
                raise Refused(409, "sold_out", "Sorry, one of the products has just sold out.")
            with self.db("warehouse") as db:
                for line in lines:
                    db.execute(
                        "UPDATE stock SET free = max(free - ?, 0) WHERE sku = ?", (line["quantity"], line["sku"])
                    )
            return
        with self.db("warehouse") as db:
            db.execute("BEGIN IMMEDIATE")
            for line in lines:
                held = db.execute(
                    "UPDATE stock SET free = free - :n, reserved = reserved + :n WHERE sku = :sku AND free >= :n",
                    {"n": line["quantity"], "sku": line["sku"]},
                ).rowcount
                if not held:
                    db.execute("COMMIT" if self.fault == "half-reserved" else "ROLLBACK")
                    raise Refused(409, "sold_out", f"Sorry, there is not enough stock of {line['name_en']}.")
            db.execute("COMMIT")

    def _put_back(self, lines):
        with self.db("warehouse") as db:
            for line in lines:
                db.execute(
                    "UPDATE stock SET free = free + :n, reserved = reserved - :n WHERE sku = :sku",
                    {"n": line["quantity"], "sku": line["sku"]},
                )

    # Orders

    def order(self, customer, order_id):
        with self.db("orders") as db:
            row = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
            lines = db.execute("SELECT * FROM lines WHERE order_id = ? ORDER BY rowid", (order_id,)).fetchall()
        if row is None or (row["customer"] != customer["id"] and self.fault != "open-orders"):
            raise Refused(404, "no_such_order", "We can't find this order.")
        with self.db("shop") as db:
            status = db.execute("SELECT status FROM order_status WHERE order_id = ?", (order_id,)).fetchone()
        return {
            "id": order_id,
            "status": status["status"],
            "lines": [
                {
                    "sku": n["sku"],
                    "name_en": n["name_en"],
                    "name_ar": n["name_ar"],
                    "quantity": n["quantity"],
                    "price": to_text(n["price"]),
                }
                for n in lines
            ],
            "subtotal": to_text(row["subtotal"]),
            "discount": to_text(row["discount"]),
            "total": to_text(row["total"]),
            "currency": CURRENCY,
        }

    @one_at_a_time
    def cancel(self, customer, order_id):
        order = self.order(customer, order_id)
        status = self._job(order_id)["status"]
        if status == "cancelled":
            raise Refused(409, "already_cancelled", "This order is already cancelled.")
        if status in ("shipped", "delivered") and self.fault != "cancel-after-shipping":
            raise Refused(409, "already_shipped", "This order has already shipped, so it can't be cancelled.")
        if self.fault != "stock-lost-on-cancel":
            self._put_back(order["lines"])
        self._set_status(order_id, "cancelled")
        return self.order(customer, order_id)

    # Warehouse

    def _job(self, order_id):
        with self.db("warehouse") as db:
            job = db.execute("SELECT * FROM jobs WHERE order_id = ?", (order_id,)).fetchone()
            lines = db.execute("SELECT * FROM job_lines WHERE order_id = ? ORDER BY rowid", (order_id,)).fetchall()
        if job is None:
            raise Refused(404, "no_such_order", "The warehouse has no job for this order.")
        return {
            "order": order_id,
            "status": job["status"],
            "lines": [{"sku": n["sku"], "quantity": n["quantity"], "picked": bool(n["picked"])} for n in lines],
        }

    def jobs(self):
        with self.db("warehouse") as db:
            ids = [r["order_id"] for r in db.execute("SELECT order_id FROM jobs ORDER BY rowid DESC LIMIT 20")]
        return [self._job(order_id) for order_id in ids]

    @one_at_a_time
    def pick(self, order_id, sku):
        if self._job(order_id)["status"] != "placed":
            raise Refused(409, "not_open", "This order is not waiting to be picked.")
        with self.db("warehouse") as db:
            changed = db.execute("UPDATE job_lines SET picked = 1 WHERE order_id = ? AND sku = ?", (order_id, sku))
            if changed.rowcount == 0:
                raise Refused(404, "no_such_line", "This product is not in the order.")
        if all(line["picked"] for line in self._job(order_id)["lines"]):
            self._set_status(order_id, "picked")
        return self._job(order_id)

    @one_at_a_time
    def ship(self, order_id):
        job = self._job(order_id)
        if job["status"] not in ("placed", "picked"):
            raise Refused(409, "not_open", f"This order is already {job['status']}.")
        if job["status"] == "placed" and self.fault != "ship-half-picked":
            raise Refused(409, "not_picked", "Pick every line before shipping.")
        with self.db("warehouse") as db:
            for line in job["lines"]:
                db.execute("UPDATE stock SET reserved = reserved - ? WHERE sku = ?", (line["quantity"], line["sku"]))
        self._set_status(order_id, "shipped")
        return self._job(order_id)

    @one_at_a_time
    def deliver(self, order_id):
        if self._job(order_id)["status"] != "shipped":
            raise Refused(409, "not_shipped", "Only a shipped order can be delivered.")
        self._set_status(order_id, "delivered")
        return self._job(order_id)

    def _set_status(self, order_id, status):
        with self.db("warehouse") as db:
            db.execute("UPDATE jobs SET status = ? WHERE order_id = ?", (status, order_id))
        with self.db("orders") as db:
            db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
        if self.fault != "stale-status":
            with self.db("shop") as db:
                db.execute("UPDATE order_status SET status = ? WHERE order_id = ?", (status, order_id))

    # Events

    def track(self, name, customer, **body):
        if "events" in self.down:
            if self.fault == "event-outage-blocks" and name == "purchase":
                raise Refused(503, "events_down", "Something went wrong.")
            return
        with self.db("events") as db:
            db.execute(
                "INSERT INTO events(name, customer, body, at) VALUES(?, ?, ?, ?)",
                (name, customer["id"], json.dumps(body), now()),
            )


def to_halalas_or_zero(text):
    return int(Decimal(text) * 100)


def now():
    return datetime.now(UTC).isoformat(timespec="seconds")
