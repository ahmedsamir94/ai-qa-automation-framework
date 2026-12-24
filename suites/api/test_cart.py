import pytest

from qa_kit.testing import rule


@rule("CRT-01", "The cart total is the sum of price times quantity of each line.")
def test_total_adds_price_times_quantity_of_each_line(data, check):
    cup, pot, sara = data.product(price="12.50"), data.product(price="145.50"), data.customer()
    check.used(cup="3 x 12.50", pot="1 x 145.50")
    sara.put_in_cart(cup, 3)
    sara.put_in_cart(pot)
    check("total", sara.cart()["total"], "183.00")


@rule("CRT-01", "The cart total is the sum of price times quantity of each line.")
def test_total_follows_a_changed_quantity(data, check):
    cup, sara = data.product(price="12.50"), data.customer()
    sara.put_in_cart(cup, 3)
    check("total of 3", sara.cart()["total"], "37.50")
    sara.put_in_cart(cup, 2)
    check("total after changing 3 to 2", sara.cart()["total"], "25.00")


@pytest.mark.parametrize("quantity", [1, 10])
@rule("CRT-02", "A quantity is a whole number from 1 to 10.")
def test_first_and_last_allowed_quantity_are_accepted(data, check, quantity):
    sku, sara = data.product(), data.customer()
    check.used(product=sku, quantity=quantity)
    check("answer", sara.put_in_cart(sku, quantity).status, 200)
    check("quantity in the cart", sara.cart()["lines"][0]["quantity"], quantity)


@pytest.mark.parametrize("quantity", [0, 11, -1, 1.5, "3", "", None, True])
@rule("CRT-02", "A quantity is a whole number from 1 to 10.")
def test_any_other_quantity_is_refused(data, check, quantity):
    sku, sara = data.product(), data.customer()
    check.used(product=sku, quantity=repr(quantity))
    answer = sara.put_in_cart(sku, quantity)
    check("answer", answer.status, 400)
    check("message", answer.message, "Choose a whole number from 1 to 10.")
    check("lines in the cart", len(sara.cart()["lines"]), 0)


@rule("CRT-03", "A customer sees only their own cart.")
def test_two_customers_do_not_share_a_cart(data, check):
    sku, sara, omar = data.product(), data.customer(), data.customer("Omar Test")
    check.used(product=sku, first=sara.id, second=omar.id)
    sara.put_in_cart(sku)
    check("lines in the cart of the second customer", len(omar.cart()["lines"]), 0)
