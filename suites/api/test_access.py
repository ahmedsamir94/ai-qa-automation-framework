import pytest

from qa_kit.testing import rule


@rule("SEC-01", "A customer can open only their own orders.")
def test_another_customer_cannot_open_or_cancel_an_order(data, ledger, check):
    sara, omar = data.customer(), data.customer("Omar Test")
    order = sara.buy(data.product())
    check.used(order=order, owner=sara.id, other_customer=omar.id)
    check("the owner opens it", sara.order(order).status, 200)
    answer = omar.order(order)
    check("the other customer opens it", answer.status, 404)
    check("message says nothing about the owner", answer.message, "We can't find this order.")
    check("the other customer cancels it", omar.cancel(order).status, 404)
    check("status of the order", ledger.statuses(order)["order management"], "placed")


@rule("SEC-01", "A customer can open only their own orders.")
def test_nobody_opens_an_order_without_signing_in(data, shop, check):
    order = data.customer().buy(data.product())
    check.used(order=order)
    check("answer", shop.call("GET", f"/api/orders/{order}").status, 401)


@pytest.mark.parametrize("action", ["pick", "ship", "deliver"])
@pytest.mark.parametrize("role", ["customer", "seller"])
@rule("SEC-02", "Only warehouse staff can pick, ship or deliver.")
def test_other_roles_cannot_do_warehouse_work(data, ledger, check, role, action):
    sku, sara = data.product(), data.customer()
    order = sara.buy(sku)
    person = sara if role == "customer" else data.seller
    if action != "pick":
        data.warehouse.pick(order, sku)
    if action == "deliver":
        data.warehouse.ship(order)
    before = ledger.statuses(order)["warehouse"]
    check.used(order=order, role=role, action=action)
    check("answer", person.call("POST", f"/api/warehouse/orders/{order}/{action}", sku=sku).status, 403)
    check("status in the warehouse is unchanged", ledger.statuses(order)["warehouse"], before)
