"""Fresh test data in one command, checked before anyone uses it.

    python -m suites.support.data --url http://127.0.0.1:8080

Stale data is a common reason for a test to fail when the product is fine: the item sold out
yesterday, the coupon was already used. So every run makes its own data, looks it up again the way
a customer would, and stops at once if something is not there.
"""

import argparse
import json
import uuid
from datetime import date, timedelta

from .shop import Customer, Reviewer, Seller, Shop, Warehouse

FAR_AWAY = "2099-12-31"


class Data:
    def __init__(self, shop):
        self.shop = shop
        self.seller, self.reviewer = Seller(shop, "Test seller"), Reviewer(shop, "Test reviewer")
        self.warehouse = Warehouse(shop, "Test picker")

    def customer(self, name="Sara Test", phone="+966 00 000 0000"):
        return Customer(self.shop, name, phone)

    def product(self, price="25.00", stock=50, name_en="Test cup", name_ar="كوب تجريبي", approved=True):
        sku = self.seller.add_product(name_en, name_ar, price, stock)
        if approved:
            self.reviewer.approve(sku)
        return sku

    def coupon(self, percent=10, last_day=FAR_AWAY):
        return self.seller.add_coupon(f"TEST-{uuid.uuid4().hex[:8].upper()}", percent, last_day)


def day(offset):
    """A date as text: 0 is today, -1 is yesterday."""
    return (date.today() + timedelta(days=offset)).isoformat()


def make(url):
    """One set of data for a manual session or for another tool."""
    data = Data(Shop(url))
    made = {
        "product in stock": data.product(price="33.35", stock=20, name_en="Fresh product in stock"),
        "last one in stock": data.product(price="12.00", stock=1, name_en="Fresh product, last one"),
        "sold-out product": data.product(price="80.00", stock=0, name_en="Fresh product, sold out"),
        "waiting for approval": data.product(name_en="Fresh product, not approved", approved=False),
        "coupon of 10%": data.coupon(10),
        "expired coupon": data.coupon(25, day(-1)),
    }
    visitor = data.customer()
    seen = {name: visitor.product(made[name]) for name in list(made)[:4]}
    ready = (
        seen["product in stock"] is not None
        and not seen["product in stock"]["sold_out"]
        and not seen["last one in stock"]["sold_out"]
        and seen["sold-out product"]["sold_out"]
        and seen["waiting for approval"] is None
        and visitor.use_coupon(made["coupon of 10%"]).status == 200
        and visitor.use_coupon(made["expired coupon"]).status == 409
    )
    if not ready:
        raise SystemExit("The new data is not in the state the tests need, so nothing should run on it.")
    return made


if __name__ == "__main__":
    options = argparse.ArgumentParser(description="Make fresh test data in a running demo shop.")
    options.add_argument("--url", default="http://127.0.0.1:8080")
    print(json.dumps(make(options.parse_args().url), indent=2))
