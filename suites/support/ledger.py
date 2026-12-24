"""Reads the four databases directly, to compare what each system recorded for the same order.

A screen or an API can show the right thing while the record behind it is wrong, so the tests ask
the source as well.
"""

import json
import sqlite3
from contextlib import closing
from pathlib import Path


class Ledger:
    def __init__(self, folder):
        self.folder = Path(folder)

    def ask(self, system, sql, *values):
        with closing(sqlite3.connect(self.folder / f"{system}.db")) as db:
            db.execute("PRAGMA query_only = ON")
            return db.execute(sql, values).fetchall()

    def stock(self, sku):
        free, reserved = self.ask("warehouse", "SELECT free, reserved FROM stock WHERE sku = ?", sku)[0]
        return {"free": free, "reserved": reserved}

    def orders_of(self, customer):
        return [row[0] for row in self.ask("orders", "SELECT id FROM orders WHERE customer = ?", customer.id)]

    def charges(self, order_id):
        """The amounts charged for an order, in halalas."""
        return [row[0] for row in self.ask("orders", "SELECT amount FROM charges WHERE order_id = ?", order_id)]

    def lines(self, system, order_id):
        table = {"orders": "lines", "warehouse": "job_lines"}[system]
        return sorted(self.ask(system, f"SELECT sku, quantity FROM {table} WHERE order_id = ?", order_id))

    def statuses(self, order_id):
        """The status of one order in each system that keeps its own copy."""
        return {
            "customer": self.ask("shop", "SELECT status FROM order_status WHERE order_id = ?", order_id)[0][0],
            "order management": self.ask("orders", "SELECT status FROM orders WHERE id = ?", order_id)[0][0],
            "warehouse": self.ask("warehouse", "SELECT status FROM jobs WHERE order_id = ?", order_id)[0][0],
        }

    def events(self, customer, name=None):
        rows = self.ask("events", "SELECT name, body FROM events WHERE customer = ? ORDER BY id", customer.id)
        return [json.loads(body) | {"event": event} for event, body in rows if name in (None, event)]
