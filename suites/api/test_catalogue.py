import uuid

import pytest

from qa_kit.testing import rule


@rule("CAT-01", "A product shows in the shop only after a reviewer approves it.")
def test_new_product_is_hidden_until_a_reviewer_approves_it(data, check):
    sku, visitor = data.product(approved=False), data.customer()
    check.used(product=sku)
    check("in the shop before approval", visitor.product(sku) is not None, False)
    data.reviewer.approve(sku)
    check("in the shop after approval", visitor.product(sku) is not None, True)


@rule("CAT-01", "A product shows in the shop only after a reviewer approves it.")
def test_hidden_product_cannot_be_bought_by_its_number(data, check):
    sku = data.product(approved=False)
    check.used(product=sku)
    check("answer when it is added to a cart", data.customer().put_in_cart(sku).status, 404)


@rule("CAT-02", "A product with no free stock shows as sold out and cannot be added to a cart.")
def test_sold_out_product_is_shown_as_sold_out_and_refused(data, check):
    sku, sara = data.product(stock=0), data.customer()
    check.used(product=sku, stock=0)
    check("shown as sold out", sara.product(sku)["sold_out"], True)
    answer = sara.put_in_cart(sku)
    check("answer when it is added to a cart", answer.status, 409)
    check("message", answer.message, "Sorry, this product is sold out.")
    check("lines in the cart", len(sara.cart()["lines"]), 0)


@rule("CAT-02", "A product with no free stock shows as sold out and cannot be added to a cart.")
def test_product_sells_out_with_its_last_item(data, check):
    sku, sara, omar = data.product(stock=1), data.customer(), data.customer("Omar Test")
    check.used(product=sku, stock=1)
    check("sold out before the purchase", omar.product(sku)["sold_out"], False)
    sara.buy(sku)
    check("sold out after the purchase", omar.product(sku)["sold_out"], True)


@pytest.mark.parametrize("search", ["saffron", "SAFFRON", "ffro", "زعفران", "عفرا"])
@rule("CAT-03", "Search finds a product by part of its English or Arabic name, in any letter case.")
def test_search_finds_part_of_either_name(data, check, search):
    sku = data.product(name_en="Saffron, 5 g", name_ar="زعفران، 5 جرام")
    check.used(product=sku, search=search)
    found = [product["sku"] for product in data.customer().find(search)]
    check("product is in the search results", sku in found, True)


@rule("CAT-03", "Search finds a product by part of its English or Arabic name, in any letter case.")
def test_search_for_an_unknown_name_finds_nothing(data, check):
    search = f"no such product {uuid.uuid4().hex}"
    check.used(search=search)
    check("search results", data.customer().find(search), [])


@rule("CAT-04", "A new price set by the seller shows in the shop and in open carts straight away.")
def test_new_price_reaches_the_shop_and_open_carts(data, check):
    sku, sara = data.product(price="40.00"), data.customer()
    sara.put_in_cart(sku, 2)
    data.seller.change_price(sku, "35.50")
    check.used(product=sku, old_price="40.00", new_price="35.50", quantity=2)
    check("price in the shop", sara.product(sku)["price"], "35.50")
    check("total of the open cart", sara.cart()["total"], "71.00")
