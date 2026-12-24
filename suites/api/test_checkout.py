from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from qa_kit.testing import rule
from suites.support.shop import DECLINED_CARD


@rule("PAY-01", "The same checkout request sent twice creates one order and one charge.")
def test_repeated_request_does_not_pay_twice(data, ledger, check):
    sku, sara = data.product(price="80.00"), data.customer()
    sara.put_in_cart(sku)
    first = sara.checkout(request_key="lost-connection")["id"]
    second = sara.checkout(request_key="lost-connection")["id"]
    check.used(product=sku, customer=sara.id, request_key="lost-connection")
    check("both answers name the same order", first == second, True)
    check("orders in order management", len(ledger.orders_of(sara)), 1)
    check("charges, in halalas", ledger.charges(first), [8000])


@rule("PAY-01", "The same checkout request sent twice creates one order and one charge.")
def test_eight_copies_at_the_same_moment_pay_once(data, ledger, check):
    sku, sara = data.product(price="80.00"), data.customer()
    sara.put_in_cart(sku)
    with ThreadPoolExecutor(8) as pool:
        answers = list(pool.map(lambda _: sara.checkout(request_key="double-tap"), range(8)))
    check.used(product=sku, customer=sara.id, copies=8)
    check("different order numbers in the answers", len({answer["id"] for answer in answers}), 1)
    check("orders in order management", len(ledger.orders_of(sara)), 1)
    check("charges, in halalas", ledger.charges(answers[0]["id"]), [8000])


@rule("PAY-02", "A declined card creates no order, holds no stock and keeps the cart.")
def test_declined_card_leaves_everything_as_it_was(data, ledger, check):
    sku, sara = data.product(stock=5), data.customer()
    sara.put_in_cart(sku, 2)
    check.used(product=sku, stock=5, quantity=2, card=DECLINED_CARD)
    answer = sara.checkout(card=DECLINED_CARD)
    check("answer", answer.status, 402)
    check("message", answer.message, "Your card was declined. Please try another card.")
    check("orders", ledger.orders_of(sara), [])
    check("stock", ledger.stock(sku), {"free": 5, "reserved": 0})
    check("quantity still in the cart", sara.cart()["lines"][0]["quantity"], 2)
    check("status after paying with another card", sara.checkout()["status"], "placed")


@rule("PAY-03", "The amount charged is the cart total after the coupon.")
def test_charge_is_the_total_after_the_coupon(data, ledger, check):
    sku, code, sara = data.product(price="33.35"), data.coupon(10), data.customer()
    sara.put_in_cart(sku, 2)
    total = sara.use_coupon(code)["total"]
    order = sara.checkout()["id"]
    check.used(product=sku, price="33.35", quantity=2, coupon="10%", order=order)
    check("total shown to the customer", total, "60.03")
    check("charge in the database, in halalas", ledger.charges(order), [6003])


@pytest.mark.parametrize("attempt", range(1, 4))
@rule("PAY-04", "Paying for the same cart in two windows creates one order.")
def test_two_windows_pay_once(data, ledger, check, attempt):
    sku, code, sara = data.product(price="80.00", stock=10), data.coupon(10), data.customer()
    sara.put_in_cart(sku)
    sara.use_coupon(code)
    together = Barrier(2)

    def pay(window):
        together.wait()
        return sara.checkout(request_key=f"window-{window}").status

    with ThreadPoolExecutor(2) as pool:
        answers = sorted(pool.map(pay, [1, 2]))
    check.used(product=sku, customer=sara.id, coupon=code, attempt=attempt)
    check("answers", answers, [200, 409])
    check("orders", len(ledger.orders_of(sara)), 1)
    check("stock", ledger.stock(sku), {"free": 9, "reserved": 1})
