"""One order, followed from the customer to delivery, with the databases compared at every step."""

import pytest

from qa_kit.testing import rule


def everywhere(status):
    return {"customer": status, "order management": status, "warehouse": status}


@rule("ORD-01", "Every paid order reaches the warehouse with the same products and quantities.")
def test_warehouse_gets_the_lines_the_customer_paid_for(data, ledger, check):
    cup, pot, sara = data.product(), data.product(), data.customer()
    sara.put_in_cart(cup, 3)
    sara.put_in_cart(pot)
    order = sara.checkout()["id"]
    check.used(order=order, lines=f"3 x {cup}, 1 x {pot}")
    paid_for = sorted([(cup, 3), (pot, 1)])
    check("lines in order management", ledger.lines("orders", order), paid_for)
    check("lines in the warehouse", ledger.lines("warehouse", order), paid_for)


@rule("ORD-02", "An order ships only after every line is picked.")
def test_half_picked_order_does_not_ship(data, ledger, check):
    cup, pot, sara = data.product(), data.product(), data.customer()
    order = sara.buy(cup, pot)
    check.used(order=order, picked=cup, not_picked=pot)
    data.warehouse.pick(order, cup)
    answer = data.warehouse.ship(order)
    check("answer with one line still on the shelf", answer.status, 409)
    check("message", answer.message, "Pick every line before shipping.")
    data.warehouse.pick(order, pot)
    check("status after picking the last line and shipping", data.warehouse.ship(order)["status"], "shipped")


@rule("ORD-03", "The customer, order management and the warehouse always show the same status for an order.")
def test_status_is_the_same_everywhere_until_delivery(data, ledger, check):
    sku, sara, warehouse = data.product(stock=5), data.customer(), data.warehouse
    order = sara.buy(sku)
    check.used(order=order, product=sku)
    check("after the order", ledger.statuses(order), everywhere("placed"))
    warehouse.pick(order, sku)
    check("after picking", ledger.statuses(order), everywhere("picked"))
    warehouse.ship(order)
    check("after shipping", ledger.statuses(order), everywhere("shipped"))
    warehouse.deliver(order)
    check("after delivery", ledger.statuses(order), everywhere("delivered"))
    check("what the customer reads in the app", sara.order(order)["status"], "delivered")
    check("stock at the end", ledger.stock(sku), {"free": 4, "reserved": 0})


@rule("ORD-03", "The customer, order management and the warehouse always show the same status for an order.")
def test_status_is_the_same_everywhere_after_a_cancel(data, ledger, check):
    sara = data.customer()
    order = sara.buy(data.product())
    sara.cancel(order)
    check.used(order=order)
    check("after the cancel", ledger.statuses(order), everywhere("cancelled"))


@pytest.mark.parametrize("last_step", ["shipped", "delivered"])
@rule("ORD-04", "An order cannot be cancelled after it ships.")
def test_shipped_order_cannot_be_cancelled(data, ledger, check, last_step):
    sku, sara = data.product(stock=5), data.customer()
    order = sara.buy(sku)
    data.warehouse.pick(order, sku)
    data.warehouse.ship(order)
    if last_step == "delivered":
        data.warehouse.deliver(order)
    check.used(order=order, status=last_step)
    check("answer", sara.cancel(order).status, 409)
    check("status", ledger.statuses(order), everywhere(last_step))
    check("stock", ledger.stock(sku), {"free": 4, "reserved": 0})
