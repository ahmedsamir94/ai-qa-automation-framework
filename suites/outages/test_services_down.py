"""Each test switches a service off on purpose and checks what the customer is left with."""

from qa_kit.testing import rule

NO_COUPONS = "Coupons are not available right now. You can still buy at the full price."
NO_PAYMENT = "Payment is not available right now. Your cart is saved, so please try again in a few minutes."


@rule("RES-01", "When payment is down, checkout says so in plain words, creates no order and keeps the cart.")
def test_payment_outage_loses_nothing(data, shop, ledger, outage, check):
    sku, sara = data.product(stock=5), data.customer()
    sara.put_in_cart(sku, 2)
    outage("payment")
    answer = sara.checkout(request_key="same-request")
    check.used(product=sku, stock=5, quantity=2, service="payment")
    check("answer", answer.status, 503)
    check("message", answer.message, NO_PAYMENT)
    check("orders", ledger.orders_of(sara), [])
    check("stock", ledger.stock(sku), {"free": 5, "reserved": 0})
    check("quantity still in the cart", sara.cart()["lines"][0]["quantity"], 2)
    shop.outage("payment", down=False)
    check("the same request when payment is back", sara.checkout(request_key="same-request")["status"], "placed")


@rule("RES-02", "When coupons are down, the customer can still buy at the full price.")
def test_buying_at_full_price_while_coupons_are_down(data, outage, check):
    sku, code, sara = data.product(price="50.00"), data.coupon(20), data.customer()
    sara.put_in_cart(sku)
    outage("coupons")
    check.used(product=sku, price="50.00", coupon=code, service="coupons")
    check("message when the coupon is used", sara.use_coupon(code).message, NO_COUPONS)
    check("amount paid", sara.checkout()["total"], "50.00")


@rule("RES-02", "When coupons are down, the customer can still buy at the full price.")
def test_coupon_already_in_the_cart_is_not_lost_in_an_outage(data, shop, outage, check):
    sku, code, sara = data.product(price="50.00"), data.coupon(20), data.customer()
    sara.put_in_cart(sku)
    check("total before the outage", sara.use_coupon(code)["total"], "40.00")
    outage("coupons")
    check.used(product=sku, price="50.00", coupon=code, service="coupons")
    cart = sara.cart()
    check("total during the outage", cart["total"], "50.00")
    check("notice during the outage", cart["notice"], NO_COUPONS)
    check("amount paid", sara.checkout()["total"], "50.00")
    shop.outage("coupons", down=False)
    sara.put_in_cart(sku)
    check("the coupon still works on the next order", sara.use_coupon(code)["total"], "40.00")


@rule("RES-03", "When events are down, the purchase still completes.")
def test_purchase_completes_without_the_event_feed(data, ledger, outage, check):
    sku, sara = data.product(), data.customer()
    outage("events")
    order = sara.buy(sku)
    check.used(order=order, service="events")
    check("status of the order", ledger.statuses(order)["order management"], "placed")
    check("purchase events recorded", len(ledger.events(sara, "purchase")), 0)
