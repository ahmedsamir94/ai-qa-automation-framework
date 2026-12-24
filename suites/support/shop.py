"""The people who use the shop, as the tests see them: customers, the seller, the reviewer, the warehouse."""

import uuid

import requests

GOOD_CARD, DECLINED_CARD = "demo-card-ok", "demo-card-declined"
ADDRESS = "12 Demo Street, Riyadh"


class Answer:
    """What the shop answered. Reading a value from a refusal fails with the shop's own words."""

    def __init__(self, status, body):
        self.status, self.body = status, body

    def __getitem__(self, key):
        assert self.status < 400, f"the shop refused: {self.status} {self.body}"
        return self.body[key]

    @property
    def message(self):
        return self.body.get("message", "")


class Shop:
    """Calls the API. `keep` gets every call, so a failed test can show exactly what happened."""

    def __init__(self, url, keep=None):
        self.url, self.keep = url, keep or (lambda step, **content: None)
        self.http = requests.Session()

    def call(self, method, path, person=None, /, **fields):
        headers = {"Authorization": f"Bearer {person.token}"} if person else {}
        reply = self.http.request(method, self.url + path, json=fields, headers=headers, timeout=15)
        body = reply.json()
        who = person.role if person else "no one signed in"
        shown = {key: value for key, value in body.items() if key != "token"} if isinstance(body, dict) else body
        self.keep(f"{method} {path} as {who} -> {reply.status_code}", sent=fields, answer=shown)
        return Answer(reply.status_code, body)

    def outage(self, service, down):
        return self.call("POST", "/demo/outage", service=service, down=down)


class Person:
    role = "customer"

    def __init__(self, shop, name="Test user", phone=""):
        self.shop, self.name, self.phone = shop, name, phone
        account = shop.call("POST", "/api/login", name=name, role=self.role, phone=phone)
        self.id, self.token = account["id"], account["token"]

    def call(self, method, path, /, **fields):
        return self.shop.call(method, path, self, **fields)


class Customer(Person):
    def find(self, text=""):
        return self.call("GET", f"/api/products?search={requests.utils.quote(text)}").body

    def product(self, sku):
        """The product as this customer sees it, or None when it is not in the shop."""
        return next((product for product in self.find() if product["sku"] == sku), None)

    def put_in_cart(self, sku, quantity=1):
        return self.call("PUT", f"/api/cart/lines/{sku}", quantity=quantity)

    def cart(self):
        return self.call("GET", "/api/cart")

    def use_coupon(self, code):
        return self.call("POST", "/api/cart/coupon", code=code)

    def checkout(self, card=GOOD_CARD, request_key=None):
        key = request_key or uuid.uuid4().hex
        return self.call("POST", "/api/checkout", card=card, address=ADDRESS, request_key=key)

    def buy(self, *skus):
        """Put one of each product in the cart and pay. Returns the order number."""
        for sku in skus:
            assert self.put_in_cart(sku).status == 200
        return self.checkout()["id"]

    def order(self, order_id):
        return self.call("GET", f"/api/orders/{order_id}")

    def cancel(self, order_id):
        return self.call("POST", f"/api/orders/{order_id}/cancel")


class Seller(Person):
    role = "seller"

    def add_product(self, name_en, name_ar, price, stock):
        fields = {"name_en": name_en, "name_ar": name_ar, "price": price, "stock": stock}
        return self.call("POST", "/api/seller/products", **fields)["sku"]

    def change_price(self, sku, price):
        return self.call("PATCH", f"/api/seller/products/{sku}", price=price)

    def add_coupon(self, code, percent, last_day):
        return self.call("POST", "/api/seller/coupons", code=code, percent=percent, last_day=last_day)["code"]


class Reviewer(Person):
    role = "reviewer"

    def approve(self, sku):
        return self.call("POST", f"/api/review/products/{sku}/approve")


class Warehouse(Person):
    role = "warehouse"

    def pick(self, order_id, sku):
        return self.call("POST", f"/api/warehouse/orders/{order_id}/pick", sku=sku)

    def ship(self, order_id):
        return self.call("POST", f"/api/warehouse/orders/{order_id}/ship")

    def deliver(self, order_id):
        return self.call("POST", f"/api/warehouse/orders/{order_id}/deliver")
