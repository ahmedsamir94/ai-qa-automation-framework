import pytest

from qa_kit.testing import rule
from suites.support.data import day


@pytest.mark.parametrize(
    ("price", "percent", "total"),
    [
        ("20.00", 25, "15.00"),
        ("33.35", 10, "30.01"),  # 3.335 off, a half that rounds up to 3.34
        ("0.05", 10, "0.04"),  # 0.005 off, the smallest half
        ("10.04", 10, "9.04"),  # 1.004 off, just under a half
        ("99.99", 100, "0.00"),
    ],
)
@rule("CPN-01", "A coupon takes its percentage off the cart total, rounded to two decimals with halves rounded up.")
def test_discount_is_rounded_to_two_decimals(data, check, price, percent, total):
    sku, code, sara = data.product(price=price), data.coupon(percent), data.customer()
    check.used(product=sku, price=price, coupon=code, percent=percent)
    sara.put_in_cart(sku)
    check("total after the coupon", sara.use_coupon(code)["total"], total)


@rule("CPN-02", "A coupon works up to its last day, and after that it is refused and the total does not change.")
def test_coupon_works_on_its_last_day(data, check):
    sku, code, sara = data.product(price="50.00"), data.coupon(20, last_day=day(0)), data.customer()
    check.used(coupon=code, last_day=day(0))
    sara.put_in_cart(sku)
    check("total after the coupon", sara.use_coupon(code)["total"], "40.00")


@rule("CPN-02", "A coupon works up to its last day, and after that it is refused and the total does not change.")
def test_coupon_is_refused_the_day_after(data, check):
    sku, code, sara = data.product(price="50.00"), data.coupon(20, last_day=day(-1)), data.customer()
    check.used(coupon=code, last_day=day(-1))
    sara.put_in_cart(sku)
    answer = sara.use_coupon(code)
    check("answer", answer.status, 409)
    check("message", answer.message, "This coupon has expired.")
    check("total", sara.cart()["total"], "50.00")


@rule("CPN-03", "A customer can use the same coupon once.")
def test_second_use_is_refused_but_another_customer_can_use_it(data, check):
    sku, code, sara, omar = data.product(price="50.00"), data.coupon(20), data.customer(), data.customer("Omar Test")
    check.used(product=sku, coupon=code)
    sara.put_in_cart(sku)
    sara.use_coupon(code)
    check("paid on the first order", sara.checkout()["total"], "40.00")
    sara.put_in_cart(sku)
    answer = sara.use_coupon(code)
    check("answer to the second use", answer.status, 409)
    check("message", answer.message, "You have already used this coupon.")
    omar.put_in_cart(sku)
    check("total of another customer", omar.use_coupon(code)["total"], "40.00")
