from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from qa_kit.testing import rule


@rule("STK-01", "Placing an order reserves its stock.")
def test_order_reserves_its_stock(data, ledger, check):
    sku, sara = data.product(stock=5), data.customer()
    sara.put_in_cart(sku, 2)
    check("stock while it is only in the cart", ledger.stock(sku), {"free": 5, "reserved": 0})
    sara.checkout()
    check.used(product=sku, stock=5, quantity=2)
    check("stock after the order", ledger.stock(sku), {"free": 3, "reserved": 2})


@pytest.mark.parametrize("attempt", range(1, 4))
@rule(
    "STK-02",
    "When two customers buy the last item at the same time, one order goes through and the other is refused.",
)
def test_last_item_is_sold_once(data, ledger, check, attempt):
    sku, customers = data.product(stock=1), [data.customer(), data.customer("Omar Test")]
    for customer in customers:
        customer.put_in_cart(sku)
    together = Barrier(2)

    def pay(customer):
        together.wait()
        return customer.checkout().status

    with ThreadPoolExecutor(2) as pool:
        answers = sorted(pool.map(pay, customers))
    check.used(product=sku, stock=1, attempt=attempt)
    check("answers", answers, [200, 409])
    check("stock", ledger.stock(sku), {"free": 0, "reserved": 1})


@rule("STK-03", "Cancelling an order puts its stock back.")
def test_cancelled_order_gives_its_stock_back(data, ledger, check):
    sku, sara = data.product(stock=5), data.customer()
    sara.put_in_cart(sku, 2)
    order = sara.checkout()["id"]
    check.used(product=sku, stock=5, quantity=2, order=order)
    check("status after cancelling", sara.cancel(order)["status"], "cancelled")
    check("stock", ledger.stock(sku), {"free": 5, "reserved": 0})
    check("answer to a second cancel", sara.cancel(order).status, 409)
    check("stock after the second cancel", ledger.stock(sku), {"free": 5, "reserved": 0})


@pytest.mark.parametrize("attempt", range(1, 6))
@rule("STK-03", "Cancelling an order puts its stock back.")
def test_two_cancels_at_the_same_moment_give_the_stock_back_once(data, ledger, check, attempt):
    sku, sara = data.product(stock=5), data.customer()
    order, together = sara.buy(sku), Barrier(4)

    def cancel(_):
        together.wait()
        return sara.cancel(order).status

    with ThreadPoolExecutor(4) as pool:
        answers = sorted(pool.map(cancel, range(4)))
    check.used(product=sku, stock=5, order=order, attempt=attempt)
    check("answers", answers, [200, 409, 409, 409])
    check("stock", ledger.stock(sku), {"free": 5, "reserved": 0})


@rule("STK-04", "An order with one line out of stock is refused as a whole, and nothing stays reserved.")
def test_one_short_line_refuses_the_whole_order(data, ledger, check):
    plenty, scarce, sara = data.product(stock=5), data.product(stock=1), data.customer()
    sara.put_in_cart(plenty, 2)
    sara.put_in_cart(scarce, 2)
    check.used(first_line=f"2 of {plenty}, stock 5", second_line=f"2 of {scarce}, stock 1")
    check("answer", sara.checkout().status, 409)
    check("orders", ledger.orders_of(sara), [])
    check("stock of the first line", ledger.stock(plenty), {"free": 5, "reserved": 0})
    check("stock of the second line", ledger.stock(scarce), {"free": 1, "reserved": 0})
