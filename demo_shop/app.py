"""The web server of the demo shop. Python standard library only."""

import json
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .faults import PAGE_FAULTS
from .systems import Company, Refused

WEB = Path(__file__).parent / "web"
FILES = {
    "/": ("shop.html", "text/html"),
    "/seller": ("seller.html", "text/html"),
    "/warehouse": ("warehouse.html", "text/html"),
    "/common.js": ("common.js", "text/javascript"),
    "/shop.js": ("shop.js", "text/javascript"),
    "/seller.js": ("seller.js", "text/javascript"),
    "/warehouse.js": ("warehouse.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}


# method, address, who may call it, what it runs, the fields it takes from the request
ROUTES = [
    ("POST", r"/api/login", "anyone", Company.login, ["name", "role", "phone"]),
    ("GET", r"/api/products", "anyone", Company.products, ["search"]),
    ("GET", r"/api/cart", "customer", Company.cart, []),
    ("PUT", r"/api/cart/lines/([\w-]+)", "customer", Company.set_quantity, ["quantity"]),
    ("DELETE", r"/api/cart/lines/([\w-]+)", "customer", Company.remove_line, []),
    ("POST", r"/api/cart/coupon", "customer", Company.use_coupon, ["code"]),
    ("POST", r"/api/checkout", "customer", Company.checkout, ["card", "address", "request_key"]),
    ("GET", r"/api/orders/([\w-]+)", "customer", Company.order, []),
    ("POST", r"/api/orders/([\w-]+)/cancel", "customer", Company.cancel, []),
    ("POST", r"/api/seller/products", "seller", Company.add_product, ["name_en", "name_ar", "price", "stock"]),
    ("PATCH", r"/api/seller/products/([\w-]+)", "seller", Company.change_price, ["price"]),
    ("POST", r"/api/seller/coupons", "seller", Company.add_coupon, ["code", "percent", "last_day"]),
    ("POST", r"/api/review/products/([\w-]+)/approve", "reviewer", Company.approve_product, []),
    ("GET", r"/api/warehouse/orders", "warehouse", Company.jobs, []),
    ("POST", r"/api/warehouse/orders/([\w-]+)/pick", "warehouse", Company.pick, ["sku"]),
    ("POST", r"/api/warehouse/orders/([\w-]+)/ship", "warehouse", Company.ship, []),
    ("POST", r"/api/warehouse/orders/([\w-]+)/deliver", "warehouse", Company.deliver, []),
    # A real shop has no such address. The outage tests use it to switch a service off and on.
    ("POST", r"/demo/outage", "anyone", Company.set_outage, ["service", "down"]),
]
ROUTES = [(method, re.compile(address), role, action, fields) for method, address, role, action, fields in ROUTES]


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    wbufsize = 64 * 1024  # send headers and body together
    company: Company

    def log_message(self, *args):
        pass

    def do_GET(self):
        self.answer("GET")

    def do_POST(self):
        self.answer("POST")

    def do_PUT(self):
        self.answer("PUT")

    def do_PATCH(self):
        self.answer("PATCH")

    def do_DELETE(self):
        self.answer("DELETE")

    def answer(self, method):
        url = urlsplit(self.path)
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if method == "GET" and url.path in FILES:
            name, kind = FILES[url.path]
            page = (WEB / name).read_text(encoding="utf-8")
            file, right, wrong = PAGE_FAULTS.get(self.company.fault, ("", "", ""))
            if file == name:
                page = page.replace(right, wrong)
            return self.send(200, page.encode(), f"{kind}; charset=utf-8")
        try:
            return self.send_json(200, self.run(method, url, raw))
        except Refused as no:
            return self.send_json(no.status, {"error": no.code, "message": no.message})

    def run(self, method, url, raw):
        for wanted, address, role, action, fields in ROUTES:
            match = address.fullmatch(url.path)
            if wanted != method or not match:
                continue
            try:
                body = json.loads(raw or b"{}")
            except ValueError:
                body = None
            if not isinstance(body, dict):
                raise Refused(400, "bad_json", "The request body is not valid JSON.")
            sent = {key: values[0] for key, values in parse_qs(url.query).items()} | body
            person = self.allowed(role) if role != "anyone" else None
            first = [person] if role == "customer" else []
            return action(self.company, *first, *match.groups(), *[sent.get(field) for field in fields])
        raise Refused(404, "no_such_address", "There is nothing at this address.")

    def allowed(self, role):
        person = self.company.who(self.headers.get("Authorization", "").removeprefix("Bearer "))
        unchecked = role == "warehouse" and self.company.fault == "no-staff-check"
        if person["role"] != role and not unchecked:
            raise Refused(403, "not_allowed", "Your account can't do this.")
        return person

    def send_json(self, status, answer):
        self.send(status, json.dumps(answer, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def send(self, status, content, kind):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128

    def handle_error(self, request, client_address):
        # Browsers close connections when a page closes. That is not worth a traceback.
        if not isinstance(sys.exception(), ConnectionError):
            super().handle_error(request, client_address)


def start(folder, port=0, fault=None):
    """Start the shop in the background. Port 0 picks a free one."""
    company = Company(folder, fault)
    server = Server(("127.0.0.1", port), type("ShopHandler", (Handler,), {"company": company}))
    server.company = company
    server.url = f"http://127.0.0.1:{server.server_port}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
